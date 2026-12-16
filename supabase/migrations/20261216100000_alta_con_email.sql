-- v35 · Alta con verificación por email
-- La cuenta se crea con /auth/v1/signup (Supabase envía el enlace de confirmación).
-- Nombre, teléfono y código de academia viajan en los metadatos del usuario; el perfil
-- se rellena al crearse el usuario y la solicitud a la academia la envía la app al entrar.

-- 1) El perfil guarda nombre, email y teléfono desde el alta
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into profiles(id, full_name, email, phone)
  values (new.id,
          nullif(new.raw_user_meta_data->>'full_name', ''),
          lower(new.email),
          nullif(regexp_replace(coalesce(new.raw_user_meta_data->>'phone', ''), '[^0-9+]', '', 'g'), ''))
  on conflict (id) do update
    set full_name = coalesce(profiles.full_name, excluded.full_name),
        email     = coalesce(profiles.email, excluded.email),
        phone     = coalesce(profiles.phone, excluded.phone);
  return new;
end $$;
revoke execute on function public.handle_new_user() from public, anon, authenticated;

-- 2) Comprobar el código de academia antes de crear la cuenta (sin sesión)
create or replace function public.academy_code_exists(p_code text)
returns boolean language sql security definer set search_path = public stable as $$
  select exists(select 1 from academies where upper(code) = upper(regexp_replace(coalesce(p_code, ''), '\s', '', 'g')));
$$;
revoke all on function public.academy_code_exists(text) from public;
grant execute on function public.academy_code_exists(text) to anon, authenticated;

-- 3) Se cierra el alta sin verificar email (v34): ya nadie puede crear cuentas confirmadas desde fuera
revoke execute on function public.signup_account(text, text, text, text, text) from public, anon, authenticated;
