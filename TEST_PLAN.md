# Test plan

## What I would test next, and why

1. **Every race, not just accept vs accept**: accept vs withdraw, accept vs edit, accept vs new quote.
   The locking handles them, but only the double-accept case has an automated test, and these are
   the bugs that never show up when testing by hand.
2. **Address leaks across all installer endpoints**: one test that fetches every installer-facing
   response (open list, project detail, my quotes) before and after acceptance, for the winner and a
   rival. Leaking the address is the worst failure the brief describes.
3. **Each endpoint's rejections**: wrong role (403), someone else's resource (404), wrong state
   (409). Today they're covered as a group; per-endpoint tests would catch a missing check.
4. **Migrations downgrade and upgrade cleanly** on a database with data, before the schema grows.
5. **Frontend pages with real data shapes**: the compare table (sorting, best-value highlighting),
   the stale-quote flow in the accept dialog, the installer's withdraw dialog.

## Flows that deserve an end-to-end test (real browser, real backend)

1. **Homeowner happy path**: register → create project → (installer quotes via API) → compare → sort → accept → project closed.
2. **Installer journey**: register → filter open projects by state → send two quotes → edit one →
   withdraw one → after the homeowner accepts, see "won" with the address (and a rival sees "declined", no address).
3. **Stale accept**: homeowner opens the compare page, installer edits the price, homeowner accepts →
   refused, dialog shows the new price, second accept succeeds.
4. **Session expiry**: an expired token mid-session sends the user to the login page.

## Check by hand before a release

- [ ] `docker compose up --build` on a clean machine; migrations run; demo logins work.
- [ ] Each demo login: what it sees matches the README.
- [ ] Two browsers, same project: accept in one while withdrawing or editing in the other.
- [ ] Installer views never show a street address unless that installer won (check the network tab, not just the page).
- [ ] Prices and price per watt display correctly ($21,000 / 7.5 kW → $2.80/W); decimals like $19,999.99 survive a round trip.
- [ ] Forms: required asterisks, error messages under the right field, nonsense values refused.
- [ ] Phone-width layout of the lists, compare table and dialogs; dark mode; keyboard-only use of the dialogs.
- [ ] `SECRET_KEY` and `POSTGRES_PASSWORD` are not the example values; `SEED_DEMO_DATA` is off in production.
