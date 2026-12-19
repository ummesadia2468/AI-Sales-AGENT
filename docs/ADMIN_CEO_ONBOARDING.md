# Admin and CEO Onboarding

## Prerequisites

An authorized Developer creates accounts in Supabase Auth and assigns exactly
one of these roles:

- `developer`
- `ceo`

Do not grant both roles unless operationally approved.

## Developer onboarding

1. Create the authenticated Supabase user.
2. Insert the matching `public.users` profile.
3. Insert a `user_roles` row linked to the developer role.
4. Verify `/api/v1/admin/status`.
5. Verify read and database usage endpoints.
6. Document MFA/password-recovery policy.
7. Record the account owner and review date.

## CEO onboarding

1. Create the authenticated Supabase user.
2. Assign only the `ceo` role.
3. Verify dashboard overview, leads, conversations, and reports.
4. Verify denial of Developer-only database usage endpoints.
5. Enable MFA and restrict sharing of exported reports.

## Access review

Review role assignments monthly or whenever staff roles change. Remove users
through an authorized account-disable process and export audit data only when
required for approved operations.
