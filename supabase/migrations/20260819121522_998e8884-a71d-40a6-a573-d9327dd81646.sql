
-- 1. Ensure has_role function is secure and doesn't cause recursion
CREATE OR REPLACE FUNCTION public.has_role(_user_id uuid, _role app_role)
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

-- 2. Audit Logs: Harden policies
DROP POLICY IF EXISTS "Anyone can insert logs" ON public.audit_logs;
DROP POLICY IF EXISTS "Admins can view all logs" ON public.audit_logs;

CREATE POLICY "Authenticated can insert logs"
  ON public.audit_logs
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = actor_id);

CREATE POLICY "Admins can view all logs"
  ON public.audit_logs
  FOR SELECT
  TO authenticated
  USING (public.has_role(auth.uid(), 'admin'));

-- 3. MLA Rollout: Apply proper admin restriction
DROP POLICY IF EXISTS "Viewers can read" ON public.mla_rollout;
DROP POLICY IF EXISTS "Admin full access on mla_rollout" ON public.mla_rollout;

CREATE POLICY "Admins can do everything on mla_rollout"
  ON public.mla_rollout
  FOR ALL
  TO authenticated
  USING (public.has_role(auth.uid(), 'admin'));

CREATE POLICY "Viewers can read mla_rollout"
  ON public.mla_rollout
  FOR SELECT
  TO authenticated
  USING (true);

-- 4. Harden other tables to use admin check for write operations
DROP POLICY IF EXISTS "Admins can do everything" ON public.songs;
CREATE POLICY "Admins can manage songs"
  ON public.songs
  FOR ALL
  TO authenticated
  USING (public.has_role(auth.uid(), 'admin'));

DROP POLICY IF EXISTS "Admins can do everything" ON public.videos;
CREATE POLICY "Admins can manage videos"
  ON public.videos
  FOR ALL
  TO authenticated
  USING (public.has_role(auth.uid(), 'admin'));

DROP POLICY IF EXISTS "Admins can do everything" ON public.shorts;
CREATE POLICY "Admins can manage shorts"
  ON public.shorts
  FOR ALL
  TO authenticated
  USING (public.has_role(auth.uid(), 'admin'));

DROP POLICY IF EXISTS "Admins can do everything" ON public.ig_posts;
CREATE POLICY "Admins can manage ig_posts"
  ON public.ig_posts
  FOR ALL
  TO authenticated
  USING (public.has_role(auth.uid(), 'admin'));
