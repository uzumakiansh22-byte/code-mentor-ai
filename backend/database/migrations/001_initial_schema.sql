-- =============================================================================
-- CodeMentor AI — Initial Supabase PostgreSQL Schema Migration
-- File: backend/database/migrations/001_initial_schema.sql
--
-- How to apply:
--   1. Open your Supabase Dashboard -> SQL Editor -> New Query
--   2. Paste the entire contents of this file and click "Run"
--
-- Security model:
--   - Every user-owned table enables Row Level Security (RLS).
--   - `anon` role has no access to user-owned tables.
--   - `authenticated` users can only SELECT/INSERT/UPDATE/DELETE their own rows
--     where `auth.uid()` matches the row owner.
--   - Composite FK on chat_messages prevents cross-user message injection even
--     at the database constraint level.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- -----------------------------------------------------------------------------
-- 1. Tables
-- -----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS public.profiles (
    id uuid PRIMARY KEY REFERENCES auth.users (id) ON DELETE CASCADE,
    username text,
    email text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT profiles_username_length CHECK (
        username IS NULL OR char_length(trim(username)) BETWEEN 2 AND 50
    ),
    CONSTRAINT profiles_email_nonempty CHECK (char_length(trim(email)) > 0)
);

CREATE TABLE IF NOT EXISTS public.conversations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES auth.users (id) ON DELETE CASCADE,
    title text NOT NULL DEFAULT 'New mentor chat',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT conversations_title_length CHECK (char_length(trim(title)) BETWEEN 1 AND 200),
    CONSTRAINT conversations_id_user_unique UNIQUE (id, user_id)
);

CREATE TABLE IF NOT EXISTS public.chat_messages (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id uuid NOT NULL,
    user_id uuid NOT NULL REFERENCES auth.users (id) ON DELETE CASCADE,
    role text NOT NULL,
    content text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT chat_messages_role_check CHECK (role IN ('user', 'assistant')),
    CONSTRAINT chat_messages_content_nonempty CHECK (char_length(trim(content)) > 0),
    CONSTRAINT chat_messages_conversation_owner_fk
        FOREIGN KEY (conversation_id, user_id)
        REFERENCES public.conversations (id, user_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS public.code_analysis (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES auth.users (id) ON DELETE CASCADE,
    analysis_type text NOT NULL,
    programming_language text NOT NULL,
    input_code text NOT NULL,
    result jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT code_analysis_type_check CHECK (
        analysis_type IN ('full', 'explain', 'debug', 'optimize', 'interview')
    ),
    CONSTRAINT code_analysis_language_length CHECK (
        char_length(trim(programming_language)) BETWEEN 1 AND 50
    ),
    CONSTRAINT code_analysis_code_nonempty CHECK (char_length(trim(input_code)) > 0)
);

CREATE TABLE IF NOT EXISTS public.search_history (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES auth.users (id) ON DELETE CASCADE,
    activity_type text NOT NULL,
    input_data jsonb NOT NULL DEFAULT '{}'::jsonb,
    output_data jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT search_history_activity_type_check CHECK (
        activity_type IN ('analysis', 'explain', 'debug', 'optimize', 'interview', 'chat', 'search')
    )
);

-- -----------------------------------------------------------------------------
-- 2. Indexes
-- -----------------------------------------------------------------------------

CREATE UNIQUE INDEX IF NOT EXISTS idx_profiles_username_lower
    ON public.profiles (lower(username))
    WHERE username IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_conversations_user_updated
    ON public.conversations (user_id, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_chat_messages_conversation_created
    ON public.chat_messages (conversation_id, created_at ASC);

CREATE INDEX IF NOT EXISTS idx_chat_messages_user_created
    ON public.chat_messages (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_code_analysis_user_created
    ON public.code_analysis (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_code_analysis_user_type_created
    ON public.code_analysis (user_id, analysis_type, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_search_history_user_created
    ON public.search_history (user_id, created_at DESC);

-- -----------------------------------------------------------------------------
-- 3. Trigger functions & triggers
-- -----------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_profiles_updated_at ON public.profiles;
CREATE TRIGGER trg_profiles_updated_at
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_conversations_updated_at ON public.conversations;
CREATE TRIGGER trg_conversations_updated_at
    BEFORE UPDATE ON public.conversations
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

CREATE OR REPLACE FUNCTION public.touch_conversation_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    UPDATE public.conversations
    SET updated_at = now()
    WHERE id = NEW.conversation_id
      AND user_id = NEW.user_id;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_chat_messages_touch_conversation ON public.chat_messages;
CREATE TRIGGER trg_chat_messages_touch_conversation
    AFTER INSERT ON public.chat_messages
    FOR EACH ROW
    EXECUTE FUNCTION public.touch_conversation_updated_at();

-- Automatically provision a profile row whenever a new Supabase Auth user signs up.
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    requested_username text;
BEGIN
    requested_username := nullif(trim(COALESCE(NEW.raw_user_meta_data ->> 'username', '')), '');

    IF requested_username IS NOT NULL AND char_length(requested_username) NOT BETWEEN 2 AND 50 THEN
        requested_username := NULL;
    END IF;

    BEGIN
        INSERT INTO public.profiles (id, username, email)
        VALUES (NEW.id, requested_username, COALESCE(NEW.email, ''))
        ON CONFLICT (id) DO UPDATE
            SET email = EXCLUDED.email,
                updated_at = now();
    EXCEPTION WHEN unique_violation THEN
        -- Retry without username if the requested username is already taken.
        INSERT INTO public.profiles (id, username, email)
        VALUES (NEW.id, NULL, COALESCE(NEW.email, ''))
        ON CONFLICT (id) DO UPDATE
            SET email = EXCLUDED.email,
                updated_at = now();
    END;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW
    EXECUTE FUNCTION public.handle_new_user();

-- -----------------------------------------------------------------------------
-- 4. Table privileges & Row Level Security (RLS)
-- -----------------------------------------------------------------------------

REVOKE ALL ON TABLE public.profiles FROM anon;
REVOKE ALL ON TABLE public.conversations FROM anon;
REVOKE ALL ON TABLE public.chat_messages FROM anon;
REVOKE ALL ON TABLE public.code_analysis FROM anon;
REVOKE ALL ON TABLE public.search_history FROM anon;

GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.profiles TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.conversations TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.chat_messages TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.code_analysis TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.search_history TO authenticated;

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.code_analysis ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.search_history ENABLE ROW LEVEL SECURITY;

-- profiles policies
DROP POLICY IF EXISTS profiles_select_own ON public.profiles;
CREATE POLICY profiles_select_own ON public.profiles
    FOR SELECT TO authenticated
    USING (id = (SELECT auth.uid()));

DROP POLICY IF EXISTS profiles_insert_own ON public.profiles;
CREATE POLICY profiles_insert_own ON public.profiles
    FOR INSERT TO authenticated
    WITH CHECK (id = (SELECT auth.uid()));

DROP POLICY IF EXISTS profiles_update_own ON public.profiles;
CREATE POLICY profiles_update_own ON public.profiles
    FOR UPDATE TO authenticated
    USING (id = (SELECT auth.uid()))
    WITH CHECK (id = (SELECT auth.uid()));

DROP POLICY IF EXISTS profiles_delete_own ON public.profiles;
CREATE POLICY profiles_delete_own ON public.profiles
    FOR DELETE TO authenticated
    USING (id = (SELECT auth.uid()));

-- conversations policies
DROP POLICY IF EXISTS conversations_select_own ON public.conversations;
CREATE POLICY conversations_select_own ON public.conversations
    FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS conversations_insert_own ON public.conversations;
CREATE POLICY conversations_insert_own ON public.conversations
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS conversations_update_own ON public.conversations;
CREATE POLICY conversations_update_own ON public.conversations
    FOR UPDATE TO authenticated
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS conversations_delete_own ON public.conversations;
CREATE POLICY conversations_delete_own ON public.conversations
    FOR DELETE TO authenticated
    USING (user_id = (SELECT auth.uid()));

-- chat_messages policies
DROP POLICY IF EXISTS chat_messages_select_own ON public.chat_messages;
CREATE POLICY chat_messages_select_own ON public.chat_messages
    FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS chat_messages_insert_own ON public.chat_messages;
CREATE POLICY chat_messages_insert_own ON public.chat_messages
    FOR INSERT TO authenticated
    WITH CHECK (
        user_id = (SELECT auth.uid())
        AND EXISTS (
            SELECT 1
            FROM public.conversations c
            WHERE c.id = conversation_id
              AND c.user_id = (SELECT auth.uid())
        )
    );

DROP POLICY IF EXISTS chat_messages_update_own ON public.chat_messages;
CREATE POLICY chat_messages_update_own ON public.chat_messages
    FOR UPDATE TO authenticated
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (
        user_id = (SELECT auth.uid())
        AND EXISTS (
            SELECT 1
            FROM public.conversations c
            WHERE c.id = conversation_id
              AND c.user_id = (SELECT auth.uid())
        )
    );

DROP POLICY IF EXISTS chat_messages_delete_own ON public.chat_messages;
CREATE POLICY chat_messages_delete_own ON public.chat_messages
    FOR DELETE TO authenticated
    USING (user_id = (SELECT auth.uid()));

-- code_analysis policies
DROP POLICY IF EXISTS code_analysis_select_own ON public.code_analysis;
CREATE POLICY code_analysis_select_own ON public.code_analysis
    FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS code_analysis_insert_own ON public.code_analysis;
CREATE POLICY code_analysis_insert_own ON public.code_analysis
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS code_analysis_update_own ON public.code_analysis;
CREATE POLICY code_analysis_update_own ON public.code_analysis
    FOR UPDATE TO authenticated
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS code_analysis_delete_own ON public.code_analysis;
CREATE POLICY code_analysis_delete_own ON public.code_analysis
    FOR DELETE TO authenticated
    USING (user_id = (SELECT auth.uid()));

-- search_history policies
DROP POLICY IF EXISTS search_history_select_own ON public.search_history;
CREATE POLICY search_history_select_own ON public.search_history
    FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS search_history_insert_own ON public.search_history;
CREATE POLICY search_history_insert_own ON public.search_history
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS search_history_update_own ON public.search_history;
CREATE POLICY search_history_update_own ON public.search_history
    FOR UPDATE TO authenticated
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS search_history_delete_own ON public.search_history;
CREATE POLICY search_history_delete_own ON public.search_history
    FOR DELETE TO authenticated
    USING (user_id = (SELECT auth.uid()));
