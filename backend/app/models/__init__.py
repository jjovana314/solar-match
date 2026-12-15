# Import all models here so Alembic autogenerate can discover them.
from app.db.base import Base
from app.models.project import Project
from app.models.quote import Quote
from app.models.user import User

__all__ = ["Base", "Project", "Quote", "User"]
