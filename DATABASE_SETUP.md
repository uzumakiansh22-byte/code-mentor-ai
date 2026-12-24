# CodeMentor AI — Supabase Database Setup Guide

This guide explains how to connect CodeMentor AI to a **Supabase PostgreSQL** database locally.

> **Security reminder:** Never commit `.env` files, paste secrets into source files, or expose `SUPABASE_SERVICE_ROLE_KEY` in any frontend `VITE_*` variable.

## 1. Create a Supabase Project

1. Go to https://supabase.com and sign in.
2. Click **New project**.
3. Choose an organization, enter a project name (e.g., `codementor-ai`), set a strong database password, and pick the region closest to you.
4. Wait ~1–2 minutes for PostgreSQL and Auth provisioning to finish.

## 2. Find Your Supabase Credentials

In your Supabase project dashboard:

1. Go to **Project Settings → API** (or **Connect** / **API Keys**):
   - **Project URL** → `SUPABASE_URL` (backend) and `VITE_SUPABASE_URL` (frontend)
   - **anon / publishable public key** → `SUPABASE_ANON_KEY` (backend) and `VITE_SUPABASE_ANON_KEY` (frontend)
   - **service_role key** (optional, backend-only, **never** expose in frontend) → only needed for future server-side admin scripts; normal user API calls use the caller's verified JWT + anon key so PostgreSQL RLS is always enforced.
2. (Optional, for direct SQL / migration tooling only) Go to **Project Settings → Database → Connection string → URI** (Session/Transaction Pooler recommended for IPv4 networks):
   - `DATABASE_URL`

## 3. Configure Local Environment Files

Do **not** delete your existing Gemini/NVIDIA keys. Back up your `.env` files first if desired, then append the Supabase variables:

### `backend/.env`

```env
SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
SUPABASE_ANON_KEY=YOUR_SUPABASE_ANON_KEY
```

*(See `backend/.env.example` for the full template. `SUPABASE_SERVICE_ROLE_KEY` and `DATABASE_URL` are not required by normal runtime routes.)*

### `frontend/.env`

```env
VITE_API_URL=http://127.0.0.1:8000
VITE_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
VITE_SUPABASE_ANON_KEY=YOUR_SUPABASE_ANON_KEY
```

> **Auth note:** Under **Authentication → Providers → Email** in Supabase, Email/Password sign-in is enabled by default. For quick local testing without email delivery setup, you may temporarily disable **Confirm email** in **Authentication → Sign In / Providers → Email** (re-enable it before production deployment).

## 4. Execute the SQL Migration

1. Open your Supabase Dashboard → **SQL Editor** → **New query**.
2. Copy the entire contents of:
   `backend/database/migrations/001_initial_schema.sql`
3. Paste into the SQL Editor and click **Run**.
4. Confirm you see `Success. No rows returned`.

The migration is idempotent (`IF NOT EXISTS` / `DROP POLICY IF EXISTS`) and creates:
- Tables: `profiles`, `conversations`, `chat_messages`, `code_analysis`, `search_history`
- Composite FK `(conversation_id, user_id)` preventing cross-user message injection
- Performance indexes
- `updated_at` triggers and `on_auth_user_created` profile auto-provisioning trigger
- Row Level Security (RLS) enabled on all 5 tables with `authenticated`-only own-row policies (`anon` revoked)

## 5. Verify Tables, Triggers, and RLS Policies

Run this verification query in the Supabase **SQL Editor**:

```sql
-- Verify all 5 tables exist and have RLS enabled
SELECT tablename, rowsecurity
FROM pg_tables
WHERE schemaname = 'public'
  AND tablename IN ('profiles', 'conversations', 'chat_messages', 'code_analysis', 'search_history')
ORDER BY tablename;

-- Verify RLS policies
SELECT tablename, policyname, cmd, roles
FROM pg_policies
WHERE schemaname = 'public'
ORDER BY tablename, policyname;

-- Verify signup trigger exists on auth.users
SELECT trigger_name, event_object_table
FROM information_schema.triggers
WHERE trigger_name = 'on_auth_user_created';
```

Expected results:
- All 5 tables listed with `rowsecurity = true`.
- 4 policies per table (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) scoped to `{authenticated}` (20 policies total).
- `on_auth_user_created` trigger present on `users`.

## 6. Test the Database Connection Locally

1. Restart the backend after updating `backend/.env`:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
   ```
2. Check the database health endpoint:
   ```text
   GET http://127.0.0.1:8000/health/db
   ```
   Expected when configured and reachable:
   ```json
   {
     "status": "healthy",
     "configured": true,
     "database": "supabase_postgresql",
     "reachable": true
   }
   ```
   Expected when credentials are not yet set:
   ```json
   {
     "status": "not_configured",
     "configured": false,
     "database": "supabase_postgresql",
     "reachable": false,
     "message": "SUPABASE_URL and SUPABASE_ANON_KEY are not configured in backend/.env."
   }
   ```
3. Start the frontend (restart Vite after editing `frontend/.env`), click **Sign In** in the navbar, create an account, and test:
   - Creating a conversation and sending a chat message (persists across page refresh)
   - Running **Analyze** (saved to history automatically when signed in)
   - Reloading and deleting conversations
   - Signing in as a second test account and verifying the first user's conversations and analyses are **not** visible.

## Architecture Notes

- **How RLS stays enforced on the backend:** FastAPI never relies on `user_id` sent from the frontend. Every protected route verifies the caller's `Authorization: Bearer <token>` against Supabase Auth (`GET /auth/v1/user`), extracts `user.id`, and queries Supabase PostgREST using the anon key **plus the caller's Bearer JWT**, so PostgreSQL evaluates RLS policies directly against `auth.uid()`.
- **Guest fallback:** When Supabase env vars are missing (or a user is signed out), existing AI endpoints (`/api/analyze`, `/api/explain`, `/api/bugs`, `/api/optimize`, `/api/interview`, `/api/chat`) and session-only chat continue to work without crashing.
