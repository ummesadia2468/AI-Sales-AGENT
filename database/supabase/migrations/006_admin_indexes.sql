-- Dashboard integrity indexes.
-- Safe to apply after migrations 001 and 005.

create unique index if not exists idx_conversations_external_reference_unique
on public.conversations(external_reference)
where external_reference is not null;

create index if not exists idx_conversations_created_at_desc
on public.conversations(created_at desc);

create index if not exists idx_messages_conversation_created_desc
on public.messages(conversation_id, created_at desc);

create index if not exists idx_leads_created_at_desc
on public.leads(created_at desc);

create index if not exists idx_analytics_events_session_occurred
on public.analytics_events(session_id, occurred_at desc);
