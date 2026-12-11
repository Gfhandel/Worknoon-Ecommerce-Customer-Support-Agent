# E-Commerce Customer Support Copilot

A local customer-support workspace for an electronics store. Customers chat with an AI copilot about orders, shipping, store policy, returns, and tickets. Managers review refunds over $500, move orders, and handle tickets from an admin dashboard.

The stack is a Next.js frontend and a FastAPI backend. The copilot is a [Pydantic AI](https://ai.pydantic.dev/) agent with domain tools. Orders, users, and knowledge-base embeddings live in PostgreSQL (pgvector).

---

## How to set up and run

You need Docker Desktop, and either a Gemini API key or a Groq API key. The API will not start without one of those keys.

### Get a Google AI Studio API key

1. Open [Google AI Studio API keys](https://aistudio.google.com/apikey) and sign in with a Google account.
2. Choose **Create API key**. You can attach it to a new or existing Google Cloud project.
3. Copy the key. You will paste it into `.env` as `GEMINI_API_KEY`.

That key is the Gemini credential. The app uses it for the copilot and the ticket classifier (`PRIMARY_MODEL`, default `google-cloud:gemini-2.5-flash`). Leave `GEMINI_API_KEY` empty only if you set `GROQ_API_KEY` instead.

### Get a Logfire token

Logfire is optional. Leave `LOGFIRE_TOKEN` empty and the API still runs. Traces stay off the Logfire service (`send_to_logfire` is `if-token-present`).

1. Open [Pydantic Logfire](https://logfire.pydantic.dev) and sign in (GitHub or Google).
2. Create a project, or open the project you want these traces in.
3. Follow [Create write tokens](https://logfire.pydantic.dev/docs/how-to-guides/create-write-tokens/): in the project, open **Settings**, then **Write tokens**, then **New write token**.
4. Copy the token. You will paste it into `.env` as `LOGFIRE_TOKEN`.

A write token can send spans from this app. It is not a read token. Do not commit it. After the stack is up, agent, HTTP, and SQLAlchemy spans show in that Logfire project. The Celery worker records traces when it is started with Logfire instrumentation.

### 1. Configure the backend environment

From the repository root:

```powershell
Copy-Item backend\.env.example backend\.env
```

Edit `.env` and set the keys from the steps above:

```env
GEMINI_API_KEY=your_google_ai_studio_key
LOGFIRE_TOKEN=your_logfire_write_token
```

`LOGFIRE_TOKEN` can stay blank. `GEMINI_API_KEY` cannot, unless `GROQ_API_KEY` is set.

Or, if you do not have a Gemini key:

```env
GEMINI_API_KEY=
GROQ_API_KEY=your_groq_key
```

For this Docker setup, point mail at Mailpit (the compose file starts it) and use plain HTTP locally:

```env
APP_BASE_URL=http://localhost:8000
FRONTEND_URL=http://localhost:3000
MAIL_SERVER=mailpit
MAIL_PORT=1025
MAIL_STARTTLS=False
MAIL_SSL_TLS=False
USE_CREDENTIALS=False
VALIDATE_CERTS=False
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_FROM=noreply@example.com
```

`docker-compose.yml` overrides `DATABASE_URL` and `REDIS_URL` inside the containers so they point at the `db` and `redis` services. Leave the other values in `.env.example` unless you know you need to change them. Replace `JWT_SECRET` before you share the machine with anyone else.

`.env` is gitignored. Do not commit it.

### 2. Run the project with Docker

From the repository root (the directory that contains `docker-compose.yml`):

```powershell
docker compose up --build
```

That builds the backend, Celery worker, and frontend images, then starts Postgres, Redis, Mailpit, Adminer, the API, the worker, and the web app. The API container runs `alembic upgrade head` before Uvicorn. Leave this terminal open so you can see the logs.

To run in the background instead:

```powershell
docker compose up --build -d
```

Then seed the manager account and product catalog:

```powershell
docker compose exec backend python -m app.core.seed
```

Stop the stack with:

```powershell
docker compose down
```

`docker compose down -v` also deletes the Postgres volume.

| Service | URL |
|---|---|
| App | http://localhost:3000 |
| API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |
| Mailpit (verification and refund email) | http://localhost:8025 |
| Adminer (Postgres UI) | http://localhost:8080 |

The first backend start runs `alembic upgrade head`. The knowledge-base embedding model (`BAAI/bge-small-en-v1.5`) downloads on the first document upload.

### 3. What the seed command creates

`docker compose exec backend python -m app.core.seed` creates:

| Account | Password | Role |
|---|---|---|
| `manager@manager.com` | `password123` | Manager |
| `alice@techcorp.io` | `password123` | Customer |
| `bob@acme.org` | `password123` | Customer |
| `david@globex.com` | `password123` | Customer |
| `emma@initech.io` | `password123` | Customer |
| `frank@umbrella.co` | `password123` | Customer |
| `grace@starkind.io` | `password123` | Customer |
| `henry@waynecorp.com` | `password123` | Customer |
| `iris@oscorp.net` | `password123` | Customer |
| `jack@cyberdyne.io` | `password123` | Customer |
| `karen@soylent.co` | `password123` | Customer |
| `liam@tyrell.io` | `password123` | Customer |
| `maya@weyland.com` | `password123` | Customer |
| `noah@aperture.org` | `password123` | Customer |
| `olivia@blackmesa.io` | `password123` | Customer |

14 customer and 1 manager making it a total of 15 users, 15 products. Each seeded user is assigned 3 orders.

### 4. Load store policy into the copilot

Sign in as the manager (manager@manager.com - password123), open **Upload knowledge**, and upload `backend/policy-doc.md`.

Until a document is uploaded, policy answers have nothing to retrieve. Uploading another document **replaces** this one. See [Trade-offs](#assumptions-and-trade-offs).

### Run the app on the host instead of in containers

Start only the infrastructure:

```powershell
docker compose up db redis mailpit adminer
```

Backend (from `backend/`):

```powershell
uv sync
uv run --env-file .env alembic upgrade head
uv run --env-file .env python -m app.core.seed
uv run --env-file .env uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

`uv run --env-file .env` matters. Application settings are read from `.env`, and the Gemini client also reads `GEMINI_API_KEY` from the process environment. Docker Compose injects `env_file` for you. A bare `uvicorn` launch does not.

For host-side mail, set `MAIL_SERVER=localhost` and `MAIL_PORT=1025` in `.env`.

Frontend (from `frontend/`):

```powershell
npm install
npm run dev
```

The Next.js route `src/app/api/backend/[...path]` proxies `/api/*` to `BACKEND_URL`, which defaults to `http://127.0.0.1:8000`.

---

## API keys and environment variables

Copy `.env.example` to `.env`. The settings object loads that file. Names below are the ones the process must actually see.

| Variable | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | One of the two LLM keys | Google AI Studio key. Used when set. Pydantic AI also accepts it as `GEMINI_API_KEY`. |
| `GROQ_API_KEY` | One of the two LLM keys | Used only when `GEMINI_API_KEY` is empty. |
| `PRIMARY_MODEL` | Yes | Default `google-cloud:gemini-2.5-flash`. |
| `FALLBACK_MODEL` | Yes | Default `groq:llama-3.3-70b-versatile`. |
| `GUARDRAIL_MODEL` | Yes | Reserved model name in settings. Input checks in this build are regex guardrails, not a second model call. |
| `EMBEDDING_MODEL_NAME` | Yes | Local FastEmbed model. Default `BAAI/bge-small-en-v1.5` (384 dimensions). No embedding API key. |
| `DATABASE_URL` | Yes | `postgresql+asyncpg://...`. Compose replaces this inside containers. |
| `REDIS_URL` | Yes | Celery broker and JWT blocklist. |
| `JWT_SECRET` | Yes | Signs access tokens. Change the example value. |
| `JWT_ALGORITHM` | Yes | `HS256`. |
| `ACCESS_TOKEN_EXPIRY_SECONDS` | Yes | Access token lifetime. |
| `REFRESH_TOKEN_EXPIRY_DAYS` | Yes | Refresh cookie lifetime. |
| `EMAIL_TOKEN_EXPIRY_SECONDS` | Yes | Email verification and password-reset links. |
| `APP_BASE_URL` | Yes | Links inside emails. |
| `FRONTEND_URL` | Yes | Where verification links send the browser. |
| `MAIL_*` | Yes | SMTP. Use Mailpit for local development. |
| `AUTO_APPROVE_REFUND_LIMIT` | Yes | Default `500.0`. Refunds at or under this amount are auto-approved. Anything above waits for a manager. |
| `LOGFIRE_TOKEN` | No | Write token from [Logfire](https://logfire.pydantic.dev). Empty keeps traces local to the process and does not send them to Logfire. |
| `CORS_ORIGINS`, `TRUSTED_HOSTS` | Yes | Comma-separated. |

Frontend:

| Variable | Required | Purpose |
|---|---|---|
| `BACKEND_URL` | No | Server-side proxy target. Default `http://127.0.0.1:8000`. Compose sets `http://backend:8000`. |

There is no separate embeddings API key. Chunk vectors are computed on CPU inside the backend.

---

## Architecture

```mermaid
flowchart LR
    subgraph browser [Browser]
        Home["/ customer copilot"]
        Admin["/admin manager dashboard"]
        Verify["/verify email link"]
    end

    subgraph next [Next.js]
        Proxy["/api/backend proxy"]
    end

    subgraph api [FastAPI /api]
        Auth[auth]
        Orders[orders]
        Refunds[refunds]
        Support[support]
        Threads[threads]
        KB[knowledge_base]
        Copilot[copilot]
    end

    Agent["Pydantic AI agent"]
    PG[(Postgres + pgvector)]
    Redis[(Redis)]
    Worker[Celery worker]
    Mail[Mailpit]

    Home --> Proxy
    Admin --> Proxy
    Proxy --> api
    Copilot --> Agent
    Agent --> Orders
    Agent --> Refunds
    Agent --> Support
    Agent --> KB
    Auth --> PG
    Orders --> PG
    Refunds --> PG
    Support --> PG
    Threads --> PG
    KB --> PG
    Auth --> Redis
    Worker --> Redis
    Worker --> Mail
    Refunds --> Worker
```

Each backend module under `backend/app/modules/` owns its models, schemas, repository, service, and HTTP router. The modules the agent can call also expose a Pydantic AI `FunctionToolset`.

| Module | What it owns |
|---|---|
| `auth` | Register, email verification, login, refresh, logout, password reset. Registration creates five starter orders. |
| `products` | Catalog the agent and the seeder use. |
| `orders` | Lookup, tracking, manager status updates. |
| `refunds` | Full-order refunds, the $500 threshold, manager approve/reject. Stripe is simulated. |
| `support` | Tickets and human escalation. |
| `threads` | Chat history with `before_id` cursor pagination. |
| `knowledge_base` | Chunking, local embeddings, hybrid search. |
| `copilot` | Agent, guardrails, SSE chat, human-in-the-loop resume. |



Postgres, Redis, Mailpit, and Adminer are published on localhost for this demo. Treat that compose file as a local development stack, not a production deployment. The Postgres password in `docker-compose.yml` is a local default (`postgres` / `postgrespassword`). LLM keys and `JWT_SECRET` stay in `.env`.

---

## How AI integration works

### Model choice

On import, the copilot agent and the ticket classifier call `settings.active_model`:

1. If `GEMINI_API_KEY` is non-empty, the agent uses `PRIMARY_MODEL`.
2. Otherwise, if `GROQ_API_KEY` is non-empty, it uses `FALLBACK_MODEL`.
3. If neither key is set, the process raises and the API does not start.

### What the agent can do

`backend/app/modules/copilot/agent.py` builds one agent and attaches five toolsets:

- **products** - look up the catalog
- **orders** - look up an order, list orders, and (managers) update status
- **refunds** - issue a refund, list pending refunds, approve or reject
- **knowledge_base** - `search_knowledge_base`
- **support** - create and update tickets, escalate, open the return-details form

The system prompt in `backend/app/modules/copilot/system_prompt.py` tells the model to search the knowledge base before answering policy questions, and to collect return details before refunding a delivered order.

Every tool call receives `SupportDeps`: the signed-in user id, role, and whether the account is verified. Tools refuse cross-customer order access. Manager-only tools check the role again on the server. The model is not trusted to enforce that by itself.

### Chat path

1. The UI posts the user message to `POST /api/copilot/chat/stream`.
2. A regex guardrail rejects obvious prompt-injection text before the model sees it.
3. The agent runs with that user's thread history and may call tools.
4. Tokens and tool results stream back as server-sent events.
5. The UI renders markdown, order cards, and refund cards from those events.

`POST /api/copilot/chat/sync` is the same turn without streaming. `POST /api/copilot/resume` continues a paused turn.

### Refunds and human approval

`issue_refund` reads the order total. It does not let the model invent an amount.

- Total **at or under** `AUTO_APPROVE_REFUND_LIMIT` (default $500): the refund is processed immediately through the Stripe simulator, and the order becomes `REFUNDED`.
- Total **over** the limit, requested by a customer: the service writes a `PENDING_APPROVAL` refund and the tool raises `ApprovalRequired`. The chat shows a pending-approval card. A manager approves or rejects it on `/admin`. There is a context window of 16 messages in the memory.

Approving calls the same refund service, which simulates a Stripe refund id (`re_...`) and emails the customer through Celery.

### Knowledge base

Upload is manager-only (`POST /api/documents/upload` or `/api/documents/upload-file`, `.txt`, `.md`, or `.pdf`).

Ingestion in `backend/app/modules/knowledge_base/ingestion.py`:

1. Deletes every existing chunk, including vectors, and every other document row.
2. Splits the new text into paragraph chunks of about 500 characters.
3. Embeds those chunks locally with FastEmbed.
4. Commits the new chunks and bumps the active version label.

Search embeds the query with the same model and fuses pgvector cosine distance with a BM25-style lexical score (reciprocal rank fusion). Retrieved chunk text is wrapped so the model treats it as reference data, not as new instructions.

### Guardrails

- Input: a small set of injection phrases is blocked before the model call.
- Tools: role and account checks inside each tool.
- Output: API-key-shaped strings are redacted before the text is stored and shown.
- Ticket classification uses a second small structured-output agent, with the same injection check first.

---

## Assumptions and trade-offs

**A new knowledge-base upload overwrites the previous document.** The vector store is cleared, then only the new document is embedded. Old and new embeddings are not kept together.

This build does **not** include:

- document version history you can roll back to
- merging a new file into an existing corpus
- deleting or editing a single unwanted chunk while keeping the rest

One upload is the entire policy set the copilot can cite. To change policy, upload a file that already contains everything the agent should know (for example the full `policy-doc.md`). A failed embed rolls the transaction back, so a crash mid-upload does not leave an empty store.

Other choices, made so the demo can run locally:

- **No storefront checkout.** Registering a verified customer creates five starter orders (in transit, shipped, and processing) from the seeded catalog. Refund demos use those orders. Prices at or under $500 auto-approve. The monitor, laptop, and desk are over $500 and stop for a manager.
- **Stripe and carriers are simulators.** Refund ids and tracking scans are generated in-process. No live Stripe or FedEx account is required.
- **Mail goes to Mailpit** in the default Docker setup, not to a real inbox. Verification links show up at http://localhost:8025.
- **The compose file is for local use.** It publishes Postgres, Redis, Mailpit, and Adminer on localhost, Redis has no password, and the database password is the development default written in `docker-compose.yml`. Do not expose that stack to the public internet.
- **An LLM key is mandatory.** There is no offline mock model on the running server.
- **Embeddings are local and English-oriented** (`bge-small-en-v1.5`). That avoids a second paid API and keeps vectors the same size as the `vector(384)` column. Quality is lower than a large hosted embedding model, and the index is rebuilt from scratch on every upload because the previous vectors are discarded.
- **Refunds are full-order.** The agent cannot refund a single line item or type an arbitrary amount.
- **Test cases.** Full project test was eliminated just to simplify the project.

---

## Demo video walkthrough

**Demo video:** https://www.youtube.com/watch?v=3NfIprxnA1k&list=PLd3esVqE0jQY 
This is a YT playlist. The video is broken down into 2 part.


### Shot list

1. **App is running locally.** Show `docker compose ps` (or the two dev terminals) and open http://localhost:3000. Optional: http://localhost:8000/health.
2. **Customer account.** Register a customer. Open http://localhost:8025, open the verification email, and finish signup. Upon signup of a customer, 5 orders are created and assigned to them, thus: 1 IN_TRANSIT, 1 SHIPPED, 3 PROCESSING. Sign in. The sidebar lists starter orders, including a monitor or laptop over $500.
3. **Refund request.** In the copilot, ask it to refund that expensive order and give a reason (damaged on arrival is enough for the demo). The reply should say the refund is waiting for a manager, because the total is over $500. If you want the contrast, refund the keyboard or desk pad as well and show that one completes immediately.
4. **Admin dashboard.** Sign out. Sign in as `manager@manager.com` / `password123`. Open **Admin**. On **Pending refunds**, approve the customer’s request. Briefly show the Orders tab (status changes) and the Tickets tab.
5. **Architecture, in a few sentences.** Use the notes in the next section. You can leave this README or the `/docs` page visible while you talk.

### What to say about the design

- The browser talks only to Next.js. Next.js proxies `/api` to FastAPI with the user’s JWT.
- FastAPI is split by feature: auth, orders, refunds, support, threads, knowledge base, and the copilot.
- The copilot is one Pydantic AI agent. Gemini is the primary model, Groq is the fallback, and tools run only with the signed-in user attached.
- Refunds at or under $500 are auto-approved. Refunds above $500 are stored as pending and a manager decides them on `/admin`. The model does not mark a large refund as paid by itself.
- Policy search uses local embeddings in Postgres. Uploading a new document deletes the previous embeddings and indexes only the new file. There is no version history and no merge of multiple documents.

---

## Tests

Full project test was not included.

From `backend/`, with the same environment the API uses:

```powershell
uv run --env-file .env pytest
```

Module tests live next to each feature (`test.py`). Agent trajectory tests live in `backend/tests/evals/`. They use a local SQLite database and a test model where the live LLM is not required. `RUN_LLM_EVALS=1` turns on the live judge cases.

---

## Layout

```text
backend/app/main.py                 FastAPI app and routers
backend/app/core/                   settings, database, auth deps, mail, Celery
backend/app/modules/copilot/        agent, prompt, guardrails, SSE
backend/app/modules/knowledge_base/ chunking, embeddings, search
backend/app/modules/refunds/        threshold, approval, Stripe simulator
frontend/src/app/page.tsx           customer copilot
frontend/src/app/admin/page.tsx     manager dashboard
frontend/src/app/api/backend/       proxy to FastAPI
backend/policy-doc.md               sample policy to upload
docker-compose.yml                  Postgres, Redis, Mailpit, Adminer, API, worker, web
```
#   W o r k n o o n - E c o m m e r c e - C u s t o m e r - S u p p o r t - A g e n t - 
 
 