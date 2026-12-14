# Registro de cambios

## v30 · 14 dic 2026 — Reglas de validación
- Al salir de la academia, las clases pendientes pasan a **No validada** y no cuentan nunca.
- Esquema SQL v2.1: función `leave_academy`.

## v29 · 14 dic 2026 — La clase solo cuenta si el profesor la valida
- Para alumnos vinculados, las clases registradas quedan **Pendiente de validar** y no suman racha, nivel, horas ni progreso hasta que el profesor las acepta.
- Estados en Hoy: Pendiente de validar · Validada · No validada.
- «Tu profe te validó en…»: si el profesor marca al alumno, la clase cuenta directamente.

## v28 · 14 dic 2026 — Ejercicios base
- Plan → **Ejercicios**: 8 patrones de fuerza funcional y específica de BJJ, versión fácil o base, vista en fichas o en tabla.
- Arreglo: la academia vinculada, los consentimientos y los focos de técnica se perdían al recargar.

## v27 · 14 dic 2026 — Registro entre alumno y academia
- **Unirse a una academia** con código o QR; solicitudes que la academia acepta o rechaza; QR imprimible en Ajustes.
- **Consentimiento**: qué ve la academia (asistencia obligatoria, progreso opcional, lesiones nunca); lesiones solo con permiso; Perfil → Privacidad con descarga de datos.
- **Asistencia**: la lista del profesor es la oficial; lo que marca el alumno llega como pendiente.
- Esquema SQL v2: `join_requests`, estados de asistencia y validación en `mat_logs`.

## v26 · 14 dic 2026 — Cajas metalizadas
- Cajas en gris plata con letras oscuras sobre fondo negro, en alumno y academia.

## v25 · 11 dic 2026 — Colores por sección en Escuelas

## v24 · 7 dic 2026 — Piloto Guardia Electi
- Paso 1 «Perfil luchador» con el horario real de Guardia Electi; demo de academia con sus 16 clases.

## v20–v23 · 6–7 dic 2026
- Portada viva, objetivos según el animal, 7 técnicas por animal, hasta 3 focos de técnica, paleta negro y azul metalizado, fotos por temática.
