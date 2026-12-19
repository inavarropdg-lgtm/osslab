-- Una misma cuenta puede crear varias escuelas, pero no dos con el mismo nombre.
create or replace function public.create_academy(p_name text, p_city text, p_code text, p_season_start date default current_date)
returns uuid language plpgsql security definer set search_path to 'public' as $function$
declare a uuid;
begin
  if auth.uid() is null then raise exception 'no_autenticado'; end if;
  if coalesce(length(trim(p_name)),0) < 3 then raise exception 'nombre_corto'; end if;
  if exists (select 1 from academies x join academy_staff s on s.academy_id = x.id
             where s.user_id = auth.uid() and lower(trim(x.name)) = lower(trim(p_name))) then
    raise exception 'nombre_repetido';
  end if;
  insert into academies(name, city, code, season_start) values (trim(p_name), p_city, upper(trim(p_code)), p_season_start)
  returning id into a;
  insert into academy_staff(academy_id, user_id, role) values (a, auth.uid(), 'owner');
  update profiles set role = 'owner' where id = auth.uid() and role = 'athlete';
  return a;
end $function$;
