-- Patch "admin" (Dec 2026): run once in the Supabase SQL editor. Safe to run again (only adds what is missing).
-- 1. Reactivation requests: a deactivated user asks the administrator to reactivate the account (login page).
create table if not exists reactivation_requests (
  id text primary key,
  user_id text not null references users(id) on delete cascade,
  username text not null,
  message text,
  status text not null default 'pending',          -- pending / approved / rejected
  created_at text not null,
  handled_at text);
create index if not exists ix_reactivation_status on reactivation_requests(status);
alter table reactivation_requests enable row level security;

-- 2. Settings shared by every device (laptop and hosted version). Only the anomaly threshold for now.
create table if not exists app_settings (
  key text primary key,
  value text not null,
  updated_at text not null);
alter table app_settings enable row level security;
insert into app_settings (key, value, updated_at) values ('z_threshold', '2.0', to_char(now() at time zone 'utc', 'YYYY-MM-DD"T"HH24:MI:SS.MS"+00:00"'))
  on conflict (key) do nothing;
