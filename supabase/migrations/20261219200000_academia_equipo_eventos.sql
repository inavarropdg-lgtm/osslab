-- Equipo técnico, próximos eventos y datos de la escuela visibles para los alumnos (lectura pública de academy_pub ya existente).
alter table public.academy_pub add column if not exists team jsonb not null default '[]'::jsonb;
alter table public.academy_pub add column if not exists events jsonb not null default '[]'::jsonb;
alter table public.academy_pub add column if not exists info jsonb not null default '{}'::jsonb;
