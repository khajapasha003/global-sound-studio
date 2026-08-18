-- 1. Create Songs Table
CREATE TABLE public.songs (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug        text NOT NULL UNIQUE,
    topic       text NOT NULL,
    title       text NOT NULL DEFAULT '',
    created_at  timestamptz NOT NULL DEFAULT now(),
    notes       text NOT NULL DEFAULT ''
);

-- 2. Create Videos Table
CREATE TABLE public.videos (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    song_id        uuid NOT NULL REFERENCES public.songs(id) ON DELETE CASCADE,
    lang           text NOT NULL,
    stage          text NOT NULL DEFAULT 'planned',
    title          text NOT NULL DEFAULT '',
    description    text NOT NULL DEFAULT '',
    tags           jsonb NOT NULL DEFAULT '[]'::jsonb,
    job_dir        text NOT NULL DEFAULT '',
    video_path     text NOT NULL DEFAULT '',
    thumb_path     text NOT NULL DEFAULT '',
    duration_sec   numeric NOT NULL DEFAULT 0,
    youtube_id     text,
    publish_at     timestamptz,
    published_at   timestamptz,
    error          text NOT NULL DEFAULT '',
    updated_at     timestamptz NOT NULL DEFAULT now(),
    UNIQUE (song_id, lang)
);

-- 3. Create Shorts Table
CREATE TABLE public.shorts (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id     uuid NOT NULL REFERENCES public.videos(id) ON DELETE CASCADE,
    idx          integer NOT NULL,
    path         text NOT NULL DEFAULT '',
    youtube_id   text,
    publish_at   timestamptz,
    UNIQUE (video_id, idx)
);

-- 4. Create IG Posts Table
CREATE TABLE public.ig_posts (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id     uuid NOT NULL REFERENCES public.videos(id) ON DELETE CASCADE,
    ig_media_id  text,
    permalink    text NOT NULL DEFAULT '',
    status       text NOT NULL DEFAULT 'pending',
    error        text NOT NULL DEFAULT '',
    posted_at    timestamptz
);

-- 5. Create Video Stats Table
CREATE TABLE public.video_stats (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id     uuid NOT NULL REFERENCES public.videos(id) ON DELETE CASCADE,
    day          date NOT NULL,
    views        integer NOT NULL DEFAULT 0,
    likes        integer NOT NULL DEFAULT 0,
    comments     integer NOT NULL DEFAULT 0,
    UNIQUE (video_id, day)
);

-- 6. Create Channel Stats Table
CREATE TABLE public.channel_stats (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    lang          text NOT NULL,
    day           date NOT NULL,
    subscribers   integer NOT NULL DEFAULT 0,
    total_views   integer NOT NULL DEFAULT 0,
    video_count   integer NOT NULL DEFAULT 0,
    UNIQUE (lang, day)
);

-- 7. Create Events Table
CREATE TABLE public.events (
    id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    ts        timestamptz NOT NULL DEFAULT now(),
    level     text NOT NULL DEFAULT 'info',
    stage     text NOT NULL DEFAULT '',
    lang      text NOT NULL DEFAULT '',
    song_id   uuid REFERENCES public.songs(id) ON DELETE SET NULL,
    message   text NOT NULL
);

-- 8. Create MLA Rollout Table
CREATE TABLE public.mla_rollout (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    stage          integer NOT NULL,
    label          text NOT NULL,
    gate_question  text NOT NULL,
    gate_metric    numeric,
    gate_passed    boolean DEFAULT false,
    notes          text,
    updated_at     timestamptz NOT NULL DEFAULT now()
);

-- 9. Grants
GRANT SELECT, INSERT, UPDATE, DELETE ON public.songs TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.videos TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.shorts TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.ig_posts TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.video_stats TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.channel_stats TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.events TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.mla_rollout TO authenticated;

GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;

-- 10. Enable RLS
ALTER TABLE public.songs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shorts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ig_posts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.video_stats ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.channel_stats ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mla_rollout ENABLE ROW LEVEL SECURITY;

-- 11. RLS Policies (Single Admin)
-- For simplicity, allow all authenticated users (there's only one admin planned)
CREATE POLICY "Admin full access" ON public.songs FOR ALL TO authenticated USING (true);
CREATE POLICY "Admin full access" ON public.videos FOR ALL TO authenticated USING (true);
CREATE POLICY "Admin full access" ON public.shorts FOR ALL TO authenticated USING (true);
CREATE POLICY "Admin full access" ON public.ig_posts FOR ALL TO authenticated USING (true);
CREATE POLICY "Admin full access" ON public.video_stats FOR ALL TO authenticated USING (true);
CREATE POLICY "Admin full access" ON public.channel_stats FOR ALL TO authenticated USING (true);
CREATE POLICY "Admin full access" ON public.events FOR ALL TO authenticated USING (true);
CREATE POLICY "Admin full access" ON public.mla_rollout FOR ALL TO authenticated USING (true);
