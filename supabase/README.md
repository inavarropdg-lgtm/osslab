# Supabase de OSSLAB

- Proyecto: `osslab` · región Frankfurt (`eu-central-1`)
- URL: `https://deblsqgtvwpkrfigqpct.supabase.co`
- Clave pública (publishable): `sb_publishable_PRXFO_h8ZX-Ly13IWrwsiQ_OgP1U650`
  Es pública por diseño: la protección son las reglas RLS. **Nunca** subas aquí la clave `service_role` ni la contraseña de la base de datos.

## Migraciones aplicadas
1. `20261214000000_osslab_schema.sql` · esquema v2.2 (42 tablas, 3 vistas, RLS, perfil automático al registrarse, `create_academy`, `request_join`, `leave_academy`)
2. `20261214000100_revoke_definer_exec.sql` · cierra las funciones internas a la API pública

## Prueba de reglas
`tests/reglas_rls.sql` comprueba con un profesor y un alumno de prueba que:
el alumno no ve la academia antes de unirse, el profesor ve la solicitud, una clase sin validar no cuenta,
el alumno no puede validarse solo y, tras validar el profesor, la clase cuenta. No deja datos guardados.

## Estado
La base de datos está lista, pero **la app todavía no la usa**: sigue guardando en el navegador. Eso es la fase 2.
