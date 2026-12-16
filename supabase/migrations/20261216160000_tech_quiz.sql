-- v45 · Banco de tests por técnica (5 preguntas, ~3 min). Lectura pública.
-- Contenido: supabase/tech_quiz_bank.json (119 técnicas, 595 preguntas), cargado con:
--   insert into tech_quiz(tech_id,lvl,name,questions) select x->>'tech_id',x->>'lvl',x->'name',x->'questions'
--   from jsonb_array_elements(<contenido del json>) x on conflict (tech_id) do update set ...
create table if not exists tech_quiz (
  tech_id    text primary key,
  lvl        text,
  name       jsonb not null,
  questions  jsonb not null,
  updated_at timestamptz not null default now()
);
alter table tech_quiz enable row level security;
create policy read_all on tech_quiz for select using (true);
grant select on tech_quiz to anon, authenticated;
