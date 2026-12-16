-- v44 · El alumno marca como hechas las tareas que le manda su profe; el profe lo ve en su panel.
create table if not exists task_claims (
  academy_id uuid not null references academies(id) on delete cascade,
  profile_id uuid not null references profiles(id) on delete cascade,
  task_id    text not null,
  done_at    timestamptz not null default now(),
  primary key (academy_id, profile_id, task_id)
);
alter table task_claims enable row level security;
create policy staff_read on task_claims for select using (is_staff(academy_id));
create policy self_read on task_claims for select using (profile_id = auth.uid());
create policy self_claim on task_claims for insert with check (
  profile_id = auth.uid() and exists (select 1 from member_pub m where m.academy_id = task_claims.academy_id and m.profile_id = auth.uid()));
create policy self_update on task_claims for update using (profile_id = auth.uid()) with check (profile_id = auth.uid());
create policy self_delete on task_claims for delete using (profile_id = auth.uid());
grant select, insert, update, delete on task_claims to authenticated;
