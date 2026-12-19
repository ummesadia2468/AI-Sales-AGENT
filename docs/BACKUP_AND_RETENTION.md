# Backup and Retention

## Supabase backups

Production backup availability depends on the selected Supabase plan. Enable
point-in-time recovery or scheduled database backups in the Supabase project
before production use. Never store the service-role key in a browser or
WordPress PHP theme.

The server-side export utility in `database/supabase/export.py` provides
application-level CSV/SQL exports. It must only run with a service-role
credential on a secured server. Periodically restore a recent export into a
staging Supabase project and verify row counts and application reads.

## Retention

The staging migration `007_data_retention.sql` creates
`purge_expired_sales_data(retention_days)`. It purges expired analytics,
messages, and closed or archived conversations. It does not delete customers
or leads unless a separate authorized legal/consent review defines that policy.

Schedule the function through an authorized Supabase scheduled job or backend
cron. Before enabling, confirm:

- the approved retention period;
- consent and deletion requirements;
- backup retention;
- audit requirements;
- a staging dry run and restore test.
