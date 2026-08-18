ALTER TABLE public.videos ADD COLUMN IF NOT EXISTS ig_status TEXT NOT NULL DEFAULT 'pending';
GRANT SELECT, INSERT, UPDATE, DELETE ON public.videos TO authenticated;
GRANT ALL ON public.videos TO service_role;