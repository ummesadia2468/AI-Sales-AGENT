# React Admin Dashboard

This Vite + React + TypeScript application is a Supabase-authenticated
admin/CEO dashboard connected to server-side FastAPI reports.

- `src/App.tsx` implements login, role display, metrics, filters, tables,
  conversation history, product/service demand, crawl/knowledge status, and exports.
- `src/main.tsx` mounts React.
- `vite.config.ts` defines local development settings.
- `tsconfig.json` enables strict TypeScript.
- Configure `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and
  `VITE_API_URL` before running against live services.
- Only public application configuration may appear in browser code.
- Never place Supabase service-role keys or webhook secrets in Vite variables.

