---
name: briefing-editions
description: "Render recurring briefings as a single-file HTML newspaper."
version: 1.0.1
author: Rron Cena
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [briefings, html, cron, reading, design, local-first]
    related_skills: [hermes-agent]
---

# Briefing Editions

Turn recurring output — cron briefings, research sessions, weekly reviews — into a designed, single-file HTML page the reader opens in a browser. It is a reader, not a dashboard.

## When to use

- A scheduled run should arrive as a readable page instead of a wall of chat messages.
- Several jobs should merge into one morning edition.
- A user asks for a better display of briefings, articles or threads than chat.
- Not for live monitoring or controlling agents — that is a cockpit, and out of scope.

## Files

This folder is the source of truth.

| File | Role |
|---|---|
| `template.html` | The design: masthead, sections, CSS, tabs, read/copy behavior. |
| `render.py` | Deterministic renderer, Python standard library only. |
| `data/sample.json` | A fictional sample edition showing every block. |
| `examples/sample-edition.html` | Rendered sample; open it to see the design. |
| `README.md` | Full data schema and install notes. |

The look is minimal editorial: paper background, one 860 px column, system sans headlines, one accent, hairline rules. Ask before redesigning.

## Core architecture — do not violate

**The model writes the news; the template writes the page.**

- The model emits structured JSON only.
- `render.py` injects it into `template.html`.
- CSS lives in the template: zero design tokens per run, and the look never drifts.
- Never let the model generate HTML/CSS per run — extra output tokens and a different design every day.
- Keep the skill prompt lean; point at files instead of pasting the template.

## Procedure

1. Gather the run's content. Use only what the source run produced. Never invent items, dates, counts or URLs to fill a section. An empty section is valid; print a one-line "nothing verified today" instead.
2. Write `data/<YYYY-MM-DD>.json` with `edition`, `lead`, `sections`, `sidebar`, `footer` (schema in `README.md`). The default is a text-only digest; blocks are opt-in per item.
3. Render:
   `python render.py data/<YYYY-MM-DD>.json`
   Use `--out` to choose the output file or folder; the default is `editions/<slug>.html` next to the script.
4. Design work only: open the output in a browser at desktop width, check light and dark (`prefers-color-scheme`) and read top/mid/bottom. Scheduled runs skip this check and only confirm the file exists.
5. Deliver. In Hermes, a cron run cannot rely on its own delivery target to carry a file: call `hermes send --to telegram "MEDIA:<absolute path>"` explicitly, or attach the file in chat. Do not end a scheduled message with a bare `MEDIA:` line.
6. Cron wiring: the job needs shell access to run the renderer. If a job lacks it, have it write the JSON and render in a later step; never skip the render silently.

## JSON shape

Point at `README.md`; do not paste the schema into the prompt unless the user asks. Sections may set `nav` (short mobile jump label, under 14 characters) and `cat` (`read`, `watch`, `ran`, `code`) when the edition has tabs.

## Blocks and tabs

`render.py` supports `kind` = `text` (default), `video`, `image`, `task`, `code`, `alert`, plus optional `media`, `status` and `details` (see README). When `edition.tabs` is present, every section needs a `cat` matching a tab id (`read`, `watch`, `ran`, `code`); otherwise the tab shows nothing.

## Design and delivery rules

- One file: inline CSS, system fonts, no external assets by default. Media blocks use CSS placeholders; an optional `image` URL is the only remote asset. The page renders offline.
- Links are plain `https://`.
- Theme: Auto follows the system; Light and Dark force a mode. The switch is CSS-only so it works in Quick Look; browsers persist the choice. The switch uses inline SVG icons for Auto / Light / Dark with hidden text labels.
- Every item gets Copy (headline + URL) and Mark read; both are hidden unless JavaScript runs, so Quick Look shows no dead buttons.
- Read state is per-file localStorage; no archive, index or cross-device sync.
- Include print styles.
- iOS cannot open a local `.html` file in Safari. A Telegram attachment opens in Quick Look: inline CSS renders, JavaScript does not, and links open Safari. Copy/Mark read do nothing there. For the full interactive page, serve the file over a URL (LAN or tunnel).
- A PDF edition is the native fallback: render the same page to PDF; links stay clickable, at the cost of JavaScript and read state.

## Cost

- Design/CSS: zero per run — it is a file.
- Content: structured JSON roughly the size of the markdown brief it replaces; expect ~10–30% more output tokens.
- Renderer: zero LLM tokens.

## Pitfalls

- Stuffing the template or CSS into the prompt is the main token leak and the cause of design drift. Don't.
- Don't grep the rendered page for `}}` as a leftover check: CSS media queries end with `}}`. Check `{{` only.
- Don't let a summary claim more than its source; the model paraphrases, it must not add conclusions, numbers or certainty.
- Don't add fake media to a live edition.
- Don't build an app or server before the laptop edition proves itself as a daily habit.

## Scope gate

- If the user asks for a "cockpit", "dashboard" or multi-agent control surface, propose the reader first. Unify the artifacts, not the agents: output files are stable; live APIs are a treadmill.
- Time-box: one HTML edition is the paper prototype. Build the smallest version that answers "would I read this every morning?" before any product.

## License

MIT. No support guarantee; issues are welcome.
