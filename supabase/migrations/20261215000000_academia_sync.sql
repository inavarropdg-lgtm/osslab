-- Fase 3: academia sincronizada entre el móvil del profesor y los de los alumnos.
-- El profesor guarda su academia completa en academy_state (solo staff).
-- Publica dos «vistas» que sí pueden leer otros:
--   academy_pub : nombre, ciudad, código y horario (cualquier usuario con cuenta, para unirse por código)
--   member_pub  : para cada alumno vinculado, solo SU asistencia confirmada (lo lee ese alumno)
-- Los alumnos envían sus clases a att_claims; solo el profesor decide si cuentan.

create table academy_state (
  academy_id  uuid primary key references academies(id) on delete cascade,
  state       jsonb not null,
  updated_at  timestamptz not null default now()
);
alter table academy_state enable row level security;
create policy staff_all on academy_state for all using (is_staff(academy_id)) with check (is_staff(academy_id));

create table academy_pub (
  academy_id  uuid primary key references academies(id) on delete cascade,
  code        text not null unique,
  name        text not null,
  city        text,
  classes     jsonb not null default '[]',
  updated_at  timestamptz not null default now()
);
alter table academy_pub enable row level security;
create policy read_auth on academy_pub for select to authenticated using (true);
create policy staff_write on academy_pub for insert with check (is_staff(academy_id));
create policy staff_update on academy_pub for update using (is_staff(academy_id)) with check (is_staff(academy_id));

create table member_pub (
  academy_id  uuid not null references academies(id) on delete cascade,
  profile_id  uuid not null references profiles(id) on delete cascade,
  data        jsonb not null,
  updated_at  timestamptz not null default now(),
  primary key (academy_id, profile_id)
);
alter table member_pub enable row level security;
create policy self_read on member_pub for select using (profile_id = auth.uid());
create policy staff_all on member_pub for all using (is_staff(academy_id)) with check (is_staff(academy_id));

create table att_claims (
  academy_id  uuid not null references academies(id) on delete cascade,
  profile_id  uuid not null references profiles(id) on delete cascade,
  key         text not null,                 -- 'AAAA-MM-DD|id_clase'
  minutes     smallint,
  rpe         smallint check (rpe between 1 and 10),
  at          timestamptz not null default now(),
  primary key (academy_id, profile_id, key)
);
alter table att_claims enable row level security;
create policy staff_read on att_claims for select using (is_staff(academy_id));
create policy self_read on att_claims for select using (profile_id = auth.uid());
-- Solo puede enviar clases quien ya está aceptado en la academia.
create policy self_claim on att_claims for insert with check (
  profile_id = auth.uid() and exists (select 1 from member_pub m where m.academy_id = att_claims.academy_id and m.profile_id = auth.uid()));
create policy self_update on att_claims for update using (profile_id = auth.uid()) with check (profile_id = auth.uid());
create policy self_delete on att_claims for delete using (profile_id = auth.uid());

-- Problemas y mejoras que envían los usuarios desde la app (se leen en el panel de Supabase).
create table feedback (
  id          bigserial primary key,
  user_id     uuid references profiles(id) on delete set null,
  email       text,
  role        text,                            -- 'alumno' | 'profesor'
  screen      text,
  text        text not null check (length(text) between 1 and 4000),
  ua          text,
  at          timestamptz not null default now()
);
alter table feedback enable row level security;
create policy send_own on feedback for insert to authenticated with check (user_id = auth.uid());

-- El profesor decide sobre las solicitudes (ya cubierto por staff_all) y el alumno no puede validarse.
-- Cierra el hueco de mat_logs: un usuario no puede marcar como validada o rechazada su propia clase.
create or replace function guard_mat_validation() returns trigger language plpgsql set search_path = public as $$
begin
  if new.user_id = auth.uid() and new.validation in ('validated','rejected')
     and (tg_op = 'INSERT' or old.validation is distinct from new.validation) then
    raise exception 'solo_el_profesor_valida';
  end if;
  return new;
end $$;
create trigger trg_guard_mat_validation before insert or update of validation on mat_logs
  for each row execute function guard_mat_validation();
revoke execute on function guard_mat_validation() from public, anon, authenticated;

-- Salir de la academia: además de lo anterior, borra su vista y sus clases enviadas y cancela la solicitud.
create or replace function leave_academy(p_academy uuid) returns void language plpgsql security definer set search_path = public as $$
declare m uuid;
begin
  if auth.uid() is null then raise exception 'no_autenticado'; end if;
  select id into m from memberships where academy_id = p_academy and profile_id = auth.uid();
  update mat_logs l set validation = 'rejected', validated_at = now()
  from class_sessions s
  where l.user_id = auth.uid() and l.validation = 'pending' and l.session_id = s.id and s.academy_id = p_academy;
  if m is not null then
    update attendance set status = 'rejected', updated_at = now() where membership_id = m and status = 'claimed';
    update memberships set profile_id = null, share_progress = false, linked_at = null where id = m;
  end if;
  delete from member_pub where academy_id = p_academy and profile_id = auth.uid();
  delete from att_claims where academy_id = p_academy and profile_id = auth.uid();
  update join_requests set status = 'cancelada'
  where academy_id = p_academy and profile_id = auth.uid() and status in ('pendiente','aceptada');
  insert into consents(user_id, kind, granted) values (auth.uid(),'share_with_academy',false)
    on conflict (user_id, kind) do update set granted = false, granted_at = now();
end $$;

-- Una solicitud pendiente por alumno y academia: si ya hay una, devuelve esa.
create or replace function request_join(p_code text, p_name text, p_share boolean)
returns uuid language plpgsql security definer set search_path = public as $$
declare a uuid; r uuid; pr profiles%rowtype;
begin
  if auth.uid() is null then raise exception 'no_autenticado'; end if;
  select id into a from academies where upper(code) = upper(trim(p_code));
  if a is null then raise exception 'codigo_no_valido'; end if;
  select id into r from join_requests where academy_id = a and profile_id = auth.uid() and status = 'pendiente';
  if r is not null then
    update join_requests set display_name = p_name, share_progress = p_share where id = r;
    return r;
  end if;
  select * into pr from profiles where id = auth.uid();
  insert into join_requests(academy_id, profile_id, code_used, display_name, email, belt, stripes, share_progress)
  values (a, auth.uid(), upper(trim(p_code)), p_name, (select email from auth.users where id = auth.uid()),
          coalesce(pr.belt,'blanco'), coalesce(pr.stripes,0), p_share)
  returning id into r;
  insert into consents(user_id, kind, granted) values (auth.uid(),'attendance',true)
    on conflict (user_id, kind) do update set granted = true, granted_at = now();
  insert into consents(user_id, kind, granted) values (auth.uid(),'share_with_academy',p_share)
    on conflict (user_id, kind) do update set granted = excluded.granted, granted_at = now();
  return r;
end $$;
-- Las solicitudes aceptadas o rechazadas pueden repetirse (la restricción única solo debe frenar pendientes duplicadas).
alter table join_requests drop constraint if exists join_requests_academy_id_profile_id_status_key;
create unique index join_requests_one_pending on join_requests(academy_id, profile_id) where status = 'pendiente';
