# RWT Jobs — system map

See the project notes for the full overview. Quick map:

- **Public service** `supabase/functions/portal` — token-gated actions: intake, sub_view/sub_submit/sub_visit/sub_home,
  estimate_view/sign/decline, invoice_view/checkout, job_view/update, tenant_view/submit, track_view/track_pick_visit.
- **inspection-ai** — signed-in users only; Claude reads the inspection PDF/photos and drafts a priced work order.
- **review-requests** — called hourly by the database scheduler with a key stored in the locked `app_secrets` table.
- **Database** — all tables use row-level security. Portal users go through security-definer functions
  (`portal_overview`, `portal_property`, `customer_stage`, ...). The migration history in Supabase is the schema record.

## Routes
| Who | Route |
| --- | --- |
| Office | `#/` Today, `#/request/:id`, `#/inspections`, `#/people`, `#/subs`, `#/settings`, `#/new` |
| Customer | `#/quote`, `#/track/:t`, `#/e/:t`, `#/i/:t`, `#/portal` |
| Tenant | `#/t/:t` |
| Sub | `#/sub/:t` (job board), `#/s/:t` (price / visit), `#/w/:t` (work order) |
