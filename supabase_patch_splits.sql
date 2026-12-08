-- Patch "split bills": run in the Supabase SQL editor (safe to run again: it only adds what is missing). Until it is run, split bills stay on the device
-- (marked pending on the Sync Status page) and are sent at the first sync after the table exists.
create table if not exists bill_splits (
  id text primary key, user_id text not null references users(id),
  transaction_id text not null references transactions(id),
  person_name text not null, amount double precision not null,
  is_settled integer not null default 0, settled_at text,
  created_at text not null, updated_at text not null, is_deleted integer not null default 0);
create index if not exists ix_splits_tx on bill_splits(transaction_id);
alter table bill_splits enable row level security;
-- money paid back (part payments with date and note)
create table if not exists split_payments (
  id text primary key, user_id text not null references users(id),
  split_id text not null references bill_splits(id),
  amount double precision not null, paid_on text not null, note text,
  created_at text not null, updated_at text not null, is_deleted integer not null default 0);
create index if not exists ix_payments_split on split_payments(split_id);
alter table split_payments enable row level security;
