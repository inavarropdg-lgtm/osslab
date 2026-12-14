-- Prueba de reglas de acceso (RLS). Se ejecuta dentro de una transacción y no deja nada guardado.
-- Resultado esperado:
--   alumno_ve_academias_antes = 0, profe_ve_solicitudes = 1, alumno_ve_academias_despues = 1,
--   cuenta_antes_validar = 0, autovalidacion = bloqueada, cuenta_tras_validar = 1
begin;
insert into auth.users(id,email,raw_user_meta_data) values
 ('00000000-0000-0000-0000-0000000000c1','profe@test.local','{"full_name":"Profe"}'),
 ('00000000-0000-0000-0000-0000000000a1','alumno@test.local','{"full_name":"Alumno"}');
create temp table r(k text, v text) on commit drop; grant all on r to authenticated;
set local role authenticated;
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-0000000000c1","role":"authenticated"}',true);
insert into r select 'academia', create_academy('Guardia Electi','El Campello','OSS-TEST')::text;
insert into classes(academy_id,name,dow,start_time) select v::uuid,'Gi',0,'19:00' from r where k='academia';
insert into class_sessions(academy_id,class_id,date) select c.academy_id,c.id,current_date from classes c;
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-0000000000a1","role":"authenticated"}',true);
insert into r select 'alumno_ve_academias_antes', count(*)::text from academies;
insert into r select 'solicitud', request_join('oss-test','Ignacio',true)::text;
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-0000000000c1","role":"authenticated"}',true);
insert into r select 'profe_ve_solicitudes', count(*)::text from join_requests;
insert into memberships(academy_id,profile_id,name,grp,belt,linked_at) select academy_id,profile_id,display_name,'mix',belt,now() from join_requests;
update join_requests set status='aceptada';
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-0000000000a1","role":"authenticated"}',true);
insert into r select 'alumno_ve_academias_despues', count(*)::text from academies;
insert into attendance(session_id,membership_id,status,source) select s.id,m.id,'claimed','student' from class_sessions s, memberships m;
insert into mat_logs(user_id,date,type,session_id,validation) select auth.uid(),current_date,'normal',id,'pending' from class_sessions;
insert into r select 'cuenta_antes_validar', count(*)::text from counted_mat_logs;
do $$ begin
  begin insert into attendance(session_id,membership_id,status,source) select s.id,m.id,'present','coach' from class_sessions s, memberships m on conflict (session_id,membership_id) do update set status='present';
    insert into r values ('autovalidacion','PERMITIDA (mal)');
  exception when others then insert into r values ('autovalidacion','bloqueada'); end;
end $$;
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-0000000000c1","role":"authenticated"}',true);
update attendance set status='present', validated_at=now();
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-0000000000a1","role":"authenticated"}',true);
insert into r select 'cuenta_tras_validar', count(*)::text from counted_mat_logs;
reset role;
select * from r;
rollback;
