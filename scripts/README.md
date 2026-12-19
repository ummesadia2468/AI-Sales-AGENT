# Operational Scripts

- `setup_check.py` performs offline structure and Python syntax checks.
- `crawl_all.py` will orchestrate approved Texitech and TShop crawls.
- `export_backup.py` creates CSV and SQL backups using the server-only
  service-role key.

Scripts must never print or write service-role keys or customer data to logs.

