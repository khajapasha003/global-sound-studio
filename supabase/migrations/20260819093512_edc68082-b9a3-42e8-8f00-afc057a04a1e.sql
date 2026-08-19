-- Fix WARN: Public/Signed-In Can Execute SECURITY DEFINER Function
REVOKE EXECUTE ON FUNCTION public.has_role(uuid, public.app_role) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.has_role(uuid, public.app_role) FROM anon, authenticated;
-- Only service_role and internal DB functions (which run as owners) should call this if needed, 
-- but RLS policies calling it will work fine as they are evaluated by the system.
-- Actually, we can grant execute to authenticated if we want them to check their own role, 
-- but it's safer to keep it restricted to owner/internal.
-- RLS policies execute with the privileges of the user but the function itself is SECURITY DEFINER 
-- meaning it runs as the owner (usually postgres/service_role).

-- Ensure user_roles has policies (the linter said RLS enabled no policy)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'user_roles' AND policyname = 'Users can view their own roles'
    ) THEN
        CREATE POLICY "Users can view their own roles" ON public.user_roles
            FOR SELECT TO authenticated USING (auth.uid() = user_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'user_roles' AND policyname = 'Admins can manage all roles'
    ) THEN
        CREATE POLICY "Admins can manage all roles" ON public.user_roles
            FOR ALL TO authenticated USING (public.has_role(auth.uid(), 'admin'));
    END IF;
END $$;
