# Engineering notes

## Relational model

```mermaid
erDiagram
  COMPANIES ||--o{ USERS : owns
  COMPANIES ||--o{ PRODUCTS : owns
  COMPANIES ||--o{ PARTIES : owns
  COMPANIES ||--o{ ORDERS : owns
  PARTIES ||--o{ ORDERS : places
  ORDERS ||--|{ ORDER_LINES : contains
  PRODUCTS ||--o{ ORDER_LINES : referenced
  ORDERS ||--o| INVOICES : generates
  INVOICES ||--o{ PAYMENTS : settles
  ORDERS ||--o{ STOCK_MOVEMENTS : posts
  PRODUCTS ||--o{ STOCK_MOVEMENTS : tracks
  COMPANIES ||--o{ JOURNAL_LINES : owns
  COMPANIES ||--o{ AUDIT_LOGS : owns
  COMPANIES ||--o{ MODULE_RECORDS : owns
```

All business rows include company ID. The ORM query helpers scope IDs and list operations to the authenticated user. All write transactions lock their company row on PostgreSQL (or serialize SQLite writers with BEGIN IMMEDIATE); order status transitions prevent repeated posting. Cross-tenant ID lookups return 404. Product SKU and payment reference are unique within a company. Monetary calculations use Decimal, round line tax to two decimal places and weighted average cost to four decimal places. Average-cost rounding may produce small differences between ledger inventory and computed valuation, which should be reconciled in a production implementation. Public reporting numbers are serialized to JSON numbers for visualization; invoice/payment and journal row money fields are strings.

## API examples

Swagger: `/docs` (public documentation in local mode). Login accepts JSON, not OAuth password form; use the token from POST `/api/v1/auth/login` in Swagger's bearer authorization or use curl/Postman. Example:

```bash
curl -X POST http://localhost:8000/api/v1/auth/login -H 'Content-Type: application/json' -d '{"email":"admin@nexus.demo","password":"NexusDemo123!"}'
curl http://localhost:8000/api/v1/products -H 'Authorization: Bearer YOUR_TOKEN'
```

Order lifecycle: `POST /api/v1/purchases/orders`, then `POST /api/v1/purchases/orders/{id}/confirm`, then `POST /api/v1/purchases/orders/{id}/receive`. Sales uses `sales` and `dispatch`. Drafts or confirmed orders can be cancelled (sales reservations released). Invoices are created automatically by the same database transaction. Posted transactions are not editable or deletable from the API. Payments validate unique reference and outstanding balance. The accounting model assumes purchase invoice posting at receipt and sale invoice posting at dispatch.

## Future enhancements

1. Add proper Alembic migrations, refresh-token sessions, login throttling, password reset and user deactivation.
2. Split frontend main into components and feature folders, add React Router, TanStack Query/Table, Zod and React Hook Form.
3. Add dedicated warehouse/location balances, transfer operations, partial receipts/dispatches and returns with reversing journals.
4. Add three-way matching, real approval policies, credit notes, full chart of accounts, journal grouping, balance sheet and cash flow.
5. Replace register tables with dedicated modules, add HR privacy and employee self-service, leave balances, payroll calculations, project tracking and notifications.
6. Add Playwright UI tests and PostgreSQL concurrency tests; add server-side list pagination, indexes and workload profiling.
7. Only after core security and correctness work: barcode scanning, OCR, forecasting, AI and SaaS billing.
