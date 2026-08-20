create table public.dns_alert_configs (
    id uuid primary key default gen_random_uuid(),
    domain text not null default 'totomimi.com',
    email_alerts_enabled boolean not null default false,
    email_recipients text[] default '{}',
    webhook_alerts_enabled boolean not null default false,
    webhook_urls text[] default '{}',
    alert_on_dns_change boolean not null default true,
    alert_on_ssl_failure boolean not null default true,
    last_known_ip text,
    last_known_ssl_valid boolean,
    created_at timestamp with time zone default now(),
    updated_at timestamp with time zone default now()
);

grant select, insert, update, delete on public.dns_alert_configs to authenticated;
grant all on public.dns_alert_configs to service_role;

alter table public.dns_alert_configs enable row level security;

create policy "Admins can manage dns alert configs"
on public.dns_alert_configs
for all
to authenticated
using (public.has_role(auth.uid(), 'admin'));

-- Insert default config
insert into public.dns_alert_configs (domain) values ('totomimi.com');