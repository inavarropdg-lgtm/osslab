-- Fase 2: lo que necesita la app (index.html) para cuentas y guardado en la nube.
-- La app guarda su perfil en profiles y todo su estado en app_state (copia completa, la última gana).
-- Las tablas detalladas (mat_logs, attendance...) se llenarán en la fase 3, con la academia.

-- Perfil tal como lo envía el formulario «Tus datos» de la app.
alter table profiles
  add column email       text,
  add column name        text,
  add column birth_year  smallint check (birth_year between 1930 and 2100),
  add column academy     text,                       -- texto libre «Tu academia»
  add column niggles     text[] not null default '{}'; -- molestias: dato de salud, solo lo ve el propio usuario
alter table profiles drop constraint if exists profiles_sex_check;
alter table profiles add constraint profiles_sex_check check (sex in ('m','f','x')); -- m hombre · f mujer · x no lo dice

-- Estado completo de la app del atleta (localStorage 'rendai-v17').
create table app_state (
  user_id     uuid primary key references profiles(id) on delete cascade,
  state       jsonb not null,
  updated_at  timestamptz not null default now()
);
alter table app_state enable row level security;
create policy own_rows on app_state for all using (user_id = auth.uid()) with check (user_id = auth.uid());

-- «Borrar mi cuenta» (botón de la app): borra el usuario y, en cascada, todos sus datos.
create or replace function delete_me() returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'no_autenticado'; end if;
  delete from auth.users where id = auth.uid();
end $$;
revoke execute on function delete_me() from public, anon;
grant execute on function delete_me() to authenticated;
