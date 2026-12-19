-- Explicit data-retention controls.
-- Run purge_expired_sales_data() from an authorized scheduled job only.

create or replace function public.purge_expired_sales_data(
    retention_days integer default 730
)
returns table (
    deleted_conversations integer,
    deleted_messages integer,
    deleted_analytics_events integer
)
language plpgsql
security definer
set search_path = pg_catalog, public
as $$
declare
    cutoff timestamptz := now() - make_interval(days => greatest(retention_days, 1));
    conversation_count integer := 0;
    message_count integer := 0;
    analytics_count integer := 0;
begin
    select count(*) into analytics_count
    from public.analytics_events
    where occurred_at < cutoff;
    delete from public.analytics_events
    where occurred_at < cutoff;

    select count(*) into message_count
    from public.messages
    where created_at < cutoff;
    delete from public.messages
    where created_at < cutoff;

    select count(*) into conversation_count
    from public.conversations
    where created_at < cutoff
      and status in ('closed', 'archived');
    delete from public.conversations
    where created_at < cutoff
      and status in ('closed', 'archived');

    deleted_conversations := conversation_count;
    deleted_messages := message_count;
    deleted_analytics_events := analytics_count;
    return next;
end;
$$;

revoke all on function public.purge_expired_sales_data(integer) from public, authenticated;
grant execute on function public.purge_expired_sales_data(integer) to service_role;
