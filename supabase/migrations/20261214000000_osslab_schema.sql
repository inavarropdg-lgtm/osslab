-- =====================================================================
-- OSSLAB · Esquema Supabase propuesto (v2) · 14 diciembre 2026
-- v2.2: perfil automático al registrarse, create_academy, search_path y vistas con RLS.
-- v2.1: salir de la academia → pendientes = no validadas (leave_academy).
-- v2: solicitudes de unión, asistencia marcada por alumno / validada por profesor,
--     y validación de clases en mat_logs (solo cuentan las validadas).
-- Sacado del frontend actual (index.html v26): cada tabla indica de qué
-- estado local sale hoy (S.* = app atleta, d.* = app academia).
-- Ejecutar en orden. Revisa las políticas RLS antes de producción.
-- =====================================================================

create extension if not exists "pgcrypto";

-- ---------- Tipos ----------
create type user_role      as enum ('athlete','coach','owner','admin');
create type belt_t         as enum ('blanco','azul','morado','marron','negro','gris','amarillo','naranja','verde');
create type modality_t     as enum ('gi','nogi','both');
create type class_kind_t   as enum ('gi','nogi','fund','open','mma','kids');
create type member_status  as enum ('activo','pausa','baja');
create type pay_status     as enum ('pagado','pendiente','fallido');
create type task_type      as enum ('vtec','vurl','art','test');
create type task_target    as enum ('all','grp','member');
create type attend_status  as enum ('reserved','claimed','present','absent','rejected');
-- reserved: reserva · claimed: la marcó el alumno · present: lista del profesor
-- absent: ausente · rejected: el alumno la marcó y el profesor cerró la clase sin aceptarla
create type attend_source  as enum ('coach','student','checkin');
create type tech_status    as enum ('seen','practicing','mastered');
create type mat_type       as enum ('tecnica','suave','normal','duro');
create type medal_t        as enum ('oro','plata','bronce','none');
create type join_status    as enum ('pendiente','aceptada','rechazada','cancelada');
create type validation_t   as enum ('none','pending','validated','rejected');
-- none: no necesita validación (atleta independiente o día sin clase en su academia)

-- =====================================================================
-- 1. IDENTIDAD
-- =====================================================================
-- Sustituye a S.account / S.profile / S.a (perfil) y a la tabla actual "profiles".
create table profiles (
  id            uuid primary key references auth.users(id) on delete cascade,
  role          user_role   not null default 'athlete',
  full_name     text,
  birth_date    date,
  sex           text check (sex in ('h','m','x')),
  weight_kg     numeric(5,1),
  height_cm     smallint,
  city          text,
  lang          text not null default 'es',
  belt          belt_t not null default 'blanco',
  stripes       smallint not null default 0 check (stripes between 0 and 4),
  modality      modality_t,
  animal        text,                          -- piton, lobo, oso, arana, tiburon, mono, nose
  practicing_since date,                       -- S.a.since
  xp            integer not null default 0,    -- S.gXp
  level         smallint not null default 1,   -- S.gLvl
  tips_off      boolean not null default false,
  theme         text,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);

-- Consentimientos (datos de salud y compartir con la academia). Hoy NO existe en la app.
create table consents (
  user_id       uuid references profiles(id) on delete cascade,
  kind          text check (kind in ('health_data','share_with_academy','attendance','marketing','video_public')),
  granted       boolean not null,
  granted_at    timestamptz not null default now(),
  primary key (user_id, kind)
);

-- =====================================================================
-- 2. ACADEMIA (app Escuelas)
-- =====================================================================
-- d.school + d.cfg
create table academies (
  id            uuid primary key default gen_random_uuid(),
  name          text not null,
  city          text,
  code          text unique not null,           -- OSS-ELECTI
  web           text,
  tagline       text,
  hours         text,
  gym_info      text,
  types         text[] not null default '{bjj}',        -- bjj, nogi, mma, club…
  student_kinds text[] not null default '{hobby}',      -- hobby, comp, kids
  levels        belt_t[] not null default '{blanco,azul}',
  styles        text[] not null default '{tecnico}',
  grading_mode  text not null default 'cinturon',
  season_start  date not null,
  class_min     smallint not null default 60,
  comp_weeks    smallint not null default 8,
  class_days    smallint[] not null default '{0,2,4}',  -- 0 = lunes
  promo_stripe_classes smallint not null default 24,
  promo_kids_classes   smallint not null default 16,
  setup_done    boolean not null default false,
  created_at    timestamptz not null default now()
);

-- Profesores y dueños (hoy solo hay 1 usuario local por academia).
create table academy_staff (
  academy_id    uuid references academies(id) on delete cascade,
  user_id       uuid references profiles(id) on delete cascade,
  role          text not null check (role in ('owner','coach')),
  primary key (academy_id, user_id)
);

-- Suscripción de la academia a osslab (pantalla Ajustes y plan: Escuela / Multi-sede).
create table academy_subscriptions (
  academy_id    uuid primary key references academies(id) on delete cascade,
  tier          text not null check (tier in ('escuela','multisede')),
  billing       text not null check (billing in ('mensual','anual')),
  price_eur     numeric(8,2) not null,
  status        text not null default 'trial' check (status in ('trial','activa','impagada','cancelada')),
  trial_ends    date,
  updated_at    timestamptz not null default now()
);

-- d.members. profile_id es NULL si el alumno aún no usa la app.
create table memberships (
  id            uuid primary key default gen_random_uuid(),
  academy_id    uuid not null references academies(id) on delete cascade,
  profile_id    uuid references profiles(id) on delete set null,
  name          text not null,
  email         text,
  grp           text not null,                 -- blanco, azul, morado, kids, mix
  belt          belt_t not null,
  stripes       smallint not null default 0,
  last_promo    date,                          -- m.since
  classes_before smallint not null default 0,  -- m.prev
  fee_eur       numeric(8,2),
  billing_plan  text check (billing_plan in ('mensual','anual')),
  status        member_status not null default 'activo',
  joined        date not null default current_date,
  share_progress boolean not null default false, -- el alumno deja ver su progreso al profe
  linked_at     timestamptz,
  unique (academy_id, profile_id)
);

-- Unirse por código o QR (no existe aún en la app de alumno).
create table academy_invites (
  code          text primary key,
  academy_id    uuid not null references academies(id) on delete cascade,
  membership_id uuid references memberships(id) on delete cascade,  -- invitación personal opcional
  expires_at    timestamptz,
  used_by       uuid references profiles(id),
  used_at       timestamptz
);

-- Solicitudes para unirse (d.joinReq / S.link). El profesor acepta o rechaza.
create table join_requests (
  id            uuid primary key default gen_random_uuid(),
  academy_id    uuid not null references academies(id) on delete cascade,
  profile_id    uuid not null references profiles(id) on delete cascade,
  code_used     text not null,
  display_name  text not null,                 -- «Tu nombre en la academia»
  email         text,
  belt          belt_t not null,
  stripes       smallint not null default 0,
  share_progress boolean not null default false,
  status        join_status not null default 'pendiente',
  membership_id uuid references memberships(id) on delete set null, -- alumno existente o nuevo al aceptar
  decided_by    uuid references profiles(id),
  decided_at    timestamptz,
  created_at    timestamptz not null default now(),
  unique (academy_id, profile_id, status)
);

-- Historial de grados («Dar raya»). Hoy se sobrescribe el alumno sin historial.
create table promotions (
  id            uuid primary key default gen_random_uuid(),
  membership_id uuid not null references memberships(id) on delete cascade,
  date          date not null default current_date,
  from_belt     belt_t, from_stripes smallint,
  to_belt       belt_t not null, to_stripes smallint not null,
  by_user       uuid references profiles(id)
);

-- =====================================================================
-- 3. HORARIO, CLASES Y ASISTENCIA
-- =====================================================================
-- d.classes (y GE_CLS del piloto Guardia Electi)
create table classes (
  id            uuid primary key default gen_random_uuid(),
  academy_id    uuid not null references academies(id) on delete cascade,
  name          text not null,
  dow           smallint not null check (dow between 0 and 6),
  start_time    time not null,
  dur_min       smallint not null default 60,
  grp           text not null default 'mix',
  kind          class_kind_t not null default 'gi',
  capacity      smallint,
  active        boolean not null default true
);

-- d.log[key] + d.sess[key]: una fila por clase y día.
create table class_sessions (
  id            uuid primary key default gen_random_uuid(),
  academy_id    uuid not null references academies(id) on delete cascade,
  class_id      uuid references classes(id) on delete set null,
  date          date not null,
  done          boolean not null default false,
  cancelled     boolean not null default false,
  planned_techs text[] not null default '{}',  -- calculado por el plan
  override_techs text[],                       -- d.sess (el profe cambia las técnicas)
  taught_techs  text[] not null default '{}',  -- d.log.taught
  blocks_min    jsonb,                         -- {fis,tec,esp,spar} minutos
  note          text,
  unique (class_id, date)
);

-- d.log.att (lista del profesor) + d.log.self (marcada por el alumno) + S.checkins (reserva).
-- La lista del profesor es la oficial: al cerrar la clase (class_sessions.done = true),
-- las filas 'claimed' que no pasaron a 'present' quedan en 'rejected'.
create table attendance (
  session_id    uuid references class_sessions(id) on delete cascade,
  membership_id uuid references memberships(id) on delete cascade,
  status        attend_status not null default 'present',
  source        attend_source not null default 'coach',
  claimed_at    timestamptz,                   -- cuándo la marcó el alumno
  claim_min     smallint,
  claim_rpe     smallint,
  validated_by  uuid references profiles(id),
  validated_at  timestamptz,
  updated_at    timestamptz not null default now(),
  primary key (session_id, membership_id)
);

-- Al cerrar una clase, lo marcado por alumnos y no aceptado pasa a 'rejected'.
create or replace function close_session() returns trigger language plpgsql set search_path = public as $$
begin
  if new.done and not old.done then
    update attendance set status = 'rejected', updated_at = now()
    where session_id = new.id and status = 'claimed';
  end if;
  return new;
end $$;
create trigger trg_close_session after update of done on class_sessions
  for each row execute function close_session();

-- =====================================================================
-- 4. PLANIFICACIÓN DE LA ACADEMIA
-- =====================================================================
-- d.edits: Plan anual (tema y técnicas por mes y grupo).
create table curriculum_months (
  academy_id    uuid references academies(id) on delete cascade,
  season_start  date not null,
  month_idx     smallint not null check (month_idx between 0 and 11),
  grp           text not null,
  theme         text,
  techs         text[] not null default '{}',
  primary key (academy_id, season_start, month_idx, grp)
);

-- d.wts: reparto base de cada clase (Estructura semanal).
create table week_structure (
  academy_id    uuid references academies(id) on delete cascade,
  grp           text not null,
  week_in_block smallint not null check (week_in_block between 1 and 4),
  fis_pct       smallint not null, tec_pct smallint not null,
  esp_pct       smallint not null, spar_pct smallint not null,
  primary key (academy_id, grp, week_in_block)
);

-- d.adj: ajustes de reparto por mes (sugerencias de notas de voz).
create table month_adjustments (
  academy_id    uuid references academies(id) on delete cascade,
  month         date not null,                 -- primer día del mes
  d_fis smallint not null default 0, d_tec smallint not null default 0,
  d_esp smallint not null default 0, d_spar smallint not null default 0,
  primary key (academy_id, month)
);

-- d.extra: técnicas para repasar el mes siguiente · d.cons: técnicas consolidadas.
create table month_extra_techs (
  academy_id    uuid references academies(id) on delete cascade,
  month         date not null,
  tech_id       text not null,
  grp           text,
  primary key (academy_id, month, tech_id)
);
create table consolidated_techs (
  academy_id    uuid references academies(id) on delete cascade,
  tech_id       text not null,
  date          date not null default current_date,
  primary key (academy_id, tech_id)
);

-- Técnica de la semana que ve el alumno (hoy sale del plan de ejemplo).
create table weekly_focus (
  academy_id    uuid references academies(id) on delete cascade,
  week_start    date not null,
  grp           text not null default 'mix',
  tech_id       text not null,
  set_by        uuid references profiles(id),
  primary key (academy_id, week_start, grp)
);

-- =====================================================================
-- 5. EVALUACIONES, TAREAS, NOTAS DE VOZ, COBROS
-- =====================================================================
-- d.evals[YYYY-MM][memberId] = {dis,tec,res,act,fis,con,mej,note}
create table evaluations (
  membership_id uuid references memberships(id) on delete cascade,
  month         date not null,
  academy_id    uuid not null references academies(id) on delete cascade,
  dis smallint check (dis between 1 and 5), tec smallint check (tec between 1 and 5),
  res smallint check (res between 1 and 5), act smallint check (act between 1 and 5),
  fis smallint check (fis between 1 and 5), con smallint check (con between 1 and 5),
  mej smallint check (mej between 1 and 5),
  note          text,
  coach_id      uuid references profiles(id),
  visible_to_student boolean not null default true,
  updated_at    timestamptz not null default now(),
  primary key (membership_id, month)
);

-- d.tasks
create table tasks (
  id            uuid primary key default gen_random_uuid(),
  academy_id    uuid not null references academies(id) on delete cascade,
  type          task_type not null,
  tech_id       text,                          -- vtec
  quiz_id       text,                          -- test (Tatami IQ)
  url           text,                          -- vurl / art
  title         text,
  target        task_target not null default 'all',
  target_grp    text,
  target_members uuid[],                       -- memberships.id
  due           date not null,
  created_by    uuid references profiles(id),
  created_at    timestamptz not null default now()
);
-- t.done[memberId] = fecha
create table task_completions (
  task_id       uuid references tasks(id) on delete cascade,
  membership_id uuid references memberships(id) on delete cascade,
  done_at       timestamptz not null default now(),
  primary key (task_id, membership_id)
);

-- d.voice (dictado + análisis por reglas)
create table voice_notes (
  id            uuid primary key default gen_random_uuid(),
  academy_id    uuid not null references academies(id) on delete cascade,
  coach_id      uuid references profiles(id),
  date          date not null default current_date,
  session_id    uuid references class_sessions(id) on delete set null,
  transcript    text not null,
  analysis      jsonb,                         -- sugerencias detectadas
  applied       jsonb,                         -- cuáles se aplicaron
  created_at    timestamptz not null default now()
);

-- d.pay
create table payments (
  id            uuid primary key default gen_random_uuid(),
  academy_id    uuid not null references academies(id) on delete cascade,
  membership_id uuid not null references memberships(id) on delete cascade,
  period        date not null,                 -- primer día del mes
  date          date,
  amount_eur    numeric(8,2) not null,
  status        pay_status not null default 'pendiente',
  concept       text,
  unique (membership_id, period)
);

-- =====================================================================
-- 6. ATLETA: PLAN, REGISTRO Y PROGRESO
-- =====================================================================
-- S.a + S.ob.d + S.focus/S.goals + S.start
create table athlete_plans (
  user_id       uuid primary key references profiles(id) on delete cascade,
  start_date    date not null,
  start_week    smallint not null default 1,
  focus         text,                          -- clave interna del plan
  goals         text[] not null default '{}',
  bjj_days      smallint[] not null default '{}',
  class_ids     uuid[] not null default '{}',  -- clases elegidas de su academia (GE_CLS)
  phys_days     smallint[] not null default '{}',
  phys_min      smallint,                      -- 15/30/…
  phys_place    text,                          -- gimnasio, casa, ambas
  weak_position text,                          -- dónde te cuesta
  weak_reason   text,
  injuries      text[] not null default '{}',  -- dato de salud: requiere consents
  week_overrides jsonb,                        -- S.wkOv (Editar semana)
  updated_at    timestamptz not null default now()
);

-- S.log.mat (matAll): clases y rolls registrados por el alumno.
-- Alumno vinculado + día con clase en su academia → validation = 'pending' hasta que el profesor la valida.
create table mat_logs (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references profiles(id) on delete cascade,
  date          date not null,
  type          mat_type not null,
  minutes       smallint,
  rpe           smallint check (rpe between 1 and 10),
  session_id    uuid references class_sessions(id) on delete set null, -- enlaza con la clase de la academia
  validation    validation_t not null default 'none', -- solo cuentan 'none' y 'validated'
  validated_at  timestamptz,
  from_coach    boolean not null default false,  -- creada desde «Tu profe te validó en…»
  worked_techs  text[] not null default '{}',
  note          text,                          -- S.notes del día
  created_at    timestamptz not null default now()
);

-- S.log.ses: sesiones de físico (con series).
create table phys_sessions (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references profiles(id) on delete cascade,
  date          date not null,
  session_key   text not null,                 -- A, B, recuperación…
  week          smallint,
  minutes       smallint,
  srpe          smallint,
  sets          jsonb not null default '{}'    -- {ejercicio:[{kg,reps,rpe}]}
);

-- S.mastered + S.tprac + S.seen + S.skq (cuestionario técnico)
create table technique_progress (
  user_id       uuid references profiles(id) on delete cascade,
  tech_id       text not null,
  status        tech_status not null,
  self_rating   smallint,
  first_seen    date,
  last_seen     date,
  validated_by  uuid references profiles(id),  -- validación del profesor (no existe aún)
  updated_at    timestamptz not null default now(),
  primary key (user_id, tech_id)
);

-- Áreas de foco (S.thFoci, máx. 3)
create table focus_areas (
  user_id       uuid references profiles(id) on delete cascade,
  theme_key     text not null,                 -- ret, ras, pas, sub, esc, def, der, ctl, drill
  position      smallint not null,
  primary key (user_id, theme_key)
);

-- S.tests: tests físicos semanas 0, 6 y 12
create table physical_tests (
  user_id       uuid references profiles(id) on delete cascade,
  test_id       text not null,
  slot          smallint not null check (slot in (0,6,12)),
  value         numeric(8,2) not null,
  measured_at   date not null default current_date,
  primary key (user_id, test_id, slot)
);

-- S.qz: Tatami IQ
create table quiz_attempts (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references profiles(id) on delete cascade,
  quiz_id       text not null,
  score         smallint not null,
  total         smallint not null,
  answers       jsonb,
  task_id       uuid references tasks(id) on delete set null,
  at            timestamptz not null default now()
);

-- S.comps
create table competitions (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references profiles(id) on delete cascade,
  name          text not null,
  date          date not null,
  category      text,
  result        medal_t not null default 'none'
);

-- S.ms: hitos y logros
create table milestones (
  user_id       uuid references profiles(id) on delete cascade,
  key           text not null,
  done_at       timestamptz not null default now(),
  primary key (user_id, key)
);

-- S.painLog (dato de salud)
create table pain_logs (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references profiles(id) on delete cascade,
  date          date not null,
  zone          text not null,
  level         smallint check (level between 0 and 10)
);

-- XP (S.gXp): libro de movimientos para no perder trazabilidad
create table xp_ledger (
  id            bigserial primary key,
  user_id       uuid not null references profiles(id) on delete cascade,
  amount        integer not null,
  reason        text not null,
  at            timestamptz not null default now()
);

-- S.fb / S.remind / S.notifAsked: avisos (push web)
create table notification_settings (
  user_id       uuid primary key references profiles(id) on delete cascade,
  post_class_feedback boolean not null default true,
  class_end_time time,
  push_subscription jsonb,                     -- Web Push (endpoint + claves)
  updated_at    timestamptz not null default now()
);

-- S.trial / S.intent (beta)
create table plan_intents (
  user_id       uuid primary key references profiles(id) on delete cascade,
  plan          text not null,                 -- advance, pro
  trial_start   date,
  at            timestamptz not null default now()
);

-- =====================================================================
-- 7. COMUNIDAD (hoy todo es contenido de ejemplo)
-- =====================================================================
create table challenges (
  id            text primary key,              -- 'ch-2026-12-14'
  week_start    date not null,
  tech_id       text not null,
  academy_id    uuid references academies(id)  -- null = global
);

create table clips (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references profiles(id) on delete cascade,
  academy_id    uuid references academies(id),
  tech_id       text,
  challenge_id  text references challenges(id),
  storage_path  text not null,                 -- bucket 'clips'
  caption       text,
  visibility    text not null default 'academy' check (visibility in ('private','academy','public')),
  created_at    timestamptz not null default now()
);

create table clip_ratings (
  clip_id       uuid references clips(id) on delete cascade,
  rater_id      uuid references profiles(id) on delete cascade,
  is_coach      boolean not null default false,
  score         numeric(2,1) check (score between 1 and 5),
  comment       text,
  at            timestamptz not null default now(),
  primary key (clip_id, rater_id)
);

-- S.threads: comentarios por clip
create table clip_comments (
  id            uuid primary key default gen_random_uuid(),
  clip_id       uuid not null references clips(id) on delete cascade,
  user_id       uuid not null references profiles(id) on delete cascade,
  text          text not null,
  at            timestamptz not null default now()
);

-- S.social.reviews: pedir revisión a un profe
create table review_requests (
  clip_id       uuid references clips(id) on delete cascade,
  coach_id      uuid references profiles(id),
  status        text not null default 'pending' check (status in ('pending','done','declined')),
  at            timestamptz not null default now(),
  primary key (clip_id, coach_id)
);

-- Karma (ranking semanal por academia)
create table karma_ledger (
  id            bigserial primary key,
  user_id       uuid not null references profiles(id) on delete cascade,
  academy_id    uuid references academies(id),
  amount        integer not null,
  reason        text not null,
  at            timestamptz not null default now()
);

-- =====================================================================
-- 8. VISTAS (rankings y percentiles que hoy son datos de ejemplo)
-- =====================================================================
create view academy_attendance_rank with (security_invoker = true) as
  select m.academy_id, m.id as membership_id, m.name, m.grp,
         count(a.*) filter (where a.status = 'present' and s.date >= current_date - 28) as classes_4w
  from memberships m
  left join attendance a on a.membership_id = m.id
  left join class_sessions s on s.id = a.session_id
  where m.status = 'activo'
  group by m.academy_id, m.id, m.name, m.grp;

-- Clases que cuentan para el alumno (racha, nivel, horas, progreso).
create view counted_mat_logs with (security_invoker = true) as
  select * from mat_logs where validation in ('none','validated');

create view athlete_constancy with (security_invoker = true) as
  select p.id as user_id, p.belt, p.city,
         count(l.*) filter (where l.date >= current_date - 28) as mat_4w
  from profiles p left join mat_logs l on l.user_id = p.id
       and l.validation in ('none','validated')     -- las pendientes y rechazadas no cuentan
  group by p.id, p.belt, p.city;

-- Cuando el profesor valida o rechaza, se actualiza el registro del alumno.
create or replace function sync_mat_validation() returns trigger language plpgsql security definer set search_path = public as $$
begin
  update mat_logs l set
    validation = case when new.status = 'present' then 'validated'::validation_t
                      when new.status = 'rejected' then 'rejected'::validation_t
                      else l.validation end,
    validated_at = case when new.status in ('present','rejected') then now() else l.validated_at end
  from memberships m
  where m.id = new.membership_id and l.user_id = m.profile_id and l.session_id = new.session_id;
  return new;
end $$;
create trigger trg_sync_mat_validation after insert or update of status on attendance
  for each row execute function sync_mat_validation();

-- Canje de código: crea la solicitud (el alumno no puede leer academies sin ser miembro).
create or replace function request_join(p_code text, p_name text, p_share boolean)
returns uuid language plpgsql security definer set search_path = public as $$
declare a uuid; r uuid; pr profiles%rowtype;
begin
  select id into a from academies where upper(code) = upper(trim(p_code));
  if a is null then raise exception 'codigo_no_valido'; end if;
  select * into pr from profiles where id = auth.uid();
  insert into join_requests(academy_id, profile_id, code_used, display_name, email, belt, stripes, share_progress)
  values (a, auth.uid(), upper(trim(p_code)), p_name, (select email from auth.users where id = auth.uid()), pr.belt, pr.stripes, p_share)
  returning id into r;
  insert into consents(user_id, kind, granted) values (auth.uid(),'attendance',true)
    on conflict (user_id, kind) do update set granted = true, granted_at = now();
  insert into consents(user_id, kind, granted) values (auth.uid(),'share_with_academy',p_share)
    on conflict (user_id, kind) do update set granted = excluded.granted, granted_at = now();
  return r;
end $$;

-- Salir de la academia: las clases pendientes pasan a 'rejected' (no cuentan nunca).
-- Solo siguen contando las ya validadas y las que registre desde ese momento como independiente.
create or replace function leave_academy(p_academy uuid) returns void language plpgsql security definer set search_path = public as $$
declare m uuid;
begin
  select id into m from memberships where academy_id = p_academy and profile_id = auth.uid();
  if m is null then return; end if;
  update mat_logs l set validation = 'rejected', validated_at = now()
  from class_sessions s
  where l.user_id = auth.uid() and l.validation = 'pending'
    and l.session_id = s.id and s.academy_id = p_academy;
  update attendance set status = 'rejected', updated_at = now()
  where membership_id = m and status = 'claimed';
  update memberships set profile_id = null, share_progress = false, linked_at = null where id = m;
  update join_requests set status = 'cancelada'
  where academy_id = p_academy and profile_id = auth.uid() and status = 'pendiente';
  insert into consents(user_id, kind, granted) values (auth.uid(),'share_with_academy',false)
    on conflict (user_id, kind) do update set granted = false, granted_at = now();
end $$;

-- =====================================================================
-- 9. TIEMPO REAL
-- =====================================================================
alter publication supabase_realtime add table
  join_requests, attendance, class_sessions, tasks, task_completions, evaluations,
  weekly_focus, memberships, payments, clips, clip_ratings, clip_comments,
  review_requests, technique_progress, mat_logs;

-- =====================================================================
-- 10. SEGURIDAD (RLS) · mínimo imprescindible
-- =====================================================================
create or replace function is_staff(a uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from academy_staff where academy_id = a and user_id = auth.uid())
$$;
create or replace function my_membership(a uuid) returns uuid language sql stable security definer set search_path = public as $$
  select id from memberships where academy_id = a and profile_id = auth.uid() limit 1
$$;

alter table profiles enable row level security;
create policy own_profile on profiles for all using (id = auth.uid()) with check (id = auth.uid());

-- Tablas del atleta: solo el dueño; el profe lee si el alumno comparte progreso.
do $$ declare t text; begin
  foreach t in array array['athlete_plans','mat_logs','phys_sessions','technique_progress','focus_areas',
    'physical_tests','quiz_attempts','competitions','milestones','pain_logs','xp_ledger',
    'notification_settings','plan_intents','consents'] loop
    execute format('alter table %I enable row level security', t);
    execute format('create policy own_rows on %I for all using (user_id = auth.uid()) with check (user_id = auth.uid())', t);
  end loop;
end $$;
create policy coach_reads_shared on technique_progress for select using (
  exists (select 1 from memberships m where m.profile_id = technique_progress.user_id
          and m.share_progress and is_staff(m.academy_id)));
create policy coach_reads_shared on mat_logs for select using (
  exists (select 1 from memberships m where m.profile_id = mat_logs.user_id
          and m.share_progress and is_staff(m.academy_id)));
-- pain_logs NO se comparte con la academia.

-- Tablas de academia: el staff lo gestiona todo; el alumno vinculado lee lo suyo.
do $$ declare t text; begin
  foreach t in array array['classes','class_sessions','curriculum_months','week_structure','month_adjustments',
    'month_extra_techs','consolidated_techs','weekly_focus','tasks','voice_notes','payments','evaluations',
    'memberships','promotions','academy_subscriptions'] loop
    execute format('alter table %I enable row level security', t);
  end loop;
end $$;
alter table academies enable row level security;
create policy staff_all on academies for all using (is_staff(id));
create policy member_read on academies for select using (my_membership(id) is not null);
create policy staff_all on classes for all using (is_staff(academy_id));
create policy member_read on classes for select using (my_membership(academy_id) is not null);
create policy staff_all on class_sessions for all using (is_staff(academy_id));
create policy member_read on class_sessions for select using (my_membership(academy_id) is not null);
create policy staff_all on weekly_focus for all using (is_staff(academy_id));
create policy member_read on weekly_focus for select using (my_membership(academy_id) is not null);
create policy staff_all on tasks for all using (is_staff(academy_id));
create policy member_read on tasks for select using (my_membership(academy_id) is not null);
create policy staff_all on memberships for all using (is_staff(academy_id));
create policy self_read on memberships for select using (profile_id = auth.uid());
create policy self_share on memberships for update using (profile_id = auth.uid()) with check (profile_id = auth.uid());
create policy staff_all on evaluations for all using (is_staff(academy_id));
create policy self_read on evaluations for select using (
  visible_to_student and membership_id = my_membership(academy_id));
create policy staff_all on payments for all using (is_staff(academy_id));
create policy self_read on payments for select using (membership_id = my_membership(academy_id));
create policy staff_all on voice_notes for all using (is_staff(academy_id));
create policy staff_all on curriculum_months for all using (is_staff(academy_id));
create policy staff_all on week_structure for all using (is_staff(academy_id));
create policy staff_all on month_adjustments for all using (is_staff(academy_id));
create policy staff_all on month_extra_techs for all using (is_staff(academy_id));
create policy staff_all on consolidated_techs for all using (is_staff(academy_id));
create policy staff_all on promotions for all using (exists (select 1 from memberships m where m.id = membership_id and is_staff(m.academy_id)));
create policy self_read on promotions for select using (exists (select 1 from memberships m where m.id = membership_id and m.profile_id = auth.uid()));
create policy staff_all on academy_subscriptions for all using (is_staff(academy_id));

alter table attendance enable row level security;
create policy staff_all on attendance for all using (
  exists (select 1 from class_sessions s where s.id = session_id and is_staff(s.academy_id)));
-- El alumno solo puede reservar o marcar ('claimed'); validar es cosa del profesor.
create policy self_read on attendance for select using (
  exists (select 1 from memberships m where m.id = membership_id and m.profile_id = auth.uid()));
create policy self_claim on attendance for insert with check (
  exists (select 1 from memberships m where m.id = membership_id and m.profile_id = auth.uid())
  and status in ('reserved','claimed') and source in ('student','checkin'));

alter table join_requests enable row level security;
create policy staff_all on join_requests for all using (is_staff(academy_id));
create policy self_read on join_requests for select using (profile_id = auth.uid());
create policy self_cancel on join_requests for update using (profile_id = auth.uid())
  with check (status = 'cancelada');

alter table task_completions enable row level security;
create policy staff_read on task_completions for select using (
  exists (select 1 from tasks t where t.id = task_id and is_staff(t.academy_id)));
create policy self_rw on task_completions for all using (
  exists (select 1 from memberships m where m.id = membership_id and m.profile_id = auth.uid()));

-- Comunidad: lectura según visibilidad; escritura del propio usuario.
alter table clips enable row level security;
create policy own on clips for all using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy read_public on clips for select using (
  visibility = 'public' or (visibility = 'academy' and my_membership(academy_id) is not null) or is_staff(academy_id));
alter table clip_ratings enable row level security;
create policy rate on clip_ratings for all using (rater_id = auth.uid()) with check (rater_id = auth.uid());
create policy read on clip_ratings for select using (true);
alter table clip_comments enable row level security;
create policy write_own on clip_comments for all using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy read on clip_comments for select using (true);
alter table review_requests enable row level security;
create policy rw on review_requests for all using (
  coach_id = auth.uid() or exists (select 1 from clips c where c.id = clip_id and c.user_id = auth.uid()));
alter table karma_ledger enable row level security;
create policy read on karma_ledger for select using (true);
alter table challenges enable row level security;
create policy read on challenges for select using (true);
alter table academy_invites enable row level security;
create policy staff_all on academy_invites for all using (is_staff(academy_id));
-- El canje del código se hace con una función RPC (join_academy(code)) con security definer.


-- =====================================================================
-- 11. ALTA DE USUARIOS Y DE ACADEMIAS (v2.2)
-- =====================================================================
-- Crea el perfil automáticamente al registrarse.
create or replace function handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into profiles(id, full_name) values (new.id, coalesce(new.raw_user_meta_data->>'full_name', null))
  on conflict (id) do nothing;
  return new;
end $$;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function handle_new_user();

-- Crear una academia: quien la crea queda como dueño (sin esto nadie podría insertarla por RLS).
create or replace function create_academy(p_name text, p_city text, p_code text, p_season_start date default current_date)
returns uuid language plpgsql security definer set search_path = public as $$
declare a uuid;
begin
  if auth.uid() is null then raise exception 'no_autenticado'; end if;
  insert into academies(name, city, code, season_start) values (p_name, p_city, upper(trim(p_code)), p_season_start)
  returning id into a;
  insert into academy_staff(academy_id, user_id, role) values (a, auth.uid(), 'owner');
  update profiles set role = 'owner' where id = auth.uid() and role = 'athlete';
  return a;
end $$;

alter table academy_staff enable row level security;
create policy self_read on academy_staff for select using (user_id = auth.uid() or is_staff(academy_id));

-- Las funciones solo las pueden llamar usuarios con sesión iniciada.
revoke execute on function request_join(text, text, boolean) from public, anon;
revoke execute on function leave_academy(uuid) from public, anon;
revoke execute on function create_academy(text, text, text, date) from public, anon;
grant execute on function request_join(text, text, boolean) to authenticated;
grant execute on function leave_academy(uuid) to authenticated;
grant execute on function create_academy(text, text, text, date) to authenticated;

-- Storage: buckets 'clips' (vídeo), 'photos' (fotos de perfil y de técnica), 'avatars'.
