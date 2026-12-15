# Supabase de OSSLAB

- Proyecto: `osslab` · región Frankfurt (`eu-central-1`)
- URL: `https://deblsqgtvwpkrfigqpct.supabase.co`
- Clave pública (publishable): `sb_publishable_PRXFO_h8ZX-Ly13IWrwsiQ_OgP1U650`
  Es pública por diseño: la protección son las reglas RLS. **Nunca** subas aquí la clave `service_role` ni la contraseña de la base de datos.

## Migraciones aplicadas
1. `20261214000000_osslab_schema.sql` · esquema v2.2 (42 tablas, 3 vistas, RLS, perfil automático al registrarse, `create_academy`, `request_join`, `leave_academy`)
2. `20261214000100_revoke_definer_exec.sql` · cierra las funciones internas a la API pública
4. `20261215000000_academia_sync.sql` · academia sincronizada: `academy_state` (solo profesor), `academy_pub` (horario, para unirse por código), `member_pub` (asistencia confirmada de cada alumno, solo la ve él), `att_claims` (clases que envía el alumno), `feedback`, y bloqueo para que nadie se valide sus propias clases
3. `20261214000200_app_cuentas.sql` · campos del perfil que envía la app, tabla `app_state` (copia completa del estado) y `delete_me()` para «Borrar mi cuenta»

## Prueba de reglas
`tests/reglas_rls.sql` comprueba con un profesor y un alumno de prueba que:
el alumno no ve la academia antes de unirse, el profesor ve la solicitud, una clase sin validar no cuenta,
el alumno no puede validarse solo y, tras validar el profesor, la clase cuenta. No deja datos guardados.

## Estado
- **Fase 2 (hecha):** cuenta con email (código de 6 cifras o enlace), perfil en `profiles` y todo el estado del atleta en `app_state`. Sin cuenta, la app sigue funcionando solo en el móvil.
- **Fase 3 (hecha):** el profesor entra con su cuenta y abre su academia; los alumnos se unen con el código, el profesor acepta y confirma asistencias, y a cada alumno le llega lo suyo (la app comprueba cada 15 s). Problemas y mejoras: tabla `feedback`.
- **Cuentas de prueba:** se pueden crear con contraseña desde SQL (sin email). Las contraseñas nunca van en este repositorio.

## Pasos que hay que hacer a mano en el panel de Supabase
1. **Authentication → URL Configuration**: *Site URL* = la dirección donde esté publicada la app (p. ej. `https://inavarropdg-lgtm.github.io/osslab/`) y añadirla también en *Redirect URLs*. Sin esto, el enlace del email lleva a `localhost`.
2. **Authentication → Emails → Templates**: en «Magic Link» y en «Confirm signup» añadir el código, por ejemplo `<p>Tu código: <b>{{ .Token }}</b></p>`. Sin esto el email solo trae el enlace y el campo «Código» de la app no sirve.
3. **Authentication → Emails → SMTP Settings**: el email que trae Supabase de serie solo envía a los miembros de tu organización de Supabase y muy pocos por hora. Para alumnos reales hace falta un SMTP propio (Resend, Brevo…).
