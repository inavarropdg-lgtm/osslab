-- v34: alta directa sin email de confirmación + teléfono para vincular alumnos con su academia.
-- El correo por defecto de Supabase redirige a localhost y solo llega a miembros del equipo,
-- así que las cuentas se crean ya confirmadas desde una función con permisos limitados.

alter table public.profiles add column if not exists phone text;
alter table public.join_requests add column if not exists phone text;

create or replace function public.signup_account(
  p_email text, p_password text, p_name text, p_phone text default null, p_code text default null)
returns uuid
language plpgsql security definer
set search_path = public, extensions
as $$
declare
  e  text := lower(trim(coalesce(p_email,'')));
  ph text := nullif(regexp_replace(coalesce(p_phone,''), '[^0-9+]', '', 'g'), '');
  c  text := upper(regexp_replace(coalesce(p_code,''), '\s', '', 'g'));
  u  uuid := gen_random_uuid();
begin
  if e !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then raise exception 'email_no_valido'; end if;
  if length(coalesce(p_password,'')) < 8 then raise exception 'contrasena_corta'; end if;
  if length(trim(coalesce(p_name,''))) < 2 then raise exception 'nombre_corto'; end if;
  if ph is not null and length(regexp_replace(ph,'\D','','g')) < 9 then raise exception 'telefono_no_valido'; end if;
  if c <> '' and not exists (select 1 from academies where upper(code) = c) then raise exception 'codigo_no_valido'; end if;
  if exists (select 1 from auth.users where lower(email) = e) then raise exception 'email_registrado'; end if;
  if (select count(*) from auth.users where created_at > now() - interval '10 minutes') >= 30 then
    raise exception 'demasiadas_altas';
  end if;

  insert into auth.users (instance_id, id, aud, role, email, encrypted_password, email_confirmed_at,
    raw_app_meta_data, raw_user_meta_data, created_at, updated_at,
    confirmation_token, recovery_token, email_change_token_new, email_change,
    email_change_token_current, phone_change, phone_change_token, reauthentication_token)
  values ('00000000-0000-0000-0000-000000000000', u, 'authenticated', 'authenticated', e,
    crypt(p_password, gen_salt('bf')), now(),
    '{"provider":"email","providers":["email"]}'::jsonb,
    jsonb_build_object('full_name', trim(p_name)), now(), now(),
    '', '', '', '', '', '', '', '');

  insert into auth.identities (provider_id, user_id, identity_data, provider, last_sign_in_at, created_at, updated_at)
  values (u::text, u, jsonb_build_object('sub', u::text, 'email', e, 'email_verified', true), 'email', now(), now(), now());

  insert into profiles (id, full_name) values (u, trim(p_name)) on conflict (id) do nothing;
  update profiles set full_name = trim(p_name), email = e, phone = ph where id = u;
  return u;
end $$;

revoke all on function public.signup_account(text,text,text,text,text) from public;
grant execute on function public.signup_account(text,text,text,text,text) to anon, authenticated;

-- El alumno puede guardar su teléfono
create or replace function public.set_my_phone(p_phone text)
returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'no_autenticado'; end if;
  update profiles set phone = nullif(regexp_replace(coalesce(p_phone,''), '[^0-9+]', '', 'g'), '') where id = auth.uid();
end $$;
revoke all on function public.set_my_phone(text) from public;
grant execute on function public.set_my_phone(text) to authenticated;

-- La solicitud lleva email y teléfono para que la academia la vincule con su ficha
create or replace function public.request_join(p_code text, p_name text, p_share boolean)
returns uuid language plpgsql security definer set search_path = public as $$
declare a uuid; r uuid; pr profiles%rowtype;
begin
  if auth.uid() is null then raise exception 'no_autenticado'; end if;
  select id into a from academies where upper(code) = upper(trim(p_code));
  if a is null then raise exception 'codigo_no_valido'; end if;
  select * into pr from profiles where id = auth.uid();
  select id into r from join_requests where academy_id = a and profile_id = auth.uid() and status = 'pendiente';
  if r is not null then
    update join_requests set display_name = p_name, share_progress = p_share, phone = pr.phone where id = r;
    return r;
  end if;
  insert into join_requests(academy_id, profile_id, code_used, display_name, email, phone, belt, stripes, share_progress)
  values (a, auth.uid(), upper(trim(p_code)), p_name, (select email from auth.users where id = auth.uid()), pr.phone,
          coalesce(pr.belt,'blanco'), coalesce(pr.stripes,0), p_share)
  returning id into r;
  insert into consents(user_id, kind, granted) values (auth.uid(),'attendance',true)
    on conflict (user_id, kind) do update set granted = true, granted_at = now();
  insert into consents(user_id, kind, granted) values (auth.uid(),'share_with_academy',p_share)
    on conflict (user_id, kind) do update set granted = excluded.granted, granted_at = now();
  return r;
end $$;
