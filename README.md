# RemoteLedMatrix Backend

REST API of RemoteLedMatrix, a service for programming small LED displays remotely. Users send a display a **pattern**, a small Lua function which decides whether a pixel is lit, and the display runs it until a new one arrives:

```lua
function f(x, y, context)
  return (x + y + context.elapsed_millis // 250) % 4 == 0
end
```

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Connections](#connections)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [API](#api)
- [Rules for API Clients](#rules-for-api-clients)
- [Board Protocol](#board-protocol)
- [Data Storage](#data-storage)
- [Design Decisions](#design-decisions)

---

## Overview

The backend is the center of the system: every other service works through it. It is responsible for:

- accounts and sessions of users;
- registration of boards and their credentials;
- checking, storing and delivering patterns;
- notifying boards about changes;
- limiting the number of requests.

It does not render patterns: the preview runs in the browser, and the animation runs on the board.

---

## Features

### Accounts

- Registration and login with an email and a password. Passwords are stored as Argon2 hashes.
- Access tokens (JWT) live for 15 minutes, refresh tokens for 30 days.
- A refresh token works once. If it is used again more than 10 seconds later, it is considered stolen, and all sessions of the user are revoked.
- A wrong password and an unknown email give the same response.

### Boards

- A board belongs to the user who created it. For everyone else it does not exist: the API responds with 404.
- Every board has its own token, which gives no access to the account. It is returned only once, when the board is created.
- The API shows when a board last requested its pattern and when the pattern was changed.
- Deleting a board also deletes its pattern and makes its token invalid.

### Patterns

A pattern is accepted only after it has run successfully in a Lua sandbox:

- only pure functions are available: basic ones, `math`, `table` and a part of `string`. There is no access to files, the network, the system or other modules;
- `f` must return a boolean for every pixel of a 32×16 display at several moments of time.

| Limit | Value |
|---|---|
| Source code | 4096 bytes |
| Memory | 48 KB |
| Lua instructions per call | 10,000 |
| CPU time of the whole check | 5 seconds |

If a pattern is rejected, the response contains the reason, and the previous pattern stays in place.

### Notifications

When a pattern is changed or a board is deleted, the board receives an MQTT event. A board which was offline gets the current state when it reconnects.

### Rate Limiting

Every client has a bucket of 30 tokens, which refills by one every second and is shared by all instances of the API. Requests [cost](#rate-limits) from 1 to 10 tokens.

---

## Connections

| Service | Direction | Purpose |
|---|---|---|
| **Web client** (`frontend`) | → API, HTTPS | Accounts, boards and patterns |
| **Setup script** (`setup-script`) | → API, HTTPS | Creates and deletes boards, waits for their first connection |
| **Board** (`board-firmware`) | → API, HTTPS | Requests a download link of its pattern |
| **Authorizer** (`authorizer`) | → API, HTTPS | Checks board credentials when a board connects to MQTT |
| **AWS IoT Core** | API → | Delivers events to boards |
| **Aurora PostgreSQL** | API → | Users, boards and refresh tokens |
| **S3** | API → | Source code of patterns; boards download it directly |
| **ElastiCache** | API → | Rate limiting buckets |

Locally, the AWS services are replaced with containers: PostgreSQL, SeaweedFS (S3), Mosquitto (IoT Core) and Redis (ElastiCache).

---

## Tech Stack

| Technology | Role |
|---|---|
| **Python 3.14** | Runtime |
| **FastAPI + Uvicorn** | REST API |
| **SQLAlchemy 2 + psycopg** | Access to PostgreSQL |
| **Alembic** | Database migrations |
| **aiobotocore** | S3 and AWS IoT Core |
| **aiomqtt** | Mosquitto, for local development |
| **Redis** | Rate limiting |
| **lupa (Lua 5.4)** | Pattern sandbox |
| **Pydantic 2** | Validation and settings |

---

## Project Structure

```
backend/
├── main.py                 # Application: services, middleware, error handlers
├── config.py               # Settings from environment variables
├── compose-local.yaml      # Local replacements of AWS services
├── Dockerfile
├── migrations/             # Alembic migrations
├── scripts/                # Instance startup and migrations in AWS
├── tests/                  # API tests with in-memory infrastructure
└── src/
    ├── api/v1/             # HTTP layer
    │   ├── users/          # Registration, login, tokens
    │   ├── boards/         # Boards and their patterns
    │   ├── device/         # Endpoints for boards and the authorizer
    │   ├── health/         # Health check
    │   ├── dependencies/   # Authentication, sessions, rate limiting
    │   └── exceptions/     # Errors with HTTP status codes
    └── domain/             # Everything below HTTP
        ├── models/         # Database models and MQTT messages
        ├── repositories/   # Data access
        ├── security/       # Tokens and password hashing
        ├── validators/     # Pattern sandbox
        └── sql/ fs/ broker/ ks/   # PostgreSQL, S3, MQTT and Redis clients
```

---

## Getting Started

### Requirements

- Python 3.14+ and [uv](https://docs.astral.sh/uv/)
- Docker with Docker Compose

### Installation

```bash
uv sync
```

### Configuration

Create three files in the project root.

`.env` contains settings of the application, see `.env.example`:

| Variable | Required | Description |
|---|---|---|
| `API_KEY` | Yes | Key of the authorizer, at least 32 characters |
| `JWT_KEY` | Yes | Key for signing access tokens, at least 32 characters |
| `SQL_URI` | Yes | `postgresql+psycopg://<user>:<password>@localhost:5433/<db>` |
| `KS_URI` | Yes | Redis address, `redis://localhost:6379` |
| `BROKER_TYPE` | Locally | `mosquitto`; the default is `iot` |
| `BROKER_URI` | Locally | `mqtt://localhost:1883` |
| `FS_URI` | Locally | Address of the S3-compatible storage, `http://localhost:8333` |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Locally | Storage credentials; in AWS the instance role is used |
| `CORS_ORIGINS` | For browsers | JSON list of allowed origins, `["http://localhost:5173"]` |

`.postgres.env` contains `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB`, the same as in `SQL_URI`.

`.seaweedfs.env` contains `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, the same as in `.env`.

### Launch

```bash
docker compose -f compose-local.yaml up -d
uv run alembic upgrade head
uv run uvicorn main:app --loop asyncio:SelectorEventLoop --log-config logging.json
```

The `--loop` option is needed only on Windows. The API is available at `http://localhost:8000/api/v1`, and its interactive documentation at `http://localhost:8000/docs`.

A real board connects to the computer over the local network. For that, add `--host 0.0.0.0`, set `FS_URI` to `http://<computer address>:8333`, and allow incoming connections to ports 8000, 1883 and 8333.

### Tests

```bash
uv run pytest
```

Neither Docker nor `.env` is needed.

---

## API

All paths start with `/api/v1`.

| Method | Path | Authentication | Description |
|---|---|---|---|
| POST | `/users/register` | — | Create an account and log in |
| POST | `/users/login` | — | Log in |
| POST | `/users/refresh` | Refresh token | Get a new pair of tokens |
| POST | `/users/logout` | Refresh token | Revoke the refresh token |
| GET | `/users/me` | User | Current user |
| GET | `/boards` | User | All boards of the user |
| POST | `/boards` | User | Create a board and get its token |
| GET | `/boards/{id}` | User | Get a board |
| DELETE | `/boards/{id}` | User | Delete a board |
| GET | `/boards/{id}/pattern` | User | Source code of the current pattern |
| PUT | `/boards/{id}/pattern` | User | Check and set a pattern |
| DELETE | `/boards/{id}/pattern` | User | Delete the pattern and turn off the display |
| GET | `/device/pattern` | Board | Download link of the board's pattern |
| POST | `/device/verify` | API key | Check board credentials, for the authorizer |
| GET | `/health` | — | Availability of the database, S3 and Redis |

- **User:** `Authorization: Bearer <access token>`.
- **Refresh token:** passed in the request body.
- **Board:** HTTP Basic with the board ID and the board token.
- **API key:** the `X-API-Key` header.

---

## Rules for API Clients

### Requests

- Bodies are JSON, unknown fields are rejected.
- Dates are in ISO 8601 and UTC, identifiers are UUIDs.
- 204 responses have no body.
- Browsers can call the API only from the addresses in `CORS_ORIGINS`. Cookies are not used.

### Errors

The body of an error contains the `detail` field. It is usually a string:

```json
{ "detail": "Board not found" }
```

If the request itself has a wrong structure, `detail` is a list of problems with their locations. A rejected pattern also gives 422, but with a string.

| Code | Reason |
|---|---|
| 401 | Credentials are missing, wrong or expired |
| 404 | The object does not exist or belongs to another user |
| 409 | The email is already taken |
| 422 | Wrong structure of the request, or a rejected pattern |
| 429 | Too many requests, repeat after `Retry-After` seconds |

### Tokens

- When the API responds with 401 `Access token expired`, refresh the tokens and repeat the request once.
- Run only one refresh at a time, including all browser tabs, and save the new refresh token immediately.
- If the refresh is rejected with 401, the session is over. After 429, a server error or a lost connection it may still be active, so keep the tokens.
- Do not repeat a refresh with the same token more than 10 seconds later: this revokes all sessions of the user.

### Rate Limits

A request with a valid access token uses the bucket of the user. All other requests, including those of boards, use the bucket of the IP address.

| Cost | Requests |
|---|---|
| 10 | Registration, login, refresh, creating a board |
| 5 | Deleting a board, setting or deleting a pattern |
| 2.5 | Logout, current user, list of boards, getting a pattern |
| 1 | Getting one board, `/device/pattern` |

`/health` and `/device/verify` are not limited.

---

## Board Protocol

```mermaid
sequenceDiagram
    participant API
    participant MQTT
    participant Board
    participant S3

    Board->>MQTT: Subscribe to boards/{id}/events
    API->>MQTT: pattern_changed
    MQTT->>Board: pattern_changed
    Board->>API: GET /device/pattern
    API-->>Board: Temporary link
    Board->>S3: Download the code
```

### Events

Boards subscribe to `boards/{board_id}/events` with QoS 1 and never publish anything.

| Message | Meaning | Action of the board |
|---|---|---|
| `{"event": "pattern_changed"}` | The pattern is set or deleted | Request the pattern |
| `{"event": "board_deleted"}` | The board is deleted | Erase the settings |

Events are retained and may be repeated. An event may also be lost while the broker is unavailable, so a board requests its pattern after every subscription, without waiting for an event.

### Getting the Pattern

| Response to `GET /device/pattern` | Action of the board |
|---|---|
| 200 `{"url": "..."}` | Download the code and run it |
| 204 | There is no pattern, turn off the display |
| 401 `Invalid board credentials` | The board is deleted, erase the settings |
| 429 | Repeat after `Retry-After` seconds |
| Any other error | Keep the current pattern, repeat with a growing pause |

The link works for 60 seconds and must be requested without the `Authorization` header.

### Connecting to MQTT

The client ID is equal to the board ID, and the password is the board token. In AWS IoT Core, the username is `<board_id>?x-amz-customauthorizer-name=<authorizer>`, and the connection uses TLS on port 443 with the `mqtt` ALPN protocol. IoT Core closes connections after 24 hours at most, so boards must be able to reconnect. The local Mosquitto accepts any credentials and works without TLS on port 1883.

---

## Data Storage

| Where | What |
|---|---|
| PostgreSQL, `users` | Email and password hash |
| PostgreSQL, `boards` | Owner, name, token hash, last activity, time of the last pattern change |
| PostgreSQL, `refresh_tokens` | Token hash, expiration and usage time |
| S3, `{board_id}` | Source code of the current pattern |
| Redis | Rate limiting buckets |

---

## Design Decisions

- **Events contain no code.** A board gets its pattern in the same way after an event, a reconnection or a restart, so being offline needs no special handling.
- **Boards download patterns directly from S3.** The API only issues a temporary link, returned in JSON instead of a redirect: a redirect could pass the `Authorization` header to S3, which rejects it.
- **Events are sent after the transaction is committed.** A board always sees the new state. If the broker is unavailable, the request still succeeds, and the board learns about the change after its next connection.
- **S3 is changed before the commit, while the board is locked.** Simultaneous changes cannot leave a file without a board. The cost is that a failed commit may leave a newer pattern in S3 than the database shows, until the next change.
- **Only hashes of tokens are stored.** A leaked database does not give access to boards or sessions.
- **The API is stateless.** All state is in external storage, so any number of instances can work behind a load balancer.
- **External services are hidden behind abstract classes.** The broker is chosen by a setting, and tests keep everything in memory.
- **The server does not know the size of displays.** It is stored on the board and passed to the pattern, so one pattern works on displays of different sizes.
