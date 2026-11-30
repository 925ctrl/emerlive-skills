# Guía para agentes: añadir skills a este repo

Este repo agrupa skills en paquetes bajo `packages/`. El CLI `skills` (`npx skills add`) descubre cada carpeta que tenga un `SKILL.md`, así que no hay que registrar nada en otro sitio, salvo la tabla del `README.md`.

## Reglas

1. **Ubicación:** cada skill vive en `packages/<paquete>/<skill>/SKILL.md`. Un paquete reúne skills que trabajan juntas. Una skill independiente va en su propio paquete, con el nombre de la skill.
2. **Nombres:** `<skill>` y `<paquete>` en kebab-case (`a-z`, `0-9`, `-`). El `name:` del frontmatter debe coincidir exactamente con el nombre de la carpeta y ser único en todo el repo, porque `--skill <name>` lo busca en todo el repo.
3. **Frontmatter mínimo:**
   ```yaml
   ---
   name: <skill>
   description: Qué hace y cuándo usarla (frases que diría el usuario). Es lo único que el agente lee para decidir si la activa.
   ---
   ```
   Campos propios de un harness (`model`, `context: fork`, `disable-model-invocation`, `argument-hint`, `allowed-tools`) se pueden dejar: los demás harnesses los ignoran. Si cambian el comportamiento, explica también la alternativa en el cuerpo (regla 5).
4. **Rutas:** dentro de una skill, referencia sus archivos con rutas relativas a su carpeta (`references/x.md`, `scripts/y.py`). Para usar otra skill del mismo paquete, apunta a la carpeta hermana (`../<otra-skill>`) con `~/.claude/skills/<otra-skill>` como alternativa. Nunca rutas absolutas de tu máquina (`/Users/...`).
5. **Portabilidad:** cuando una instrucción dependa de algo propio de un harness (una herramienta como `AskUserQuestion`, `$ARGUMENTS`, comandos `/nombre`, subagentes, elegir modelo), nómbralo para ese harness y da la alternativa genérica: "en Claude Code, X; si no existe, Y". No quites la vía del harness original.
6. **Sin secretos ni datos personales:** el repo es público. Claves por variable de entorno (`os.environ`), nada de tokens, emails, rutas de usuario ni material con derechos (música, videos) dentro de las skills.
7. **Dependencias:** lista en el `SKILL.md` (sección de requisitos) los programas, paquetes y otras skills que necesita, con la fuente de instalación. Ejemplo: `npx skills add heygen-com/hyperframes`.
8. **Ignorados:** no subas `.DS_Store`, `__pycache__`, salidas de pruebas ni archivos generados (ya están en `.gitignore`).
9. **Guía de primeros pasos al día:** un paquete con `GETTINGSTARTED.md` lo actualiza en el mismo commit que cambia cualquiera de sus skills (comportamiento, comandos, archivos que piden o producen). Actualiza las secciones afectadas, sube `guide_version` y `updated` en el frontmatter, y añade una entrada arriba en "Historial de cambios". Una página nueva (sección `##`) también va en la lista `pages`. Cambios que no afectan al uso (refactor, typos) no lo necesitan: pon `[skip-guide]` en el mensaje del commit. La CI (`.github/workflows/guide-check.yml`) rechaza el PR si falta.

## Pasos para añadir una skill

1. Crea la carpeta: `mkdir -p packages/<paquete>/<skill>`. Para empezar desde una plantilla, ejecuta `npx skills init <skill>` dentro de `packages/<paquete>/`. Si la skill ya existe en tu máquina (`~/.claude/skills/<skill>`), cópiala sin basura: `rsync -a --exclude .DS_Store --exclude __pycache__ ~/.claude/skills/<skill>/ packages/<paquete>/<skill>/`.
2. Revisa el `SKILL.md` contra las reglas 2-7. Busca restos no portables y datos privados:
   ```bash
   grep -rnI -e "/Users/" -e "~/.claude" -e "AskUserQuestion" -e '$ARGUMENTS' -e "@gmail" packages/<paquete>/<skill>
   ```
   Cada aparición debe estar justificada (con su alternativa genérica) o eliminarse.
3. Si el paquete es nuevo, crea `packages/<paquete>/README.md`: qué hace el paquete, qué skills tiene, requisitos, el comando de instalación y cómo se usa.
4. Añade una fila a la tabla **Paquetes** del `README.md` raíz. Si el paquete ya existía, añade la skill a su fila y a su `README.md`. Si el paquete tiene `GETTINGSTARTED.md`, añade la skill a su tabla de introducción, dale su sección con la misma estructura que las demás (Qué hace · Cuándo usarla · Qué necesitas · Cómo se usa · Ejemplo · Qué obtienes) y regístrala en `pages` (regla 9).
5. Comprueba que el CLI la descubre, desde la raíz del repo:
   ```bash
   npx skills add . --list                       # debe aparecer en el repo
   npx skills add ./packages/<paquete> --list    # y en su paquete
   ```
6. Haz commit y push (`git add packages/<paquete> README.md && git commit -m "Add <skill> skill" && git push`). Después del push, verifica desde GitHub: `npx skills add 925ctrl/emerlive-skills --list`.

## Comandos de instalación que hay que documentar

Para cada paquete o skill nueva, el README del paquete debe incluir los comandos (sustituye los nombres):

```bash
# Paquete completo: URL de la carpeta del paquete en GitHub
npx skills add https://github.com/925ctrl/emerlive-skills/tree/main/packages/<paquete> -g

# Una skill concreta: repo + --skill con el name del frontmatter
npx skills add 925ctrl/emerlive-skills --skill <skill> -g
```

Opciones útiles: `-a <agente>` (o `-a '*'`) elige agentes, `-y` omite preguntas, `--copy` copia en vez de enlazar y `--list` solo lista.
