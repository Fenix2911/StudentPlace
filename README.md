# StudentPlace

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136+-green.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791.svg)](https://www.postgresql.org/)

StudentPlace links university students with startups.

**Status:** in development.

## Tech stack

- **API:** FastAPI, SQLModel, Alembic, PostgreSQL 15
- **Frontend:** React, TypeScript, Vite
- **Tooling:** uv, Ruff, pytest, Docker Compose

## Getting started

You need Python 3.10+, [uv](https://docs.astral.sh/uv/), Node.js 22+ and Docker.

```bash
# 1. Configuration: copy, then edit the values
cp .env.example .env

# 2. Database
docker compose up -d

# 3. API (http://localhost:8000, docs at /docs)
cd Backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload

# 4. Frontend (http://localhost:5173), in a second terminal
cd Frontend
npm install
npm run dev
```

To look around with sample data, run `uv run python -m app.seed` in `Backend`. It
prints accounts you can sign in with. Use it only on your own machine: the demo
password is public.

Students can only register once their university exists. Set `ADMIN_API_KEY` in
`.env`, then add one:

```bash
curl -X POST http://localhost:8000/api/v1/university/ \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H "Content-Type: application/json" \
  -d '{"name": "Example University", "code": "EXU", "domain": "example.edu"}'
```

## API

Every path is under `/api/v1`. Interactive documentation is at `/docs`.
Send the token from login as `Authorization: Bearer <token>`.

### Accounts

| Endpoint | Access | Purpose |
|---|---|---|
| `POST /auth/register` | public | Create a student account |
| `POST /auth/register/startup` | public | Create a startup account |
| `POST /auth/login` | public | Exchange email and password for a token |
| `GET /auth/me` | signed in | Your own account |
| `POST /auth/change-password` | signed in | Change your password |

Students must register with an email address on their university's domain or one of
its subdomains. The address is not yet confirmed by email.

### Startups

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /startups/` | public | Search with `q`, `industry` and `verified` |
| `GET /startups/{id}` | public | Startup profile |
| `PATCH /startups/me`, `DELETE /startups/me` | startup | Edit or delete your account |
| `PUT /startups/{id}/verification` | admin key | Grant or remove the verified badge |

Startups can post straight away. The badge tells students which ones an admin has
checked: `{"is_verified": true}`.

### Opportunities

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /opportunities/` | public | Search open roles with `q`, `type`, `remote`, `skill`, `startup_id` |
| `GET /opportunities/{id}` | public | One opportunity |
| `GET /opportunities/mine` | startup | Everything you posted, including closed |
| `POST /opportunities/` | startup | Post an opportunity |
| `PATCH /opportunities/{id}`, `DELETE /opportunities/{id}` | owner | Edit, close or delete it |

Types are `internship`, `part_time`, `full_time`, `project` and `cofounder`. An
opportunity leaves the public list when it is closed or its deadline has passed.

### Applications

| Endpoint | Access | Purpose |
|---|---|---|
| `POST /opportunities/{id}/applications` | student | Apply, with an optional cover letter |
| `GET /opportunities/{id}/applications` | owner | Applications received, filter by `status` |
| `GET /applications/mine` | student | Your applications, filter by `opportunity_id` |
| `GET /applications/{id}` | either side | One application |
| `PATCH /applications/{id}` | owner | Mark as `reviewing`, `accepted` or `rejected` |
| `POST /applications/{id}/withdraw` | student | Withdraw; you can apply again later |

Applying shares the student's profile and email address with that startup.

### Messages

Each application has a private chat between the student and the startup.

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /conversations` | signed in | Your chats, latest first, with unread counts |
| `GET /applications/{id}/messages` | either side | Latest messages; pass `before` for older ones |
| `POST /applications/{id}/messages` | either side | Send a message |
| `POST /applications/{id}/messages/read` | either side | Mark received messages as read |

A chat becomes read-only when the student withdraws.

### Events

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /events/` | public | Upcoming events, filter by `q` and `startup_id` |
| `GET /events/{id}` | public | One event |
| `GET /events/mine` | startup | Events you host, including past ones |
| `POST /events/` | startup | Create an event, with an optional `capacity` |
| `PATCH /events/{id}`, `DELETE /events/{id}` | owner | Edit or delete it |
| `GET /events/{id}/attendees` | owner | Who signed up |
| `PUT /events/{id}/attendance`, `DELETE ...` | student | Sign up or cancel |
| `GET /events/attending` | student | Events you signed up for, filter by `event_id` |

Times are stored and returned in UTC.

### Matching

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /students/me/recommendations` | student | Open opportunities that need your skills |
| `GET /opportunities/{id}/matches` | owner | Discoverable students with the needed skills |

Results share at least one skill and are ranked by how many of the needed skills are
covered. Opportunities the student already applied to, and students who already
applied, are left out.

### Teams

Students can form teams to start something together. Startups don't see them.

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /teams/` | student | Teams that are recruiting, filter by `q` and `skill` |
| `GET /teams/mine` | student | Teams you are in or asked to join |
| `GET /teams/{id}` | student | One team |
| `POST /teams/` | student | Start a team |
| `PATCH /teams/{id}`, `DELETE /teams/{id}` | team owner | Edit, hand over or delete it |
| `POST /teams/{id}/join` | student | Ask to join |
| `PUT /teams/{id}/members/{student_id}` | team owner | Accept a request |
| `DELETE /teams/{id}/members/{student_id}` | member or owner | Leave, decline or remove |

Members can see each other's email address.

### Students and universities

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /students/`, `GET /students/{id}` | signed in | Student directory, filter by `skill` |
| `PATCH /students/me`, `DELETE /students/me` | student | Edit or delete your account |
| `GET /skills/` | public | Suggest existing skills matching `q` |
| `GET /university/` | public | List universities |
| `GET /university/{id}/students` | signed in | Students of a university |
| `POST /university/`, `PUT /university/{id}` | admin key | Manage universities |

The directory never shows contact details. Startups only see students who set
`is_discoverable` on their profile; it is off by default.

## Development

```bash
cd Backend
uv run pytest               # in-memory SQLite, no setup needed
uv run ruff check .
uv run ruff format .

# Same tests on PostgreSQL. Use an empty database: its tables are dropped.
TEST_DATABASE_URL=postgresql://user:password@localhost:5432/test_db uv run pytest

# After changing models.py
uv run alembic revision --autogenerate -m "Describe the change"
uv run alembic upgrade head
```

## Before going to production

- Replace every default password and secret in `.env`
- Serve over HTTPS and set the CORS origins in `Backend/app/main.py`
- Add rate limiting, especially on login
- Confirm email addresses when people register

## License

[CC BY-NC 4.0](LICENSE): free to use, modify and share for non-commercial purposes,
with credit to the original author.
