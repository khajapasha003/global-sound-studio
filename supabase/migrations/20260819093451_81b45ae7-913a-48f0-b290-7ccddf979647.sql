-- 1. Create app_role enum
DO $$ BEGIN
    CREATE TYPE public.app_role AS ENUM ('admin', 'viewer');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- 2. Create user_roles table
CREATE TABLE IF NOT EXISTS public.user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE NOT NULL,
    role public.app_role NOT NULL DEFAULT 'viewer',
    UNIQUE (user_id, role)
);

-- 3. Grants
GRANT SELECT ON public.user_roles TO authenticated;
GRANT ALL ON public.user_roles TO service_role;

-- 4. Enable RLS
ALTER TABLE public.user_roles ENABLE ROW LEVEL SECURITY;

-- 5. Security Definer Function for has_role
CREATE OR REPLACE FUNCTION public.has_role(_user_id uuid, _role public.app_role)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.user_roles
    WHERE user_id = _user_id
      AND role = _role
  )
$$;

-- 6. Update existing RLS policies to use RBAC
-- We drop existing "Admin full access" policies and replace them with has_role('admin') checks

DO $$
DECLARE
    pol RECORD;
BEGIN
    FOR pol IN 
        SELECT policyname, tablename 
        FROM pg_policies 
        WHERE schemaname = 'public' AND policyname = 'Admin full access'
    LOOP
        EXECUTE format('DROP POLICY %I ON public.%I', pol.policyname, pol.tablename);
        EXECUTE format('CREATE POLICY "Admins can do everything" ON public.%I FOR ALL TO authenticated USING (public.has_role(auth.uid(), ''admin''))', pol.tablename);
    END LOOP;
END $$;

-- Also add a viewer policy for reads
DO $$
DECLARE
    tab RECORD;
BEGIN
    FOR tab IN 
        SELECT tablename 
        FROM pg_tables 
        WHERE schemaname = 'public' 
        AND tablename IN ('songs', 'videos', 'shorts', 'ig_posts', 'video_stats', 'channel_stats', 'events', 'mla_rollout')
    LOOP
        EXECUTE format('CREATE POLICY "Viewers can read" ON public.%I FOR SELECT TO authenticated USING (true)', tab.tablename);
    END LOOP;
END $$;
