"""Service layer: the business rules, called directly with a database session (no HTTP)."""

import threading
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from app.core.enums import ProjectStatus, QuoteStatus, UserRole
from app.core.errors import ConflictError, NotFoundError
from app.db.session import SessionLocal
from app.models import Project, Quote, User
from app.schemas.project import ProjectCreate
from app.schemas.quote import QuoteIn
from app.services import projects as project_service
from app.services import quotes as quote_service
from app.services.projects import QuoteSort
from tests.conftest import ADDRESS, PROJECT, QUOTE, make_user


def new_project(db, owner: User) -> Project:
    return project_service.create_project(db, owner, ProjectCreate(**PROJECT))


def new_quote(db, installer: User, project: Project, **overrides) -> Quote:
    return quote_service.submit_quote(db, installer, project.id, QuoteIn(**{**QUOTE, **overrides}))


def statuses(db, project: Project) -> list[QuoteStatus]:
    db.expire_all()
    return [q.status for q in db.get(Project, project.id).quotes]


def test_accept_closes_project_and_declines_every_other_pending_quote(db):
    homeowner = make_user(db, UserRole.HOMEOWNER)
    installer, rival = make_user(db, UserRole.INSTALLER), make_user(db, UserRole.INSTALLER)
    project = new_project(db, homeowner)
    winner = new_quote(db, installer, project)
    own_alternative = new_quote(db, installer, project)
    rival_quote = new_quote(db, rival, project)
    withdrawn = new_quote(db, rival, project)
    quote_service.withdraw_quote(db, rival, withdrawn.id)

    quote_service.accept_quote(db, homeowner, winner.id)

    db.expire_all()
    assert db.get(Project, project.id).status == ProjectStatus.CLOSED
    assert {q.id: q.status for q in db.get(Project, project.id).quotes} == {
        winner.id: QuoteStatus.ACCEPTED,
        own_alternative.id: QuoteStatus.DECLINED,
        rival_quote.id: QuoteStatus.DECLINED,  # other installers' quotes too
        withdrawn.id: QuoteStatus.WITHDRAWN,  # already out, stays withdrawn
    }


def test_simultaneous_accepts_produce_exactly_one_winner(db):
    """Two accepts on the same project at the same moment: one wins, the other is refused."""
    homeowner = make_user(db, UserRole.HOMEOWNER)
    installer, rival = make_user(db, UserRole.INSTALLER), make_user(db, UserRole.INSTALLER)

    def accept_in_own_session(homeowner_id: int, quote_id: int, barrier: threading.Barrier) -> str:
        with SessionLocal() as session:  # like two separate requests
            user = session.get(User, homeowner_id)
            barrier.wait()  # release both at once
            try:
                quote_service.accept_quote(session, user, quote_id)
                return "accepted"
            except ConflictError:
                return "refused"

    for _ in range(5):  # races depend on timing, so try a few rounds
        project = new_project(db, homeowner)
        quote_ids = [new_quote(db, installer, project).id, new_quote(db, rival, project).id]
        barrier = threading.Barrier(2)

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(accept_in_own_session, [homeowner.id] * 2, quote_ids, [barrier] * 2))

        assert sorted(results) == ["accepted", "refused"]
        assert sorted(statuses(db, project)) == [QuoteStatus.ACCEPTED, QuoteStatus.DECLINED]


def test_closed_project_takes_no_new_quotes(db):
    homeowner = make_user(db, UserRole.HOMEOWNER)
    installer, latecomer = make_user(db, UserRole.INSTALLER), make_user(db, UserRole.INSTALLER)
    project = new_project(db, homeowner)
    quote_service.accept_quote(db, homeowner, new_quote(db, installer, project).id)

    with pytest.raises(ConflictError, match="closed"):
        new_quote(db, latecomer, project)


def test_quote_can_be_edited_or_withdrawn_only_while_pending(db):
    homeowner = make_user(db, UserRole.HOMEOWNER)
    installer = make_user(db, UserRole.INSTALLER)
    project = new_project(db, homeowner)
    quote = new_quote(db, installer, project)

    edited = quote_service.update_quote(db, installer, quote.id, QuoteIn(**{**QUOTE, "total_price": "22000"}))
    assert edited.total_price == Decimal("22000.00")

    quote_service.accept_quote(db, homeowner, quote.id)
    with pytest.raises(ConflictError):
        quote_service.update_quote(db, installer, quote.id, QuoteIn(**QUOTE))
    with pytest.raises(ConflictError):
        quote_service.withdraw_quote(db, installer, quote.id)


def test_price_per_watt_is_computed_and_rounded_to_cents(db):
    homeowner = make_user(db, UserRole.HOMEOWNER)
    installer = make_user(db, UserRole.INSTALLER)
    project = new_project(db, homeowner)

    cases = [
        ("21000", "7.5", "2.80"),  # the example from the brief
        ("21900", "7.6", "2.88"),  # 2.8815... rounds down
        ("20125", "7", "2.88"),  # 2.875 exactly: half rounds up
    ]
    for total_price, system_size_kw, expected in cases:
        quote = new_quote(db, installer, project, total_price=total_price, system_size_kw=system_size_kw)
        assert quote.price_per_watt == Decimal(expected), (total_price, system_size_kw)


def test_homeowner_sees_only_own_projects_and_comparable_quotes_in_order(db):
    owner, stranger = make_user(db, UserRole.HOMEOWNER), make_user(db, UserRole.HOMEOWNER)
    installer = make_user(db, UserRole.INSTALLER)
    project = new_project(db, owner)
    cheap = new_quote(db, installer, project, total_price="18000", system_size_kw="5", warranty_years=10)
    value = new_quote(db, installer, project, total_price="25000", system_size_kw="10", warranty_years=20)
    long_ = new_quote(db, installer, project, total_price="30000", system_size_kw="10", warranty_years=30)
    quote_service.withdraw_quote(db, installer, new_quote(db, installer, project).id)

    def order(sort: QuoteSort) -> list[int]:
        return [q.id for q in project_service.list_quotes_for_owner(db, owner, project.id, sort)]

    # Withdrawn quotes are not compared. $/W: cheap 3.60, value 2.50, long 3.00.
    assert order(QuoteSort.TOTAL_PRICE) == [cheap.id, value.id, long_.id]
    assert order(QuoteSort.PRICE_PER_WATT) == [value.id, long_.id, cheap.id]
    assert order(QuoteSort.WARRANTY) == [long_.id, value.id, cheap.id]

    assert project_service.get_owned_project(db, owner, project.id).street_address == ADDRESS
    assert project_service.list_owned_projects(db, stranger) == []
    with pytest.raises(NotFoundError):
        project_service.get_owned_project(db, stranger, project.id)
    with pytest.raises(NotFoundError):
        project_service.list_quotes_for_owner(db, stranger, project.id, QuoteSort.TOTAL_PRICE)
