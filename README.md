# Running With Tools: Jobs

Web app for Running With Tools Handyman: quote requests, sub pricing, customer estimates with e-signature, scheduling, work orders, invoices and payments.

## Pages
| Address | Who | What |
| --- | --- | --- |
| `#/` | Owner (login) | Job list, every job's full lifecycle |
| `#/quote` | Public | Customer quote request form |
| `#/s/<token>` | Sub (private link) | See job, submit price |
| `#/e/<token>` | Customer (private link) | View estimate + agreement, sign, suggest times |
| `#/w/<token>` | Sub (private link) | Work order, mark job complete |
| `#/i/<token>` | Customer (private link) | Invoice, pay by card |

## How it's built
- **Front end:** React + Vite, hosted free on GitHub Pages (deployed automatically on every push to `main`).
- **Database, login, backend:** Supabase project **RWT Jobs** (`egjkkbgirefvpqealihs`).
  - All tables use row-level security: only emails listed in `admin_emails` can read or change data.
  - Subs and customers never log in. They reach only their own job through the `portal` edge function using a long random token.
- **Payments:** Stripe Checkout (card details never touch this app).
- **Email alerts to the owner:** Resend (optional).

## Secrets (set in Supabase → Edge Functions → Secrets, never in this repo)
- `STRIPE_SECRET_KEY` turns on "Pay by card"
- `STRIPE_WEBHOOK_SECRET` confirms payments automatically
- `RESEND_API_KEY` (and optional `RESEND_FROM`) emails you when requests, prices and signatures come in

## Develop
```
npm install
npm run dev
```
