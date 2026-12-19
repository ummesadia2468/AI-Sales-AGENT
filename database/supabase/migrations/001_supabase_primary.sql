-- Supabase Free Plan primary database schema.
-- Apply with the Supabase SQL editor or a PostgreSQL migration runner.
-- This migration creates normalized application tables only.

create extension if not exists pgcrypto;

create table public.roles (
    id uuid primary key default gen_random_uuid(),
    name text not null unique
        check (name in ('developer', 'ceo')),
    description text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.users (
    id uuid primary key references auth.users(id) on delete cascade,
    email text unique,
    display_name text,
    active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.user_roles (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    role_id uuid not null references public.roles(id) on delete restrict,
    granted_by uuid references public.users(id) on delete set null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_id, role_id)
);

create table public.customers (
    id uuid primary key default gen_random_uuid(),
    name text not null check (length(btrim(name)) > 0),
    email text,
    phone text,
    company text,
    consent_at timestamptz,
    consent_version text,
    ceo_approved boolean not null default false,
    approved_by uuid references public.users(id) on delete set null,
    approved_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.leads (
    id uuid primary key default gen_random_uuid(),
    customer_id uuid references public.customers(id) on delete set null,
    status text not null default 'new'
        check (
            status in (
                'new',
                'qualified',
                'contacted',
                'nurturing',
                'converted',
                'closed',
                'rejected'
            )
        ),
    requirements text not null check (length(btrim(requirements)) > 0),
    quantity integer check (quantity is null or quantity > 0),
    budget_amount numeric(14, 2)
        check (budget_amount is null or budget_amount >= 0),
    budget_currency text
        check (
            budget_currency is null
            or length(budget_currency) = 3
        ),
    purchase_timeline text,
    source_url text,
    ceo_approved boolean not null default false,
    approved_by uuid references public.users(id) on delete set null,
    approved_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.conversations (
    id uuid primary key default gen_random_uuid(),
    customer_id uuid references public.customers(id) on delete set null,
    lead_id uuid references public.leads(id) on delete set null,
    status text not null default 'active'
        check (status in ('active', 'closed', 'archived')),
    channel text not null default 'widget'
        check (channel in ('widget', 'web', 'phone', 'manual')),
    external_reference text,
    ceo_approved boolean not null default false,
    approved_by uuid references public.users(id) on delete set null,
    approved_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.messages (
    id uuid primary key default gen_random_uuid(),
    conversation_id uuid not null
        references public.conversations(id) on delete cascade,
    role text not null
        check (role in ('user', 'assistant', 'system')),
    content text not null check (length(btrim(content)) > 0),
    sources jsonb not null default '[]'::jsonb,
    model text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.lead_activities (
    id uuid primary key default gen_random_uuid(),
    lead_id uuid not null references public.leads(id) on delete cascade,
    actor_user_id uuid references public.users(id) on delete set null,
    activity_type text not null
        check (
            activity_type in (
                'created',
                'status_changed',
                'assigned',
                'contacted',
                'note',
                'approved',
                'rejected'
            )
        ),
    old_status text,
    new_status text,
    details jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.products (
    id uuid primary key default gen_random_uuid(),
    name text not null check (length(btrim(name)) > 0),
    description text,
    canonical_url text,
    status text not null default 'active'
        check (status in ('active', 'inactive', 'discontinued')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.product_sources (
    id uuid primary key default gen_random_uuid(),
    product_id uuid not null
        references public.products(id) on delete cascade,
    source_name text not null,
    external_id text not null,
    source_url text not null,
    retrieved_at timestamptz not null,
    raw_snapshot jsonb,
    content_hash text,
    is_verified boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (source_name, external_id)
);

create table public.product_price_history (
    id uuid primary key default gen_random_uuid(),
    product_id uuid not null
        references public.products(id) on delete cascade,
    source_record_id uuid not null
        references public.product_sources(id) on delete restrict,
    price numeric(14, 2) not null check (price >= 0),
    currency text not null check (length(currency) = 3),
    availability text,
    recorded_at timestamptz not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (product_id, source_record_id, recorded_at)
);

create table public.crawl_jobs (
    id uuid primary key default gen_random_uuid(),
    source_name text not null,
    source_url text not null,
    status text not null default 'queued'
        check (
            status in (
                'queued',
                'running',
                'succeeded',
                'failed',
                'cancelled'
            )
        ),
    requested_by uuid references public.users(id) on delete set null,
    config_snapshot jsonb not null default '{}'::jsonb,
    started_at timestamptz,
    completed_at timestamptz,
    error_message text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.crawl_logs (
    id uuid primary key default gen_random_uuid(),
    crawl_job_id uuid not null
        references public.crawl_jobs(id) on delete cascade,
    level text not null
        check (level in ('debug', 'info', 'warning', 'error')),
    message text not null,
    page_url text,
    details jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.knowledge_documents (
    id uuid primary key default gen_random_uuid(),
    source_url text not null,
    title text,
    document_type text not null
        check (
            document_type in (
                'company',
                'service',
                'solution',
                'policy',
                'product',
                'other'
            )
        ),
    content text not null check (length(btrim(content)) > 0),
    content_hash text not null,
    source_retrieved_at timestamptz not null,
    crawl_job_id uuid references public.crawl_jobs(id) on delete set null,
    status text not null default 'pending'
        check (status in ('pending', 'indexed', 'failed', 'stale')),
    chunk_count integer not null default 0 check (chunk_count >= 0),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (source_url, content_hash)
);

create table public.analytics_events (
    id uuid primary key default gen_random_uuid(),
    event_type text not null check (length(btrim(event_type)) > 0),
    customer_id uuid references public.customers(id) on delete set null,
    conversation_id uuid
        references public.conversations(id) on delete set null,
    lead_id uuid references public.leads(id) on delete set null,
    session_id text,
    event_data jsonb not null default '{}'::jsonb,
    ceo_visible boolean not null default false,
    occurred_at timestamptz not null default now(),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

insert into public.roles (name, description)
values
    (
        'developer',
        'System developer/admin with full operational permissions'
    ),
    (
        'ceo',
        'Read-only access to explicitly authorized business data'
    )
on conflict (name) do update
set description = excluded.description;

create index idx_users_active on public.users(active);
create index idx_user_roles_user on public.user_roles(user_id);
create index idx_user_roles_role on public.user_roles(role_id);

create unique index idx_customers_email_unique
    on public.customers(lower(email))
    where email is not null;
create index idx_customers_company on public.customers(company);
create index idx_customers_created_at
    on public.customers(created_at desc);

create index idx_conversations_customer
    on public.conversations(customer_id);
create index idx_conversations_lead on public.conversations(lead_id);
create index idx_conversations_status on public.conversations(status);
create index idx_conversations_created_at
    on public.conversations(created_at desc);
create index idx_conversations_ceo_approved
    on public.conversations(ceo_approved, created_at desc);

create index idx_messages_conversation_created
    on public.messages(conversation_id, created_at);
create index idx_messages_role on public.messages(role);

create index idx_leads_customer on public.leads(customer_id);
create index idx_leads_status on public.leads(status);
create index idx_leads_created_at on public.leads(created_at desc);
create index idx_leads_ceo_approved
    on public.leads(ceo_approved, created_at desc);

create index idx_lead_activities_lead_created
    on public.lead_activities(lead_id, created_at desc);
create index idx_lead_activities_actor
    on public.lead_activities(actor_user_id);

create index idx_products_name
    on public.products
    using gin(to_tsvector('english', name));
create index idx_products_status on public.products(status);
create unique index idx_products_canonical_url_unique
    on public.products(canonical_url)
    where canonical_url is not null;

create index idx_product_sources_product
    on public.product_sources(product_id);
create index idx_product_sources_name_external
    on public.product_sources(source_name, external_id);
create index idx_product_sources_retrieved
    on public.product_sources(retrieved_at desc);

create index idx_price_history_product_recorded
    on public.product_price_history(product_id, recorded_at desc);
create index idx_price_history_source
    on public.product_price_history(source_record_id);

create index idx_crawl_jobs_source
    on public.crawl_jobs(source_name, started_at desc);
create index idx_crawl_jobs_status on public.crawl_jobs(status);

create index idx_crawl_logs_job_created
    on public.crawl_logs(crawl_job_id, created_at desc);
create index idx_crawl_logs_level on public.crawl_logs(level);

create index idx_knowledge_documents_source_url
    on public.knowledge_documents(source_url);
create index idx_knowledge_documents_status
    on public.knowledge_documents(status);
create index idx_knowledge_documents_retrieved
    on public.knowledge_documents(source_retrieved_at desc);
create index idx_knowledge_documents_crawl_job
    on public.knowledge_documents(crawl_job_id);

create index idx_analytics_events_type
    on public.analytics_events(event_type);
create index idx_analytics_events_occurred
    on public.analytics_events(occurred_at desc);
create index idx_analytics_events_customer
    on public.analytics_events(customer_id);
create index idx_analytics_events_conversation
    on public.analytics_events(conversation_id);
create index idx_analytics_events_lead
    on public.analytics_events(lead_id);
create index idx_analytics_events_ceo_visible
    on public.analytics_events(ceo_visible, occurred_at desc);

create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = pg_catalog, public
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

create or replace function public.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = pg_catalog, public
as $$
begin
    insert into public.users (id, email, display_name)
    values (
        new.id,
        new.email,
        coalesce(
            new.raw_user_meta_data ->> 'display_name',
            new.email
        )
    )
    on conflict (id) do update
    set
        email = excluded.email,
        display_name = coalesce(
            public.users.display_name,
            excluded.display_name
        );

    return new;
end;
$$;

create trigger on_auth_user_created
after insert on auth.users
for each row
execute function public.handle_new_auth_user();

create trigger set_roles_updated_at
before update on public.roles
for each row
execute function public.set_updated_at();

create trigger set_users_updated_at
before update on public.users
for each row
execute function public.set_updated_at();

create trigger set_user_roles_updated_at
before update on public.user_roles
for each row
execute function public.set_updated_at();

create trigger set_customers_updated_at
before update on public.customers
for each row
execute function public.set_updated_at();

create trigger set_leads_updated_at
before update on public.leads
for each row
execute function public.set_updated_at();

create trigger set_conversations_updated_at
before update on public.conversations
for each row
execute function public.set_updated_at();

create trigger set_messages_updated_at
before update on public.messages
for each row
execute function public.set_updated_at();

create trigger set_lead_activities_updated_at
before update on public.lead_activities
for each row
execute function public.set_updated_at();

create trigger set_products_updated_at
before update on public.products
for each row
execute function public.set_updated_at();

create trigger set_product_sources_updated_at
before update on public.product_sources
for each row
execute function public.set_updated_at();

create trigger set_price_history_updated_at
before update on public.product_price_history
for each row
execute function public.set_updated_at();

create trigger set_crawl_jobs_updated_at
before update on public.crawl_jobs
for each row
execute function public.set_updated_at();

create trigger set_crawl_logs_updated_at
before update on public.crawl_logs
for each row
execute function public.set_updated_at();

create trigger set_knowledge_documents_updated_at
before update on public.knowledge_documents
for each row
execute function public.set_updated_at();

create trigger set_analytics_events_updated_at
before update on public.analytics_events
for each row
execute function public.set_updated_at();

