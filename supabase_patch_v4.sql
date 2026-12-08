-- Patch v4: run ONCE in the Supabase SQL editor (savings goals).
create table if not exists savings_goals (
  id text primary key, user_id text not null references users(id), name text not null,
  target_amount double precision not null, saved_amount double precision not null default 0,
  target_date text not null, status text not null default 'active',
  created_at text not null, updated_at text not null, is_deleted integer not null default 0);
alter table savings_goals enable row level security;
