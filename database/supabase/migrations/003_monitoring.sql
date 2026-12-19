-- Free-plan database health and usage monitoring.
-- Only the backend service-role can execute these functions.

create or replace function public.get_database_health()
returns table (
    status text,
    database_size_bytes bigint,
    public_schema_size_bytes bigint,
    table_count bigint,
    active_connections bigint,
    max_connections integer
)
language sql
stable
security definer
set search_path = pg_catalog, public
as $$
    select
        'ok'::text as status,
        pg_database_size(current_database()) as database_size_bytes,
        coalesce(
            sum(
                pg_total_relation_size(
                    format('%I.%I', schemaname, tablename)::regclass
                )
            ),
            0
        )::bigint as public_schema_size_bytes,
        count(*)::bigint as table_count,
        (
            select count(*)::bigint
            from pg_stat_activity
            where datname = current_database()
                and state = 'active'
        ) as active_connections,
        current_setting('max_connections')::integer as max_connections
    from pg_tables
    where schemaname = 'public';
$$;

create or replace function public.get_database_usage()
returns table (
    table_name text,
    row_count_estimate bigint,
    total_bytes bigint,
    table_bytes bigint,
    index_bytes bigint,
    seq_scan bigint,
    idx_scan bigint,
    n_tup_ins bigint,
    n_tup_upd bigint,
    n_tup_del bigint
)
language sql
stable
security definer
set search_path = pg_catalog, public
as $$
    select
        stat.relname::text as table_name,
        stat.n_live_tup::bigint as row_count_estimate,
        pg_total_relation_size(stat.relid)::bigint as total_bytes,
        pg_relation_size(stat.relid)::bigint as table_bytes,
        pg_indexes_size(stat.relid)::bigint as index_bytes,
        stat.seq_scan::bigint as seq_scan,
        stat.idx_scan::bigint as idx_scan,
        stat.n_tup_ins::bigint as n_tup_ins,
        stat.n_tup_upd::bigint as n_tup_upd,
        stat.n_tup_del::bigint as n_tup_del
    from pg_stat_user_tables as stat
    join pg_class as cls
        on cls.oid = stat.relid
    join pg_namespace as namespace
        on namespace.oid = cls.relnamespace
    where namespace.nspname = 'public'
    order by stat.relname;
$$;

revoke all on function public.get_database_health() from public, authenticated;
revoke all on function public.get_database_usage() from public, authenticated;
grant execute on function public.get_database_health() to service_role;
grant execute on function public.get_database_usage() to service_role;

