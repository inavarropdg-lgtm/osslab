-- Las funciones internas no se pueden llamar desde la API pública.
revoke execute on function handle_new_user() from public, anon, authenticated;
revoke execute on function sync_mat_validation() from public, anon, authenticated;
revoke execute on function is_staff(uuid) from public, anon;
revoke execute on function my_membership(uuid) from public, anon;
grant execute on function is_staff(uuid) to authenticated;
grant execute on function my_membership(uuid) to authenticated;
