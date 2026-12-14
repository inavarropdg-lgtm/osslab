# osslab

App de entrenamiento de BJJ en dos partes:

- **App de alumno**: plan de 12 semanas (técnica y físico) según su animal, técnicas por temáticas con hasta 3 focos, registro de clases, tests físicos, Tatami IQ y ficha de atleta.
- **App de academia (Escuelas)**: horario y pase de lista, plan anual, estructura semanal, tareas, evaluación mensual, notas de voz, alumnos y grados, cobros.

Piloto: **Guardia Electi Jiu-Jitsu**, en El Campello. Código de academia: `OSS-ELECTI`.

## Estado (14 de diciembre de 2026)

- Todo funciona en el navegador y guarda los datos en el propio dispositivo (`localStorage`).
- Alumno y academia **solo se comunican si están en el mismo navegador**. Para la beta real hay que conectar Supabase (ver `supabase/`).
- El esquema de base de datos está escrito (`supabase/migrations/`), pero **no se ha ejecutado todavía contra un proyecto real**.

## Estructura

```
index.html                  App lista para publicar (un solo archivo, imágenes incluidas)
privacy.html                Política de privacidad (borrador, pendiente de revisión legal)
source/index.src.html       Código fuente de la app
source/img/                 Imágenes originales
build/build.py              Genera index.html desde source/ (tema negro + azul metalizado)
build/build_base.py         Tema base y procesado de imágenes (lo usa build.py)
build/metal_tex.b64         Textura metálica de las cajas
supabase/migrations/        Esquema SQL de Supabase (v2.1)
docs/                       Reglas de producto y registro de cambios
```

## Publicar con GitHub Pages

1. Sube el contenido de esta carpeta a la raíz del repositorio.
2. En GitHub: **Settings → Pages → Source: Deploy from a branch → `main` / `(root)`**.
3. La app quedará en `https://TU-USUARIO.github.io/NOMBRE-REPO/`.

Publicarla con HTTPS hace que funcionen tres cosas que en local no van: instalar la app en el móvil, los avisos y el QR de la academia (que abre `…/?join=OSS-ELECTI`).

## Regenerar `index.html`

Requiere Python 3.10+:

```bash
pip install -r build/requirements.txt
cd build
python3 build.py        # escribe ../index.html
```

Edita siempre `source/index.src.html` y vuelve a generar; no edites `index.html` a mano.

## Conectar Supabase

1. Crea un proyecto en Supabase (región UE).
2. **Primero en un proyecto de pruebas**: SQL Editor → pega `supabase/migrations/20261214000000_osslab_schema.sql` → Run.
3. Revisa las políticas de seguridad (RLS) y las funciones `request_join`, `leave_academy`, `close_session` y `sync_mat_validation`.
4. Crea los buckets de Storage: `clips`, `photos`, `avatars`.

Orden recomendado para conectar la app: identidad → academia y clases → asistencia → resto.

## Licencias de terceros

Ver `docs/THIRD_PARTY.md`.

## Archivos antiguos (v17) en la raíz
Los archivos sueltos de la v17 (`data.js`, `engine.js`, `plan.js`, `render*.js`, `tech*.js`, `events.js`, `t9.js`–`t16.js`, `base.css`, `theme.css`, `light.css`, `build.py`, `package.json` y las `.jpg` de la raíz) ya no se usan: la app actual es `index.html` (v30), compilada desde `source/` con `build/build.py`. Se dejan de momento; se pueden borrar en un commit aparte.
