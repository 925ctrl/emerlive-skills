---
title: "edicion-skill: primeros pasos"
description: "Cómo usar las 4 skills que convierten tus grabaciones en proyectos de CapCut: qué hace cada una, qué archivos preparar y ejemplos paso a paso."
guide_version: 1.0.0
updated: 2026-11-29
language: es
# Cada sección de nivel 2 (##) es una página del futuro sitio web. El slug sale de esta lista.
pages:
  - { slug: introduccion, title: "Introducción" }
  - { slug: instalacion, title: "Instalación" }
  - { slug: carpetas, title: "Organiza tus carpetas" }
  - { slug: brand-kit, title: "/brand-kit" }
  - { slug: video-director, title: "video-director" }
  - { slug: implement-plan-editor, title: "/implement-plan-editor" }
  - { slug: sync-edition, title: "/sync-edition" }
  - { slug: ejemplos, title: "Ejemplos completos" }
  - { slug: glosario, title: "Glosario" }
  - { slug: problemas, title: "Problemas comunes" }
  - { slug: cambios, title: "Historial de cambios" }
---

# edicion-skill: primeros pasos

> Guía corta para aprender a usar las skills. Para la instalación detallada en Mac o Windows, mira [README.md](README.md).

## Introducción

Cuatro skills que trabajan como un equipo de edición. Tú grabas y Claude te entrega un proyecto de CapCut que puedes abrir y retocar.

| Skill | Rol | Cuándo se usa | Cómo se activa |
| --- | --- | --- | --- |
| `brand-kit` | El diseñador | **Una vez**, antes de tu primer vídeo que no sea de un juego | Escribe `/brand-kit` |
| `video-director` | El director | En cada vídeo: entrevista, estudia y escribe el plan | Pídelo con tus palabras: "edita mi vídeo" |
| `implement-plan-editor` | El montador | Cuando apruebas el plan | Escribe `/implement-plan-editor` |
| `sync-edition` | El memorioso | Después de retocar a mano en CapCut | Escribe `/sync-edition` |

**El flujo en 4 pasos:**

```
1. /brand-kit (una vez)  →  2. "edita mi vídeo"  →  3. /implement-plan-editor  →  4. retocas en CapCut → /sync-edition
```

Qué tipos de vídeo admite: gameplay, explicativos, documentales, cabeza parlante, podcast, vlog y tutoriales. Formatos: 9:16, 16:9, 4:5 y 1:1.

## Instalación

Una sola vez por ordenador:

```bash
# Las 4 skills de edición
npx skills add https://github.com/925ctrl/emerlive-skills/tree/main/packages/edicion-skill -g

# Efectos animados y medios (HyperFrames + media-use)
npx skills add heygen-com/hyperframes -g

# Paquetes de Python
pip install faster-whisper pycapcut pillow requests
```

También necesitas FFmpeg, Python 3.9+, Node.js 22+, Google Chrome y CapCut Desktop. El paso a paso para Mac y Windows está en [README.md](README.md#0-primeros-pasos-qué-instalar).

Para actualizar: `npx skills update -g`.

## Organiza tus carpetas

**Regla de oro: un vídeo = una carpeta.** El kit de marca va en la carpeta que reúne todos tus vídeos.

```
Videos/                          ← carpeta común
├── brand_kit.json               ← tu identidad (lo crea /brand-kit)
├── brand/
│   ├── logo.png                 ← logo con fondo transparente
│   ├── logo-blanco.png          ← variante para fondos oscuros (opcional)
│   └── fuentes/                 ← fuentes propias (opcional)
├── tutoriales/
│   └── como-usar-notion/        ← un vídeo
│       ├── grabacion.mp4
│       ├── broll/               ← tus clips e imágenes de apoyo (opcional)
│       └── assets/
│           ├── music/           ← tu música (opcional)
│           └── sfx/             ← tus sonidos (opcional)
└── zelda/
    └── capitulo-1/
        └── grabacion.mkv
```

> ⚠️ La skill busca `brand_kit.json` en la carpeta del vídeo y **hasta dos carpetas más arriba**. En el ejemplo, `tutoriales/como-usar-notion/` → `tutoriales/` → `Videos/` ✅. Si guardas vídeos más hondo, di la ruta al pedir la edición: *"usa mi kit en ~/Videos/brand_kit.json"*.

## /brand-kit

### Qué hace
Crea tu identidad visual una vez: logo, colores, fuentes y estilo de subtítulos. Desde entonces, todos tus vídeos sin estilo propio (cámara, vlog, podcast, tutorial) salen con tu marca.

### Cuándo usarla
- Antes de tu primer vídeo que no sea de un juego.
- Cuando cambias de logo, colores o fuentes: vuelve a ejecutarla y actualiza el kit, sin crear otro.

### Qué necesitas

| Archivo | Lo mejor | También sirve |
| --- | --- | --- |
| Logo | PNG con fondo transparente, 1000 px de ancho o más | SVG, JPG o WebP |
| Variante del logo | Versión blanca o de un color, para fondos oscuros | Nada: el logo se pone sobre un recuadro |
| Fuentes | Nombres de Google Fonts ("Space Grotesk") | Tus archivos `.woff2` (mejor), `.ttf` u `.otf` |
| Colores | Nada: los saca de tu logo | 2-3 códigos hex o nombres ("azul eléctrico") |
| Punto de partida | El `EDIT_STYLE.md` de un vídeo que ya editaste | Un estilo predefinido |

### Cómo se usa
1. Abre Claude Code en tu carpeta común (`Videos/`).
2. Escribe `/brand-kit`, o `/brand-kit ~/Videos` para indicar la carpeta.
3. Responde una ronda de preguntas: tu logo, tus fuentes, un estilo base y tus subtítulos.
4. Revisa los colores que sacó de tu logo y corrige los que no te convenzan.

### Ejemplo
```
Tú:     /brand-kit
Claude: ¿Dónde está tu logo? · ¿Fuentes? · ¿Estilo base? · ¿Subtítulos?
Tú:     brand/logo.png · elígelas tú · creator_bold · pop blanco con mi color
Claude: Kit creado en Videos/brand_kit.json
        Colores: principal #2F6BFF · acento #FFC83D · fondo #111318
        Fuentes: Anton / Montserrat · Base: creator_bold
```

### Qué obtienes
- `brand_kit.json`
- La carpeta `brand/` con tu logo y tus fuentes, descargadas para que los efectos se generen sin conexión.

### Estilos base disponibles
`finance_clean` (finanzas, negocios) · `tech_product` (software, IA) · `science_edu` (ciencia, historia) · `editorial_minimal` (ensayos, opinión) · `creator_bold` (YouTube, retos) · `collage_zine` (cultura, música) · `cinematic_doc` (documental, viajes) · `lifestyle_warm` (vlog, comida, fitness) · `podcast_studio` (podcast, entrevistas).

## video-director

### Qué hace
Te entrevista, estudia tu vídeo y escribe un plan de producción numerado. Cuando lo apruebas, el plan se convierte en un proyecto de CapCut con:
- cortes y silencios quitados
- un inicio que engancha
- subtítulos animados
- zooms
- gráficos animados
- composiciones (pantalla dividida, tú en una esquina, título detrás de ti)
- memes de personajes
- música y efectos de sonido

### Cuándo usarla
En cada vídeo nuevo. También para versiones distintas del mismo vídeo, por ejemplo YouTube y TikTok.

### Qué necesitas

| Archivo | Lo mejor | También sirve |
| --- | --- | --- |
| Vídeo en bruto | Grabación de OBS en `.mkv` con micrófono y juego en pistas separadas, 1080p o más | `.mp4` o `.mov` con una sola pista de audio |
| Voz | Micrófono cerca, sin música de fondo | Una voz con música o ruido de fondo se puede usar, pero detecta peor los silencios |
| Imágenes de apoyo | Una carpeta `broll/` con tus clips y fotos | Nada: las busca o genera con `media-use` |
| Música | Tu pista en `assets/music/` | Ninguna: la añades tú en TikTok o Instagram |
| Estilo | `brand_kit.json` (vídeos sin juego) o el `EDIT_STYLE.md` de un capítulo anterior (series) | Nada: mide el estilo del juego o usa un estilo predefinido |

### Cómo se usa
1. Abre Claude Code **en la carpeta del vídeo**.
2. Escribe algo natural: *"Edita mi vídeo para YouTube"*, *"Hazme un short con lo mejor"*.
3. Responde la entrevista. Si no quieres pensar, di *"decide tú"*.
4. Lee `production_plan.md`: los cortes son C1, C2…, los efectos E1…, los layouts L1…, los memes M1… y el audio A1….
5. Aprueba (paso siguiente) o pide cambios citando los números: *"quita C4 y que E2 sea más corto"*.

### Ejemplo
```
Tú:     Edita mi vídeo para Reels, quiero que se vean los datos
Claude: (entrevista: formato, duración, subtítulos, efectos…)
        Plan listo: production_plan.md
        E3 (0:12) contador $100.000 → $245.000 (+145%) en pantalla dividida (L1)
        E5 (0:31) título "3 RAZONES" detrás de ti (L2)
Tú:     /implement-plan-editor
```

### Qué obtienes
- `production_plan.md`: el plan, en tu idioma.
- `edit_plan.json`: el plan en formato técnico.
- `<nombre>_beats.md`: las cifras, comparaciones, listas y nombres que detectó en lo que dices.
- La carpeta `fx/` con los efectos animados.
- El proyecto de CapCut `<Nombre>_v1`.
- `EDIT_STYLE.md`, la ficha de estilo para los próximos vídeos.

## /implement-plan-editor

### Qué hace
Convierte el plan aprobado en el proyecto de CapCut sin inventar nada nuevo. Usa un modelo más económico en un contexto limpio, así que **gasta menos tokens** que si el director lo hiciera todo.

### Cuándo usarla
Justo después de revisar el plan. Escribir el comando **ya cuenta como aprobarlo**.

### Qué necesitas
Un `production_plan.md` en la carpeta del vídeo.

### Cómo se usa
```
/implement-plan-editor
/implement-plan-editor production_plan_tiktok.md   ← si hay varios planes
```

### Qué obtienes
- El proyecto de CapCut, con su duración y cuántos cortes, efectos y subtítulos tiene.
- La lista de lo que no se pudo hacer.

> ⚠️ Cierra CapCut **del todo** y vuelve a abrirlo para ver el proyecto nuevo.

## /sync-edition

### Qué hace
Lee los retoques que hiciste a mano en CapCut y los guarda en el plan, así la siguiente versión los conserva. También actualiza `EDIT_STYLE.md` para que los próximos vídeos aprendan de tus cambios. Nunca modifica CapCut.

### Cuándo usarla
Después de retocar un proyecto en CapCut y guardarlo.

### Qué necesitas
- La carpeta del vídeo, con su `edit_plan.json`.
- El proyecto guardado en CapCut.

### Cómo se usa
```
/sync-edition
/sync-edition Tutorial_Notion_v2   ← para un proyecto concreto
```

### Qué obtienes
- La lista de cambios que leyó.
- El plan actualizado (con copia de seguridad).
- `EDIT_STYLE.md` al día.
- Avisos de lo que no puede llevar al plan: filtros de CapCut, pistas creadas a mano y retoques en los layouts.

## Ejemplos completos

### A. Tutorial con tu marca (la primera vez)
1. En `Videos/`: `/brand-kit` → das tu logo → kit creado.
2. En `Videos/tutoriales/como-usar-notion/`: *"Edita este tutorial para YouTube, que se vean los pasos"*.
3. La skill usa tu kit sin preguntar por el estilo, detecta "paso 1, paso 2…" y propone títulos por paso y zooms a la interfaz.
4. `/implement-plan-editor` → abres `Tutorial_Notion_v1` en CapCut.

### B. Serie de gameplay
1. Capítulo 1: *"Edita mi partida para YouTube"*. Los efectos copian el estilo del juego y se crea `EDIT_STYLE.md`.
2. Retocas en CapCut → `/sync-edition`.
3. Capítulo 2: *"Edita este capítulo con el estilo del capítulo 1"*. La entrevista se reduce a la duración y los momentos clave.

### C. Clip de podcast con datos
1. *"Saca 3 clips verticales de este podcast"*.
2. La skill encuentra las ideas que se entienden solas y pone las cifras en pantalla (por ejemplo "de 2M a 5M, +150%"). Cuando el gráfico necesita espacio, usa pantalla dividida.
3. Un plan por clip → `/implement-plan-editor` en cada uno.

## Glosario

| Término | Qué es |
| --- | --- |
| **Plan de producción** | `production_plan.md`: todo lo que se va a hacer, numerado. Nada se edita sin aprobarlo |
| **Look** | El estilo visual de los efectos: colores, fuentes, formas y movimiento |
| **Brand kit** | Tu identidad (`brand_kit.json`). Es la misma en todos tus vídeos |
| **EDIT_STYLE.md** | La ficha de cómo quedó un vídeo. Sirve para que el siguiente de la serie salga igual |
| **Estilo predefinido** | Uno de los 9 estilos de catálogo, para vídeos sin marca ni estilo propio |
| **Layout** | Composición que cambia el encuadre: pantalla dividida, tú en una esquina, título detrás de ti |
| **Beats** | Momentos que piden un gráfico: cifras, cambios, comparaciones, listas, fechas, nombres |
| **B-roll** | Imágenes o clips de apoyo que se ven mientras sigues hablando |

## Problemas comunes

| Problema | Solución |
| --- | --- |
| No aparece el proyecto en CapCut | Cierra CapCut del todo y ábrelo de nuevo |
| CapCut rechaza el proyecto | Crea un proyecto vacío en CapCut y pide reconstruirlo con esa plantilla (`--template`) |
| No usa mi marca | El kit está a más de dos carpetas de distancia: di la ruta. En gameplay, pide expresamente tu marca |
| Los colores del kit no me gustan | `/brand-kit` otra vez y di qué color cambiar |
| Mis retoques se pierden en la v2 | Ejecuta `/sync-edition` antes de pedir la siguiente versión |
| Una cifra salió mal en un gráfico | Corrígela en el plan (E<n>) antes de aprobar: viene de la transcripción |

## Historial de cambios

> Esta sección se actualiza en cada cambio de las skills del paquete (regla en [AGENTS.md](../../AGENTS.md)).

### 1.0.0 · 2026-11-29
- Nueva skill `/brand-kit`: kit de marca con colores sacados del logo y fuentes propias.
- `video-director`:
  - estilos para vídeos sin estilo propio (kit de marca o 9 estilos predefinidos);
  - `media-use` para buscar o generar imágenes de apoyo, iconos, logos, música y sonidos;
  - layouts: pantalla dividida, tú en una esquina, título detrás de ti;
  - detector de cifras y datos (`beats.py`);
  - regla para no repetir el mismo tipo de efecto.
