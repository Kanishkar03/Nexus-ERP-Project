# QA checklist

Backend test run in this environment: **6 passed** (SQLite, API integration). PostgreSQL and browser behavior have not been verified here.

| Case | Expected result |
|---|---|
| Login with wrong password | Clear 401 error, no session |
| Register a new company | Empty independent workspace |
| Create product with negative price | Validation error |
| Confirm sale above available stock | 409, no reservation |
| Confirm concurrent orders exceeding stock | Only one succeeds (tested SQLite) |
| Receive purchase twice | Second request fails |
| Cancel confirmed sale | Reserved stock released |
| Dispatch sale | Stock decreases, invoice and journal created |
| Record partial and final payment | Partial then Paid |
| Record duplicate or overpayment | Rejected, journal unchanged |
| View another company's record ID | 404 |
| Auditor attempts create | 403 |
| Invoice PDF button | Downloads PDF |
| Trial balance | Debit and credit totals equal |
| Mobile layout | Sidebar drawer, scrollable tables |
| Theme | Dark/light setting persists |
| Table search, status, sorting, pagination, CSV | Correct filtered results |

Manual UI steps are pending until dependencies can be installed. Check npm build, browser console, keyboard navigation and mobile widths. Do not claim these manual cases passed until you run them.

## UI redesign v2.0
- 7/7 backend integration tests passed on SQLite.
- Source transpilation and JS syntax check passed.
- HTML/CSS/JS served by FastAPI preview.
- Browser navigation blocked by execution environment, Vite build and actual browser interaction not verified.
- Manual acceptance checklist: open home; switch suite and report tabs; expand solutions; submit fictional inquiry; sign in with demo; navigate products and sales; create and dispatch an order; switch themes; sign out; check at 390px and 1440px.
