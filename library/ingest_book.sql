-- Additive only. Run once in Supabase SQL editor. No existing table/policy is changed.
create table if not exists public.ingest_keys (id int primary key default 1, key_hash text not null);
alter table public.ingest_keys enable row level security;  -- no policies: nobody can read it via the API
create or replace function public.ingest_book(p_key text, p_row jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare h text; adm uuid := 'c781dc57-63c5-4e91-9eae-eec62ff3479e';
begin
  select key_hash into h from public.ingest_keys where id = 1;
  if h is null or encode(extensions.digest(p_key, 'sha256'), 'hex') <> h then raise exception 'denied'; end if;
  if (p_row->>'file_url') not like 'https://huggingface.co/datasets/husainilibrary/husaini-library-books/%' then raise exception 'bad url'; end if;
  insert into public.books (id,title,author,file_name,file_type,file_size,uploaded_by,uploader_id,downloads,cover_color,file_url,storage_path,category,description,upload_date)
  values (p_row->>'id', p_row->>'title', coalesce(p_row->>'author',''), p_row->>'file_name', 'application/pdf', (p_row->>'file_size')::bigint,
          'husaini_library', adm, 0, coalesce(p_row->>'cover_color','#4c8c6a'), p_row->>'file_url', p_row->>'storage_path',
          p_row->>'category', p_row->>'description', now())
  on conflict (id) do nothing;
end $$;
revoke all on function public.ingest_book(text, jsonb) from public;
grant execute on function public.ingest_book(text, jsonb) to anon;
