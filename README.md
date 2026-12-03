# NexusERP

**A full-stack learning project for small and medium trading companies.** Core ERP portfolio edition v2.0.0 — not a production-ready replacement for SAP or a certified accounting/GST product.

## What it does

NexusERP links purchase orders, receiving, physical stock, sales reservations, delivery, invoices, payments and double-entry journals. Unlike a dashboard made of hardcoded values, its dashboard is calculated from persisted transactions. It has a responsive React/TypeScript interface, monochrome and coral navigation, light/dark themes, search, sorting, local pagination, CSV export, editable forms, PDF invoices and a live SVG chart dashboard. It includes separate company registration and tenant-scoped access.

### Technology
- React 18 + TypeScript + Vite + Tailwind CSS + original SVG line icons and charts
- Python 3.11+ / FastAPI / SQLAlchemy 2 / Pydantic / Argon2id / JWT / ReportLab
- PostgreSQL (Docker) or SQLite (zero-setup local development)
- Pytest, GitHub Actions, Docker Compose

## What's new — reference-inspired redesign

- Public NexusERP website with a cinematic black hero, coral glow, interactive module tiles, solution accordion, three suite tabs, switchable dashboard previews, implementation cards, privacy section, demo inquiry form and footer.
- New login/registration experience, black sidebar, light/dark workspace, live coral-themed financial charts, overview banner, and refreshed tables, forms and buttons.
- Same existing ERP transaction APIs, roles, database and core workflows. No ERP module removed. The new public inquiry endpoint saves validated messages to a separate `demo_inquiries` table. It does not send email, and has no public read endpoint. Use fictional details only; set `ENABLE_DEMO_INQUIRIES=false` before exposing the site publicly. Rate limiting, spam protection, retention and an inquiry management UI are not implemented.
- Landing dashboard previews are explicitly illustrative. The actual authenticated dashboard uses the backend summary API.
- The three suites are views of existing modules, not separate manufacturing or oil-and-gas products. The reference images inspire layout and style; no Rockeye identity, logos, customer claims, or screenshots are copied into the app.

## Quick start — one terminal, no npm installation required

From the extracted NexusERP directory, on macOS/Linux:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.preview:app --reload --port 8000
```

Open http://localhost:8000, click **Explore live demo** or **Login**, and use the accounts below. API documentation: http://localhost:8000/docs. SQLite demo records are seeded on first startup. The `frontend/offline` folder contains pre-transpiled React ES modules, styles and an MIT-licensed React runtime with license notice. This option needs Python dependencies but no Node.js dependencies. The ordinary Vite workflow below remains the recommended way to edit the source. After installing npm dependencies, `npm run build:offline` in `frontend/` regenerates the preview from the source.

## Quick start — Docker (recommended)

Install Docker Desktop with Compose support (Docker Engine + Compose on Linux is fine). Unzip the project, open a terminal in the **NexusERP** directory and run:

```bash
cp .env.example .env
# Windows PowerShell alternative: Copy-Item .env.example .env
docker compose up --build
```

Open **http://localhost:5173**. API docs: **http://localhost:8000/docs**. Stop with `docker compose down` (keeps database). Reset the fictional demo database only if you intentionally want to delete its contents: `docker compose down -v`. First setup requires internet access to download images and dependencies. Docker was not available in the generation environment, so this route is provided but not execution-verified.

## Quick start — without Docker (local SQLite)

Install Python 3.11–3.13 and Node.js 22. Open two terminals at the NexusERP root.

**Terminal 1 — Backend**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# If python is unavailable on macOS/Linux, use python3.
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend**
```bash
cd frontend
npm install
npm run dev
```

Visit http://localhost:5173. Vite proxies API requests to port 8000. Data persists in `backend/nexuserp.db`. To use your own PostgreSQL, set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DB` before running the backend. In a deployed frontend, `VITE_API_URL` must be the API server origin, with `CORS_ORIGINS` matching the frontend origin.

### Demo sign-in (local fictional data only)
- Email: `admin@nexus.demo`
- Password: `NexusDemo123!`
- Or click **Launch demo workspace**. Register your own company for a clean dataset. The backend seeds demo data by default; set `SEED_DEMO=false` to disable it before a fresh database starts. Never expose demo credentials on a public service.
- Access tokens expire after two hours; configure a stable random `JWT_SECRET` in your environment to avoid invalidation on server restart. Session storage is used only for this learning edition. Sign out clears the local token, not a server-side revocation list.

## Interview demonstration — a new company

1. Register a separate company, open Products and add Wireless Keyboard (SKU KB-001, price 1200, tax 0, reorder 10).
2. Create one supplier and one customer.
3. Purchase orders → New record → select supplier, add 100 keyboards at 800 → Save → Confirm → Receive. Stock increases to 100 and a supplier bill of INR 80,000 is posted automatically.
4. Sales orders → New record → select customer and 20 keyboards at 1200 → Save → Confirm. 20 units become reserved, available stock becomes 80; physical stock is still 100.
5. Dispatch. Physical stock becomes 80, reservation becomes 0 and a customer invoice for INR 24,000 is posted. Download its PDF in Invoices & bills.
6. Payments → New record → select the customer invoice, record INR 10,000 then INR 14,000 using different references. The invoice changes from Unpaid to Partial to Paid.
7. Overview: revenue 24,000; cost of goods 16,000; gross profit 8,000; stock value 64,000; customer receivable 0; supplier payable 80,000. Pay the supplier bill to reduce payable to zero.
8. Open General ledger and Reports to show debit and credit balance. Open Audit logs to see who did what. Create an auditor user and test that it cannot make changes.

## Feature scope — read this before presenting the project

| Module | Scope in this edition |
|---|---|
| Authentication | Registration, login, Argon2id, expiring JWT, client-side logout. No email verification, refresh, password reset or MFA. |
| Company and users | Company data isolation, company name/GSTIN/address, user creation, eight predefined roles; no role editor or platform super-admin. |
| Dashboard | Live revenue, COGS, gross profit, receivable/payable, stock valuation, low stock, recent orders/activity; finance/admin/auditor summary; no date filter. |
| Master data | Products, customers, suppliers create/edit; category and department registers; no archive UI or dedicated tax/unit masters. |
| Purchase and sales | Multi-item drafts, confirm, cancel, complete receive/dispatch. No partial fulfillment, discounts, returns, quotation conversion or separate three-way matching. |
| Inventory | Company-wide physical/reserved/available stock, weighted average costs, stock movement history, reorder alert. No warehouse-level quantities or transfers. |
| Accounting | Automatic balanced journal lines, sales/COGS, input/output tax, AR/AP, inventory and cash/bank payments, net trial balance. No manual journal, fiscal closing, full balance sheet, cash flow or expense integration. |
| Invoices and payments | Automatic invoice/bill at fulfillment, basic PDF, unique payment refs, partial payments. No credit notes, due date/reminders, live gateway or certified GST invoice. |
| CRM, quotations, warehouses, employees, attendance, leave, payroll, projects, tasks, assets, support, approvals, expenses, notifications | Persistent basic create/edit/list/status registers. These are **not** integrated departmental workflows; no payroll calculation, attendance clock, leave balance, automatic approvals, ticket assignment rules or notifications engine. |
| Reports, settings and audit | Live reports/trial balance, print, table CSV, company details, theme, append-only-by-API audit logs. No advanced exports or before/after audit snapshots. |

## Architecture and learning path

```mermaid
flowchart LR
  Browser[React frontend] -->|REST + Bearer JWT| API[FastAPI routes]
  API --> Auth[Authentication + RBAC]
  API --> Services[Transactional business services]
  Services --> DB[(PostgreSQL or SQLite)]
  Services --> Stock[Stock movements + reservations]
  Services --> Ledger[Invoices + balanced journal]
  Stock --> DB
  Ledger --> DB
  DB --> API
```

- `frontend/src/main.tsx`: reusable views, tables, dialogs and forms; split into feature folders as a learning exercise.
- `frontend/src/config.ts`: navigation, register fields and UI roles.
- `frontend/src/api.ts`: typed fetch wrapper and PDF download.
- `backend/app/main.py`: API routes and startup/demo seed.
- `backend/app/models.py`: relational tables.
- `backend/app/schemas.py`: Pydantic input validation.
- `backend/app/security.py`: password hashing, JWT and role checks.
- `backend/app/services.py`: money, tenant scoping, order and payment business logic.
- `backend/app/db.py`: connection, transactions and SQLite writer serialization.
- `backend/tests/test_erp.py`: automated integration tests.
- `docs/ARCHITECTURE.md`: relationships, test results and next steps.

Start by reading the API docs, trace a purchase from React to FastAPI to SQL, then write a feature independently. In interviews, explain what you implemented and what the starter code provided honestly.

## Testing

```bash
cd backend
python -m pytest -q
```

The integration tests use a temporary SQLite database. They exercise the purchase-to-payment and sales-to-payment flow, journal balance, tax, PDF export, duplicate prevention, overpayment, role and tenant isolation, concurrency, cancellation, validation, rollback and extension records. For the UI, run `npm run build` in `frontend` and follow `docs/QA.md`. Frontend dependency installation was blocked by unavailable npm network access in the generation environment; the full frontend build/browser and PostgreSQL container were not run here. GitHub Actions includes build and backend test jobs.

## Security and production caveats

Use local fictional data only. Do not publish a demo instance with default secrets. Before production, implement server-side session refresh/revocation, login throttling, verified emails/password recovery, fine-grained action-level RBAC, migration tooling (Alembic), backups, HTTPS, error monitoring, real PostgreSQL concurrency tests, security review, full frontend tests, and audited accounting/tax logic. The initial schema uses `create_all`, which creates missing tables but does not migrate existing columns. The Vite development server is not intended for production hosting. Dependency ranges need lockfiles after installation. This is a modular monolith with coarse company-level write locks, not a distributed enterprise platform.

## Redesign verification

Seven SQLite API tests passed (the six original business and authorization tests plus inquiry persistence, validation and disable-switch). TypeScript/TSX transpilation and generated JavaScript syntax checks passed. The FastAPI preview served the HTML, CSS and JavaScript over HTTP. npm dependency installation could not be completed in the sandbox, so a full Vite build/type-check is not verified. Chromium blocked local URL navigation (`ERR_BLOCKED_BY_ADMINISTRATOR`), so visual/browser interaction and responsiveness checks are not verified. PostgreSQL and Docker remain untested.
