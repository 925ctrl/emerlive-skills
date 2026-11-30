# emerlive-skills

Colección de skills de agente (formato abierto [Agent Skills](https://agentskills.io): una carpeta con `SKILL.md`) agrupadas en paquetes. Se instalan con el CLI [`skills`](https://github.com/vercel-labs/skills) en Claude Code, Codex, Gemini CLI, Cursor, GitHub Copilot, OpenCode y otros agentes compatibles.

## Paquetes

| Paquete | Skills | Para qué |
| --- | --- | --- |
| [`edicion-skill`](packages/edicion-skill/) | `brand-kit`, `video-director`, `implement-plan-editor`, `sync-edition` | Convierte grabaciones en proyectos editables de CapCut Desktop, con kit de marca, entrevista, plan aprobado, efectos HyperFrames y aprendizaje del estilo entre videos. [Primeros pasos](packages/edicion-skill/GETTINGSTARTED.md) · [Guía de uso](packages/edicion-skill/README.md). |

## Instalar

Todos los comandos aceptan `-g` (instalar para tu usuario, en vez de solo el proyecto actual), `-a <agente>` (p. ej. `-a claude-code`, `-a codex`, `-a '*'` para todos) y `-y` (sin preguntas).

```bash
# Ver qué skills hay en el repo
npx skills add 925ctrl/emerlive-skills --list

# Todo el repo (todos los paquetes)
npx skills add 925ctrl/emerlive-skills -g

# Un paquete completo (por ejemplo, las 4 skills de edición)
npx skills add https://github.com/925ctrl/emerlive-skills/tree/main/packages/edicion-skill -g

# Una sola skill
npx skills add 925ctrl/emerlive-skills --skill video-director -g

# Varias skills sueltas
npx skills add 925ctrl/emerlive-skills --skill video-director --skill sync-edition -g
```

Actualizar lo instalado: `npx skills update -g`. Quitar: `npx skills remove <skill> -g`.

> Las skills de un mismo paquete pueden depender entre sí. En `edicion-skill`, `brand-kit`, `implement-plan-editor` y `sync-edition` usan los scripts de `video-director`, así que instala siempre el paquete completo o, como mínimo, `video-director`.

## Estructura

```
packages/
  <paquete>/
    README.md          guía del paquete para personas
    <skill>/
      SKILL.md         frontmatter name + description, e instrucciones
      references/      (opcional) documentación que la skill abre cuando la necesita
      scripts/         (opcional) código que la skill ejecuta
```

Para añadir una skill o un paquete nuevo, sigue [AGENTS.md](AGENTS.md).

## Licencia

[MIT](LICENSE).
