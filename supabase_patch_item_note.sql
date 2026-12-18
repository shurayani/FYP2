-- Patch: run ONCE in the Supabase SQL editor.
-- The user's own note on a receipt item (e.g. what a short or coded item name really is, or an item discount).
-- Until this is run, IPECS keeps notes on the device only and syncs the items without them.
alter table transaction_items add column if not exists note text;
