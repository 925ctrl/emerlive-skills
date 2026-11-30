# edicion-skill: guía de uso

> ¿Primera vez? Empieza por [GETTINGSTARTED.md](GETTINGSTARTED.md): la guía corta con ejemplos.

Esta guía explica, paso a paso y sin tecnicismos, cómo usar las cuatro herramientas (skills) que convierten tus grabaciones en proyectos de CapCut listos para retocar y publicar.

| Herramienta | Para qué sirve | Cómo se activa |
| --- | --- | --- |
| **/brand-kit** | El "diseñador": crea una vez tu kit de marca (logo, colores, fuentes) para todos tus videos. | Escribiendo el comando `/brand-kit` |
| **video-director** | El "director": te entrevista, estudia tu video y escribe un plan de edición. | Pidiéndolo con tus palabras: "edita mi video" |
| **/implement-plan-editor** | El "montador": toma el plan aprobado y arma el proyecto en CapCut. | Escribiendo el comando `/implement-plan-editor` |
| **/sync-edition** | El "memorioso": anota cómo quedó el video después de tus retoques en CapCut, para que los siguientes sigan el mismo estilo. | Escribiendo el comando `/sync-edition` |

Piénsalo como un equipo de edición: el director decide, el montador ejecuta y el memorioso aprende de ti para la próxima vez.

---

## 0. Primeros pasos: qué instalar

Esto se hace **una sola vez** por computadora. Son unos 15-20 minutos.

### Qué necesitas y para qué

| Programa | Para qué lo usan las skills | ¿Obligatorio? |
| --- | --- | --- |
| **Claude Code** | Es donde hablas con Claude y donde viven las skills. | Sí |
| **CapCut Desktop** | Donde abres y retocas el video editado. | Sí |
| **FFmpeg** | Corta, mide y convierte video y audio. | Sí |
| **Python 3.9 o más nuevo** | Ejecuta los programas que analizan el video y arman el proyecto. | Sí |
| **Node.js 22 o más nuevo** | Crea los efectos animados (HyperFrames) y recorta personas del video. | Sí, si quieres efectos o memes |
| **Google Chrome** | HyperFrames lo usa por dentro para dibujar los efectos. | Sí, si quieres efectos |
| **Paquetes de Python** (lista abajo) | Transcribir tu voz, escribir el proyecto de CapCut, trabajar imágenes. | Sí |
| **rembg** (paquete de Python) | Recortar criaturas, objetos y personajes de anime o 2D. | Opcional |

Además necesitas las **skills** instaladas (ver "Instalar las skills" más abajo).

> 💡 Para comprobar si ya tienes algo instalado, abre la Terminal (Mac) o PowerShell (Windows) y escribe el comando de la columna "Comprobar". Si responde con un número de versión, ya lo tienes.

| Programa | Comprobar |
| --- | --- |
| FFmpeg | `ffmpeg -version` |
| Python | `python3 --version` (Mac) · `python --version` (Windows) |
| Node.js | `node --version` |

### En Mac

1. **Instala Homebrew** (un "instalador de programas" para Mac). Abre la app **Terminal** y pega:
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   Sigue las instrucciones que aparezcan (te pedirá tu contraseña de la Mac).

2. **Instala FFmpeg, Python y Node:**
   ```bash
   brew install ffmpeg python node
   ```

3. **Instala los paquetes de Python:**
   ```bash
   python3 -m pip install faster-whisper pycapcut pillow requests
   ```
   Opcional, para recortar criaturas y personajes de anime:
   ```bash
   python3 -m pip install "rembg[cpu]"
   ```

4. **Instala CapCut Desktop** desde [capcut.com](https://www.capcut.com) o la Mac App Store, y ábrelo una vez para que cree sus carpetas.

5. **Instala Google Chrome** si no lo tienes ([google.com/chrome](https://www.google.com/chrome)).

6. **Instala Claude Code** siguiendo [la guía oficial](https://docs.claude.com/en/docs/claude-code/setup) e inicia sesión.

### En Windows

1. **Instala FFmpeg, Python y Node** con `winget`, el instalador que ya trae Windows 10 y 11. Abre **PowerShell** y pega:
   ```powershell
   winget install Gyan.FFmpeg
   winget install Python.Python.3.12
   winget install OpenJS.NodeJS.LTS
   ```
   **Cierra PowerShell y ábrelo de nuevo** para que reconozca los programas recién instalados.

   > Si prefieres instaladores normales: FFmpeg desde [ffmpeg.org](https://ffmpeg.org/download.html), Python desde [python.org](https://www.python.org/downloads/) (marca la casilla **"Add Python to PATH"**) y Node desde [nodejs.org](https://nodejs.org).

2. **Instala los paquetes de Python:**
   ```powershell
   python -m pip install faster-whisper pycapcut pillow requests
   ```
   Opcional, para recortar criaturas y personajes de anime:
   ```powershell
   python -m pip install "rembg[cpu]"
   ```

3. **Instala CapCut Desktop** desde [capcut.com](https://www.capcut.com) y ábrelo una vez.

4. **Instala Google Chrome** si no lo tienes.

5. **Instala Claude Code** siguiendo [la guía oficial](https://docs.claude.com/en/docs/claude-code/setup) e inicia sesión.

> ⚠️ En Windows, el comando de Python suele ser `python` en vez de `python3`. Claude lo detecta solo, pero tenlo en cuenta si lees los comandos de esta guía.

### Instalar las skills

Las skills se instalan con un solo comando (necesitas Node.js, ya instalado en el paso anterior). Abre la Terminal o PowerShell y pega:

```bash
# Las 4 skills de edición
npx skills add https://github.com/925ctrl/emerlive-skills/tree/main/packages/edicion-skill -g

# Las skills de efectos animados y de medios que usa el director (incluye media-use:
# imágenes, iconos, logos, música, sonidos y recorte de fondo en video)
npx skills add heygen-com/hyperframes -g
```

`-g` las instala para tu usuario (sirven en cualquier carpeta). El comando detecta qué agentes tienes (Claude Code, Codex, Gemini CLI, Cursor…) y te pregunta en cuáles instalarlas. Para elegirlos directamente, añade `-a claude-code` (o `-a '*'` para todos).

> ⚠️ Instala siempre las 3 juntas: `implement-plan-editor` y `sync-edition` usan los programas de `video-director`. Si solo quieres una, que sea `video-director`: `npx skills add 925ctrl/emerlive-skills --skill video-director -g`.

Para actualizarlas más adelante: `npx skills update -g`.

### Dónde guarda CapCut los proyectos

Las skills dejan el proyecto editado directamente en la carpeta de proyectos de CapCut. Normalmente lo encuentran solas:

| Sistema | Carpeta de proyectos de CapCut |
| --- | --- |
| Mac | `~/Movies/CapCut/User Data/Projects/com.lveditor.draft` |
| Windows | `C:\Users\<tu usuario>\AppData\Local\CapCut\User Data\Projects\com.lveditor.draft` |

Si cambiaste esa carpeta en la configuración de CapCut, díselo a Claude la primera vez.

### Primera prueba

1. Crea una carpeta de prueba y pon dentro un video corto (1-2 minutos, donde hables).
2. Abre la Terminal o PowerShell en esa carpeta y escribe `claude`.
3. Escribe: **"Edita este video como un TikTok de 30 segundos, decide tú"**.
4. Si falta algo por instalar, Claude te dirá exactamente qué es y cómo instalarlo.

> 💡 La primera vez tarda más: el programa que transcribe tu voz descarga su modelo (unos cientos de MB) y HyperFrames prepara su navegador. Las siguientes veces va mucho más rápido.

---

## 1. La idea en 30 segundos

1. Pones tu grabación (de OBS, del celular, de la cámara) en una carpeta.
2. Le dices a Claude **"edita mi video"**.
3. Claude te hace unas preguntas cortas (formato, duración, estilo...).
4. Te muestra un **plan** con todo lo que va a hacer. Tú lo apruebas o pides cambios.
5. Claude arma el proyecto y lo abres en **CapCut**, ya editado.
6. Si retocas algo a mano en CapCut, escribes **`/sync-edition`** y Claude lo recuerda.
7. En el próximo capítulo le dices **"usa el estilo del capítulo anterior"** y sale con la misma estética.

---

## 2. Cómo organizar tus carpetas

Una carpeta por video. Así cada video guarda su propio material y su propia "ficha de estilo".

```
Documents/
  EmerliveYT/
    zelda-ocarina-of-time/
      capitulo-1-zelda/
        grabacion.mp4          ← tu video en bruto
        EDIT_STYLE.md          ← la ficha de estilo (se crea sola)
      capitulo-2-zelda/
        grabacion.mp4
      capitulo-3-zelda/
        grabacion.mp4
    clips-tiktok/
      clip-jefe-final/
        grabacion.mp4
```

No hace falta que la estructura sea exactamente esta. Lo único importante es: **un video = una carpeta**.

Si tienes música o efectos de sonido propios, puedes dejarlos en una carpeta `assets/` dentro de la carpeta del video (`assets/music/`, `assets/sfx/`).

---

## 3. video-director: el director

### Qué hace

Convierte una grabación larga y sin editar en un video con ritmo: quita silencios y partes aburridas, arma un inicio que engancha, añade subtítulos, zooms, efectos animados con el estilo del juego, memes de los personajes, música y efectos de sonido.

Sirve para:
- Gameplays (YouTube largo o TikTok/Reels/Shorts).
- Videos explicativos.
- Documentales o video-ensayos.
- Clips de podcast, vlog o "cabeza parlante" (alguien hablando a cámara).

Lo que añade según el tipo de video:
- **Datos en pantalla:** detecta en lo que dices cifras ("de 100.000 a 245.000", y calcula el +145%), comparaciones, listas, fechas y nombres, y propone un gráfico o una imagen para cada uno.
- **Composiciones:** pantalla dividida, tú en una esquina mientras el gráfico ocupa la pantalla, o un título detrás de ti.
- **Estilo:** si el video es de un juego, copia su estilo. Si es una grabación tuya, usa tu kit de marca (`brand_kit.json`: logo, colores, fuentes; se guarda una vez y sirve para todos tus videos) o uno de 9 estilos predefinidos (finanzas, tecnología, ciencia, editorial, creador, collage, documental, lifestyle, podcast).
- **Imágenes y sonidos que no tienes:** los busca o genera con `media-use`.
- **Variedad:** no repite el mismo tipo de efecto dos veces seguidas.

### Cómo se empieza

Abre Claude Code **dentro de la carpeta del video** y escribe algo natural, por ejemplo:

> "Edita mi video para YouTube"

> "Hazme un short de TikTok con lo mejor de esta partida"

> "Quítale los silencios y ponle subtítulos"

### Qué va a pasar

**Paso 1. Claude mira tu material.** Revisa la duración, la calidad y el audio, y empieza a transcribir lo que dices mientras te hace preguntas.

**Paso 2. La entrevista.** Te hace preguntas cortas con opciones para elegir. Por ejemplo:

- ¿Para dónde es? → YouTube horizontal / TikTok vertical / ambos
- ¿Cuánto debe durar? → 30-60 segundos / 6-12 minutos / lo que pida el contenido
- ¿Qué ritmo? → frenético / dinámico / tranquilo
- ¿Qué tono? → humor y memes / épico / serio
- ¿Subtítulos? → palabra por palabra con colores / frases abajo / sin subtítulos
- ¿Efectos? → gráficos animados / memes de personajes / zooms / transiciones
- ¿Música? → la tuya / la añades tú en TikTok / sin música
- ¿Algún momento que no puede faltar? → "el golpe final al jefe"

> 💡 Si no quieres pensar, responde **"decide tú"** y Claude elige lo que mejor funciona para ese tipo de video.

**Paso 3. Claude estudia el video.** Busca el mejor momento para el inicio, los momentos de más emoción, las partes muertas (menús, pantallas de carga) y los colores y tipografía del juego. Así los efectos parecen parte del juego y no una plantilla genérica.

**Paso 4. El plan de producción.** Claude escribe un archivo `production_plan.md` con todo lo que va a hacer, numerado para que sea fácil comentarlo:

- **C1, C2, C3...** los cortes (qué partes se quedan y en qué orden).
- **E1, E2...** los efectos.
- **M1, M2...** los memes de personajes.
- **A1, A2...** el audio (música, efectos de sonido).

Muchas veces también te muestra una **imagen de muestra** de un efecto, para que veas el estilo antes de aprobarlo.

**Paso 5. Tú decides.** Lees el plan y respondes:

- **"Apruebo"** → Claude arma el proyecto él mismo.
- **`/implement-plan-editor`** → lo arma el "montador" (más barato, mira la sección 4).
- **Pides cambios**, por ejemplo: *"quita el C4, el E2 que sea más corto y el inicio que empiece con el grito"*. Claude corrige solo eso y te lo vuelve a mostrar.

**Nada se edita hasta que apruebas.** Así no se pierde tiempo armando algo que no querías.

**Paso 6. Abrir en CapCut.** Cuando termina, te dice el nombre del proyecto (por ejemplo `Zelda_Cap1_v1`).

> ⚠️ Cierra CapCut **del todo** y vuelve a abrirlo. Si no, no aparece el proyecto nuevo.

### Pedir correcciones después

Una vez armado, puedes pedir cambios citando los números del plan o los minutos del video:

> "En el 2:15 corta más rápido"

> "Sube un poco la música en el C7"

> "Cambia el texto del E3 por 'EL REY DEL FUEGO'"

Cada corrección crea una versión nueva (`_v2`, `_v3`...) sin borrar la anterior, por si quieres volver atrás.

---

## 4. /implement-plan-editor: el montador

### Qué hace

Toma un plan ya escrito y aprobado y lo convierte en el proyecto de CapCut. **No inventa nada nuevo**: hace exactamente lo que dice el plan.

### Por qué usarlo

Pensar el plan es la parte difícil. Ejecutarlo es mecánico. Este comando hace la parte mecánica con un modelo más económico, así que **gastas menos** que si el director lo hiciera todo.

### Cómo se usa

Cuando el director te muestra el plan y te gusta, en vez de escribir "apruebo", escribe:

```
/implement-plan-editor
```

Escribir el comando **ya cuenta como aprobar el plan**.

Si en la carpeta hay varios planes (por ejemplo uno para YouTube y otro para TikTok), indica cuál:

```
/implement-plan-editor production_plan_tiktok.md
```

### Qué recibes al final

Un resumen corto con:
- El nombre del proyecto y cuánto dura.
- Cuántos cortes, efectos, memes y subtítulos se hicieron.
- Si algo falló (por ejemplo, un recorte de personaje que no salió bien) y qué se hizo en su lugar.
- Cómo abrirlo en CapCut.

También deja creada la **ficha de estilo** `EDIT_STYLE.md` en la carpeta del video.

---

## 5. La ficha de estilo (EDIT_STYLE.md)

Es un archivo que se crea solo en la carpeta de cada video editado. Describe **cómo quedó la edición**, con valores concretos:

- **Resumen:** tipo de video, juego, formato, duración.
- **Ritmo:** cómo empieza, cada cuánto hay un corte, cómo termina.
- **Subtítulos:** tamaño, colores, posición, cuántas palabras por bloque y cómo se escriben tus palabras especiales (ej. "parcero").
- **Look:** colores, tipografías y estilo de los efectos.
- **Efectos y memes:** cuáles se repiten (ej. la tarjeta con el nombre del jefe) y qué personajes ya están recortados.
- **Audio:** volumen de la música, de tu voz y del juego, y tipo de efectos de sonido.
- **Ajustes manuales:** lo que tú cambiaste en CapCut.
- **Reglas para el próximo video:** lo que Claude debe repetir o evitar.

Puedes abrirla y leerla como cualquier documento. Incluso puedes escribirle tus propias reglas a mano, por ejemplo:

```
## 8. Reglas para el próximo video
- Nunca poner zoom cuando hablo con un personaje.
- El nombre del jefe siempre en dorado.
```

---

## 6. /sync-edition: el memorioso

### El problema que resuelve

Claude te entrega el proyecto en CapCut, pero tú casi siempre le das tus toques finales: agrandas los subtítulos, borras un corte, añades una transición... Si nadie anota esos cambios, el próximo capítulo saldrá otra vez con el estilo de antes.

### Qué hace

Lee el proyecto de CapCut tal como lo dejaste, lo compara con lo que Claude había armado y anota las diferencias en la ficha `EDIT_STYLE.md`. **No toca tu proyecto de CapCut**: solo lo lee.

### Cómo se usa

1. Termina tus retoques en CapCut y **guarda** (no hace falta cerrarlo).
2. Abre Claude Code en la carpeta del video (ej. `capitulo-1-zelda/`).
3. Escribe:

```
/sync-edition
```

Si tienes varias versiones y quieres una en concreto:

```
/sync-edition Zelda_Cap1_v2
```

### Ejemplo real

Supón que en CapCut:
- Subiste el tamaño de los subtítulos de 8 a 10.
- Borraste un zoom en una escena de diálogo.
- Corregiste la palabra "daronia" por "Darunia".

Después de `/sync-edition`, la ficha queda así:

```
## 7. Ajustes manuales
- 29/11/2026: subtítulos tamaño 8 → 10.
- 29/11/2026: quitado el zoom del diálogo con Darunia (1:42).
- 29/11/2026: corregido "daronia" → "Darunia".

## 8. Reglas para el próximo video
- Subtítulos en tamaño 10.
- Sin zoom en escenas de diálogo.
```

Y la palabra "Darunia" queda guardada para que los próximos subtítulos ya salgan bien escritos.

> 💡 Claude distingue entre **gustos** y **cambios puntuales**. Si borraste un momento porque era aburrido, eso no se vuelve una regla. Si cambiaste el tamaño de todos los subtítulos, sí.

> ⚠️ Si después le pides a Claude una nueva versión de **ese mismo video**, la arma desde su plan, que no incluye tus retoques a mano. Tus retoques sí quedan en la ficha y se aplican como reglas a los **videos siguientes**.

---

## 7. Editar una serie con el mismo estilo

Esta es la parte donde todo se junta. Ejemplo con una serie de Zelda:

### Capítulo 1: crear el estilo

```
cd EmerliveYT/zelda-ocarina-of-time/capitulo-1-zelda
```
1. "Edita mi video para YouTube" → entrevista completa → plan → apruebas.
2. Abres en CapCut y retocas a tu gusto.
3. `/sync-edition` → la ficha guarda el estilo final.

### Capítulo 2: reutilizar el estilo

```
cd ../capitulo-2-zelda
```
Dile:

> "Edita este capítulo con el estilo de ../capitulo-1-zelda/EDIT_STYLE.md"

Claude ya conoce tu estilo, así que la entrevista se reduce a:
- "¿Mismo estilo que el capítulo 1?" → Sí.
- "¿Cuánto debe durar?" y "¿Algún momento obligatorio?"

Usa los mismos colores, tipografías, subtítulos y efectos. Los personajes que ya recortó en el capítulo 1 los reutiliza. Solo crea cosas nuevas para lo que no ha aparecido antes (un jefe nuevo, una zona nueva).

> 💡 Si no le das la referencia pero hay fichas en las carpetas de al lado, Claude te pregunta: *"¿Quieres usar el estilo de un video anterior?"* y te deja elegir.

### Capítulo 8: serie larga, varias referencias

Cuando ya llevas muchos capítulos, puedes pasarle varias fichas a la vez:

> "Edita con el estilo de los capítulos 5, 6 y 7"

O todas de golpe:

> "Usa como referencia ../capitulo-*/EDIT_STYLE.md"

Cuando combina varias fichas, Claude sigue estas reglas:

| Qué | Cómo lo decide |
| --- | --- |
| Colores, tipografías, tamaño de subtítulos, volúmenes | Usa los del capítulo **más reciente** (tu estilo pudo evolucionar). |
| Reglas y ajustes manuales | **Suma** las de todos. Si una se repite en 2 o más capítulos, la toma como regla firme. |
| Personajes recortados | **Junta** los de todos. Un personaje recortado en el capítulo 3 sirve en el 8. |
| Contradicciones | Te las muestra para que decidas. Ej.: "En el cap. 2 los subtítulos iban en 8 y en el cap. 7 en 10; uso 10". |

---

## 8. Ejemplos rápidos de qué decir

| Quiero... | Escribo... |
| --- | --- |
| Editar un gameplay para YouTube | "Edita este gameplay para YouTube, unos 10 minutos" |
| Un TikTok con lo mejor | "Hazme un TikTok de 45 segundos con lo mejor de la partida" |
| La misma grabación en dos formatos | "Quiero una versión para YouTube y otra para TikTok" |
| Que decida Claude | "Decide tú" (durante la entrevista) |
| Aprobar el plan de la forma barata | `/implement-plan-editor` |
| Aprobar y que lo haga el director | "Apruebo" |
| Cambiar algo del plan | "Quita el C3 y haz el E1 más corto" |
| Corregir el video ya armado | "En el 3:20 el subtítulo dice mal 'Ganon'" |
| Guardar mis retoques de CapCut | `/sync-edition` |
| Seguir el estilo del capítulo anterior | "Edita con el estilo de ../capitulo-1-zelda/EDIT_STYLE.md" |
| Seguir el estilo de toda la serie | "Usa como referencia ../capitulo-*/EDIT_STYLE.md" |

---

## 9. Preguntas frecuentes

**¿Claude borra o modifica mi grabación original?**
No. El proyecto de CapCut usa tu archivo original sin tocarlo. Eso sí, **no muevas ni renombres la grabación** después de armar el proyecto, o CapCut no la encontrará.

**El proyecto no aparece en CapCut.**
Cierra CapCut por completo y vuelve a abrirlo. Si sigue sin aparecer (algunas versiones nuevas de CapCut rechazan proyectos generados), crea un proyecto vacío en CapCut y dile a Claude su nombre para que lo use como base.

**¿Puedo usar canciones de moda de TikTok?**
Esas se añaden directamente en TikTok o Instagram al subir el video, por temas de derechos de autor. Claude puede dejar el espacio preparado.

**¿Qué pasa si un efecto o un recorte sale mal?**
El plan siempre trae un "plan B" para cada cosa arriesgada (por ejemplo, si el recorte de un personaje falla, se muestra dentro de un marco). Al final te dice qué tuvo que cambiar.

**¿Tengo que usar /sync-edition siempre?**
Solo si retocaste algo a mano en CapCut. Si no tocaste nada, la ficha ya está al día.

**¿Puedo editar la ficha EDIT_STYLE.md yo mismo?**
Sí. Es un documento de texto normal. Añadir reglas propias en la sección "Reglas para el próximo video" es una buena forma de enseñarle tu estilo a Claude.

**¿Qué necesito tener instalado?**
Todo está en la sección 0 ("Primeros pasos"). Si falta algo, Claude te avisa y te dice cómo instalarlo.

---

## 10. Resumen visual del flujo

```
  Tu grabación
       │
       ▼
  "Edita mi video" ──► Entrevista ──► Plan de producción
                                           │
                     ┌─────────────────────┴───────────────┐
                     ▼                                     ▼
                "Apruebo"                       /implement-plan-editor
                     └─────────────────┬───────────────────┘
                                       ▼
                        Proyecto en CapCut + EDIT_STYLE.md
                                       │
                               Retocas en CapCut
                                       │
                                       ▼
                                 /sync-edition
                                       │
                                       ▼
                       EDIT_STYLE.md actualizado ──► Próximo capítulo
                                                     "usa el estilo de..."
```
