# Rayger

![CI](https://github.com/pedimmdi/rayger/actions/workflows/ci.yml/badge.svg)

**Create polls. Get real answers.**

A modern full-stack real-time polling platform built with Django & Django REST Framework.  
Supports public & private polls, live results via WebSockets, JWT authentication, and a clean dark UI.

---

## Screenshots

| Home | Create Poll |
|:---:|:---:|
| ![Home](docs/screenshots/Home.png) | ![Create](docs/screenshots/Create.png) |

| Poll Detail | Results |
|:---:|:---:|
| ![Poll](docs/screenshots/Poll.png) | ![Results](docs/screenshots/Results.png) |

![Live Results](docs/screenshots/Results2.png)

---

## Features

- **Authentication** — Email-based accounts, JWT (access + refresh), password reset
- **Polls** — Create, edit, soft-delete, multiple choice, optional expiration
- **Private polls** — Hidden from public list, accessible via direct link
- **Voting** — One vote per user, author cannot vote on own poll
- **Real-time results** — Live updates with Django Channels + WebSockets
- **Comments** — Post and delete comments on polls
- **Categories** — Filter and organize polls
- **Search & sort** — By newest, trending, ending soon
- **API** — Full REST API with pagination and throttling
- **Docs** — Swagger UI & ReDoc (OpenAPI 3)
- **UI** — Dark minimal design, responsive layout, Chart.js charts

---

## Tech Stack

| Area          | Stack                                      |
|---------------|--------------------------------------------|
| Backend       | Django 5.2, Django REST Framework, SimpleJWT |
| Real-time     | Django Channels, Daphne, Redis             |
| API Docs      | drf-spectacular                            |
| Frontend      | Django Templates, Chart.js, Font Awesome   |
| Database      | PostgreSQL (Docker) / SQLite (local)       |
| Static Files  | WhiteNoise                                 |
| Deploy        | Docker, docker-compose                     |

---

## Project Structure

```text
rayger/
├── core/
│   ├── accounts/           # Custom User model, auth views, JWT API
│   ├── polls/              # Polls, votes, comments, Channels consumer
│   ├── templates/          # HTML templates
│   ├── static/             # CSS, JS
│   └── core/               # settings, urls, asgi, wsgi
├── docs/screenshots/       # Project screenshots
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

---

## Quick Start (Local)

### 1. Clone

```bash
git clone https://github.com/pedimmdi/rayger.git
cd rayger
```

### 2. Virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment

```bash
cp .env.example core/.env
```

Edit `core/.env` if needed:

```env
SECRET_KEY=your-long-random-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

### 5. Migrate & run

```bash
cd core
python manage.py migrate
python manage.py createsuperuser   # optional
```

Run with runserver (HTTP only):

```bash
python manage.py runserver
```

Or with Daphne (HTTP + WebSockets):

```bash
daphne -b 0.0.0.0 -p 8000 core.asgi:application
```

Open: [http://127.0.0.1:8000](http://127.0.0.1:8000)

---

## Docker (Recommended)

```bash
cp .env.example .env
# make sure SECRET_KEY is set
docker compose up --build
```

This will start:
- **web** (Django + Daphne)
- **db** (PostgreSQL 16)
- **redis** (for Channels)

App will be available at [http://127.0.0.1:8000](http://127.0.0.1:8000).

> Note:  
> - `.env` for docker-compose → project root  
> - For local Django → `core/.env`

---

## API

### Documentation

| URL | Description |
|-----|-------------|
| [/api/docs/](http://127.0.0.1:8000/api/docs/) | Swagger UI |
| [/api/redoc/](http://127.0.0.1:8000/api/redoc/) | ReDoc |
| [/api/schema/](http://127.0.0.1:8000/api/schema/) | OpenAPI schema |

### Authentication

```bash
# Login
curl -X POST http://127.0.0.1:8000/api/v1/accounts/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "yourpassword"}'
```

Use the returned `access` token:

```bash
curl http://127.0.0.1:8000/api/v1/polls/me/ \
  -H "Authorization: Bearer <access_token>"
```

### Main endpoints

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| POST | `/api/v1/accounts/register/` | Public | Register |
| POST | `/api/v1/accounts/login/` | Public | Get JWT tokens |
| POST | `/api/v1/accounts/logout/` | Auth | Blacklist refresh token |
| GET/PATCH | `/api/v1/accounts/profile/` | Auth | Profile |
| GET | `/api/v1/polls/` | Public | List polls |
| POST | `/api/v1/polls/` | Auth | Create poll |
| GET | `/api/v1/polls/{id}/` | Public | Poll detail |
| PATCH/DELETE | `/api/v1/polls/{id}/` | Auth (owner) | Update / soft-delete |
| POST | `/api/v1/polls/{id}/vote/` | Auth | Vote |
| GET | `/api/v1/polls/{id}/results/` | Public | Results |
| GET | `/api/v1/polls/me/` | Auth | My polls dashboard |
| GET/POST | `/api/v1/polls/{id}/comments/` | Auth | Comments |

Query params for list: `q`, `category`, `sort` (`newest` \| `trending` \| `ending_soon`)

---

## Tests

```bash
cd core
python manage.py test
```

Covers models, web views, private polls, accounts, and API endpoints.

---

## WebSocket (Real-time)

Connect to live poll updates:

```text
ws://127.0.0.1:8000/ws/poll/<poll_id>/
```

After each vote, connected clients receive updated vote counts and percentages.

Use Daphne (or Docker) so WebSockets work correctly.

---

## License

MIT — see [LICENSE](LICENSE)
