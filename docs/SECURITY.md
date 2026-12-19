# Security and Privacy

## Required Controls

- Verify JWTs or Supabase Auth tokens on every protected endpoint.
- Authorize each operation against developer or CEO permissions.
- Use password hashing for locally stored credentials.
- Validate all request schemas and maximum input lengths.
- Apply rate limiting to public chat and lead endpoints.
- Restrict CORS to approved HTTPS origins in production.
- Use HTTPS in production.
- Keep service-role credentials backend-only.
- Enable PostgreSQL Row Level Security and reviewed role policies.
- Audit authentication, authorization, lead changes, crawl events, and
  configuration changes.
- Provide consent, retention, export, correction, and deletion controls.

## Privacy

Capture only consented lead fields. Do not log full conversation content,
customer identifiers, tokens, or secrets in application logs. Define retention
periods before production data collection.

## Implemented Controls

JWT/Supabase authentication and CEO/Developer role dependencies are implemented.
Public chat sessions use signed IDs and HttpOnly cookies. Public chat and lead
endpoints use rate limiting. CORS is restricted to configured origins.
Supabase RLS, role policies, CSV formula neutralization, and production secret
startup validation are implemented and tested.

## Release Conditions

Live Supabase RLS, staging form confirmation, backup restore, hosted AI,
and approved-domain HTTPS still require authorized environment testing.
The repository must not be described as production-ready until those external
checks are verified.

