-- Inquiry form integration metadata.
-- This does not modify the Texitech WordPress form.

alter table public.leads
add column if not exists conversation_id text;

alter table public.leads
add column if not exists dedup_key text;

create unique index if not exists idx_leads_dedup_key_unique
on public.leads(dedup_key)
where dedup_key is not null;

alter table public.leads
add column if not exists lead_stage text not null default 'qualified_lead'
check (
    lead_stage in (
        'visitor',
        'interested_customer',
        'qualified_lead',
        'form_submitted_lead'
    )
);
