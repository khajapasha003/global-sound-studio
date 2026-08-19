
-- Create audit_logs table
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id UUID REFERENCES auth.users(id),
    action TEXT NOT NULL,
    resource TEXT,
    payload JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Grant permissions
GRANT SELECT ON public.audit_logs TO authenticated;
GRANT INSERT ON public.audit_logs TO authenticated;
GRANT ALL ON public.audit_logs TO service_role;

-- Enable RLS
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- Policies
CREATE POLICY "Admins can view all logs" ON public.audit_logs 
    FOR SELECT TO authenticated 
    USING (public.has_role(auth.uid(), 'admin'));

CREATE POLICY "Anyone can insert logs" ON public.audit_logs 
    FOR INSERT TO authenticated 
    WITH CHECK (true);
