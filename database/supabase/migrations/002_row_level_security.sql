-- Supabase Row Level Security policies.
-- Developer/Admin: full access.
-- CEO: read-only access to explicitly authorized data.

create or replace function public.has_role(role_name text)
returns boolean
language sql
stable
security definer
set search_path = pg_catalog, public
as $$
    select exists (
        select 1
        from public.user_roles as user_role
        join public.roles as role
            on role.id = user_role.role_id
        where user_role.user_id = auth.uid()
            and role.name = role_name
    );
$$;

revoke all on function public.has_role(text) from public;
grant execute on function public.has_role(text) to authenticated;

alter table public.roles enable row level security;
alter table public.users enable row level security;
alter table public.user_roles enable row level security;
alter table public.customers enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.leads enable row level security;
alter table public.lead_activities enable row level security;
alter table public.products enable row level security;
alter table public.product_sources enable row level security;
alter table public.product_price_history enable row level security;
alter table public.crawl_jobs enable row level security;
alter table public.crawl_logs enable row level security;
alter table public.knowledge_documents enable row level security;
alter table public.analytics_events enable row level security;

alter table public.roles force row level security;
alter table public.users force row level security;
alter table public.user_roles force row level security;
alter table public.customers force row level security;
alter table public.conversations force row level security;
alter table public.messages force row level security;
alter table public.leads force row level security;
alter table public.lead_activities force row level security;
alter table public.products force row level security;
alter table public.product_sources force row level security;
alter table public.product_price_history force row level security;
alter table public.crawl_jobs force row level security;
alter table public.crawl_logs force row level security;
alter table public.knowledge_documents force row level security;
alter table public.analytics_events force row level security;

drop policy if exists developer_admin_all on public.roles;
create policy developer_admin_all
on public.roles
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_roles on public.roles;
create policy ceo_read_roles
on public.roles
for select
to authenticated
using (public.has_role('ceo'));

drop policy if exists developer_admin_all on public.users;
create policy developer_admin_all
on public.users
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists authenticated_read_own_user on public.users;
create policy authenticated_read_own_user
on public.users
for select
to authenticated
using (id = auth.uid());

drop policy if exists developer_admin_all on public.user_roles;
create policy developer_admin_all
on public.user_roles
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists authenticated_read_own_roles on public.user_roles;
create policy authenticated_read_own_roles
on public.user_roles
for select
to authenticated
using (user_id = auth.uid());

drop policy if exists developer_admin_all on public.customers;
create policy developer_admin_all
on public.customers
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_approved_customers on public.customers;
create policy ceo_read_approved_customers
on public.customers
for select
to authenticated
using (
    public.has_role('ceo')
    and ceo_approved
);

drop policy if exists developer_admin_all on public.conversations;
create policy developer_admin_all
on public.conversations
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_approved_conversations on public.conversations;
create policy ceo_read_approved_conversations
on public.conversations
for select
to authenticated
using (
    public.has_role('ceo')
    and ceo_approved
);

drop policy if exists developer_admin_all on public.messages;
create policy developer_admin_all
on public.messages
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_approved_messages on public.messages;
create policy ceo_read_approved_messages
on public.messages
for select
to authenticated
using (
    public.has_role('ceo')
    and exists (
        select 1
        from public.conversations as conversation
        where conversation.id = messages.conversation_id
            and conversation.ceo_approved
    )
);

drop policy if exists developer_admin_all on public.leads;
create policy developer_admin_all
on public.leads
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_approved_leads on public.leads;
create policy ceo_read_approved_leads
on public.leads
for select
to authenticated
using (
    public.has_role('ceo')
    and ceo_approved
);

drop policy if exists developer_admin_all on public.lead_activities;
create policy developer_admin_all
on public.lead_activities
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_approved_lead_activities on public.lead_activities;
create policy ceo_read_approved_lead_activities
on public.lead_activities
for select
to authenticated
using (
    public.has_role('ceo')
    and exists (
        select 1
        from public.leads as lead
        where lead.id = lead_activities.lead_id
            and lead.ceo_approved
    )
);

drop policy if exists developer_admin_all on public.products;
create policy developer_admin_all
on public.products
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_products on public.products;
create policy ceo_read_products
on public.products
for select
to authenticated
using (public.has_role('ceo'));

drop policy if exists developer_admin_all on public.product_sources;
create policy developer_admin_all
on public.product_sources
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_product_sources on public.product_sources;
create policy ceo_read_product_sources
on public.product_sources
for select
to authenticated
using (public.has_role('ceo'));

drop policy if exists developer_admin_all on public.product_price_history;
create policy developer_admin_all
on public.product_price_history
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_price_history on public.product_price_history;
create policy ceo_read_price_history
on public.product_price_history
for select
to authenticated
using (public.has_role('ceo'));

drop policy if exists developer_admin_all on public.crawl_jobs;
create policy developer_admin_all
on public.crawl_jobs
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists developer_admin_all on public.crawl_logs;
create policy developer_admin_all
on public.crawl_logs
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists developer_admin_all on public.knowledge_documents;
create policy developer_admin_all
on public.knowledge_documents
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_knowledge on public.knowledge_documents;
create policy ceo_read_knowledge
on public.knowledge_documents
for select
to authenticated
using (public.has_role('ceo'));

drop policy if exists developer_admin_all on public.analytics_events;
create policy developer_admin_all
on public.analytics_events
for all
to authenticated
using (public.has_role('developer'))
with check (public.has_role('developer'));

drop policy if exists ceo_read_visible_analytics on public.analytics_events;
create policy ceo_read_visible_analytics
on public.analytics_events
for select
to authenticated
using (
    public.has_role('ceo')
    and ceo_visible
);

grant usage on schema public to authenticated;
grant select on all tables in schema public to authenticated;
grant insert, update, delete on all tables in schema public to authenticated;

revoke all on all tables in schema public from anon;
grant all on all tables in schema public to service_role;

