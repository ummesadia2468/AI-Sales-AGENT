# Supabase Database Schema

The primary database is PostgreSQL on Supabase Free Plan. The schema is
implemented by the ordered migrations in
`database/supabase/migrations/`.

## Migration Sequence

1. `001_supabase_primary.sql` creates normalized tables, constraints, indexes,
   timestamps, triggers, and the auth-user profile trigger.
2. `002_row_level_security.sql` creates the role helper and RLS policies.
3. `003_monitoring.sql` creates service-role-only database health and usage
   RPC functions.
4. `004_tshop_price_history.sql` adds discounted-price support for TShop
   catalogue observations.

No paid Supabase feature is required.

## Core Relationships

```text
auth.users
    -> users
       -> user_roles -> roles

customers
    -> leads
       -> lead_activities
    -> conversations
       -> messages

products
    -> product_sources
       -> product_price_history
    -> product_price_history

crawl_jobs
    -> crawl_logs
    -> knowledge_documents

customers / conversations / leads
    -> analytics_events
```

`conversations.lead_id` is optional, so a conversation can exist before a lead
is qualified. This avoids a circular foreign key between leads and conversations.

## Tables

### Users and Roles

- `roles` contains `developer` and `ceo`.
- `users` mirrors an authenticated Supabase Auth user.
- `user_roles` is a normalized many-to-many assignment table.
- `auth.users` inserts automatically create a `public.users` profile.

The `developer` role is the Developer/Admin role with full operational access.
The `ceo` role is read-only.

### Customers, Conversations, Messages, and Leads

- `customers` holds consent information and explicit CEO approval.
- `leads` holds qualification fields, budget amount/currency, quantity,
  requirements, timeline, source URL, and approval.
- `conversations` tracks channel, status, and optional lead/customer links.
- `messages` stores conversation history and source references.
- `lead_activities` provides an append-oriented lead audit trail.

### Products and Source Facts

- `products` contains canonical product identity and description.
- `product_sources` stores source URL, external ID, retrieval timestamp,
  raw snapshot, content hash, and verification status.
- `product_price_history` stores immutable observed price and availability
  facts. It references both the product and source record.

Prices and availability are never copied into the product table. This prevents
the current value from losing its source and retrieval timestamp.

### Crawls and Knowledge

- `crawl_jobs` records source, status, configuration, timing, requester, and
  errors.
- `crawl_logs` records per-job crawl events.
- `knowledge_documents` stores source-grounded content, content hash,
  retrieval timestamp, crawl job, status, and chunk count.

### Analytics

- `analytics_events` stores event type, session, customer/conversation/lead
  links, event data, occurrence time, and CEO visibility.

## Integrity and Indexes

Every table has `created_at` and `updated_at`. Before-update triggers maintain
`updated_at`. Foreign keys use `CASCADE`, `SET NULL`, or `RESTRICT` according
to the relationship.

Indexes cover:

- Foreign keys and common joins.
- Lead status and creation time.
- Conversation/message ordering.
- CEO approval flags.
- Product name search.
- Price history time series.
- Crawl status and time.
- Knowledge source/retrieval time.
- Analytics event type/time and links.

## Row Level Security

RLS is enabled and forced on every application table.

- The `developer` role has full CRUD access.
- The `ceo` role has SELECT-only access.
- CEO access is restricted by:
  - `customers.ceo_approved`
  - `conversations.ceo_approved`
  - `leads.ceo_approved`
  - approved conversation/lead relationships
  - `analytics_events.ceo_visible`
- CEO can read product, source, price-history, and knowledge data.
- CEO cannot access crawl jobs or crawl logs.
- Anonymous users receive no table privileges.
- The backend service role has full access and bypasses RLS.

The service-role key must remain in backend-only environment variables.

## Backend Authorization

Protected backend endpoints verify a Supabase Auth bearer token and then query
the `developer` role using the server-only service-role client. The database
RLS policies provide defense in depth.

## Health and Usage

`003_monitoring.sql` creates:

- `get_database_health()` for database size, public-schema size, table count,
  active connections, and max connections.
- `get_database_usage()` for estimated rows and storage/index/scan statistics.

These RPCs are executable only by `service_role`. Supabase Free Plan bandwidth
usage is visible in the Supabase dashboard; SQL cannot retrieve dashboard
bandwidth counters.

## Backup and Export

Run the server-side utility:

```powershell
python scripts\export_backup.py --format all --output backups
python scripts\export_backup.py --format csv --table leads --output backups
python scripts\export_backup.py --format sql --table leads --output backups
```

The utility uses `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`. It writes CSV
or SQL files locally and never prints credentials.

## Bootstrap

After creating the first Supabase Auth user, assign the `developer` role from
the Supabase SQL editor using the service-role/database owner context:

```sql
insert into public.user_roles (user_id, role_id)
select
    '<auth-user-uuid>'::uuid,
    id
from public.roles
where name = 'developer'
on conflict do nothing;
```

Do not place that UUID or any key in browser code.

