# Briefing Editions

A single-file HTML "newspaper" for Hermes cron output. The model writes the news as JSON; this folder turns it into a page that opens in any browser.

A reading layer, not a dashboard: the agents write, the template makes the page.

## Screenshots

| Desktop (light) | Desktop (dark) |
|---|---|
| ![Desktop light](assets/desktop-light.png) | ![Desktop dark](assets/desktop-dark.png) |

| Phone (tabs) | Phone (dark) |
|---|---|
| ![Phone tabs](assets/phone-tabs.png) | ![Phone theme](assets/phone-theme.png) |

## Install

With Hermes:

```bash
hermes skills install rronc/briefing-editions/
```

Manual: clone the repo into your skills directory, or copy the folder anywhere and run it directly. Requires Python 3.10+; no third-party packages.

## Quick start

```bash
python render.py data/sample.json
```

Open `editions/sample-edition.html` in a browser. To choose the output file or folder:

```bash
python render.py data/sample.json --out /tmp/sample.html
```

## Files

| File | Purpose |
|---|---|
| `template.html` | The design. Edit the CSS, masthead and layout here. |
| `render.py` | Deterministic renderer. Standard library only. |
| `data/sample.json` | Fictional sample content; one file per edition. |
| `examples/sample-edition.html` | The rendered sample. |
| `editions/` | Default output folder (gitignored). |

## Rules that keep it cheap and consistent

1. **The model writes the JSON. The template writes the page.** Never let the model generate CSS or HTML per run — that costs tokens and the design drifts.
2. **The output is one file.** CSS is inline, fonts are system fonts, and there are no external assets by default. Media blocks use CSS placeholders; an optional `image` URL is the only remote asset.
3. **Links are standard `https://`.**
4. **Read state is localStorage**, scoped per file and per browser. Archive, index and cross-device sync are deliberately not built — not needed.
5. **An empty section is valid.** Do not invent items to fill the page.

**Theme.** The page follows the system by default. The masthead has an Auto / Light / Dark switch; it is CSS-only (works in Quick Look) and persists in browsers via localStorage.

## Data shape (minimum)

```json
{
  "edition": {"title": "...", "date": "2026-01-15", "slug": "sample-edition", "date_line": "...", "issue": "...", "source_line": "...", "tabs": [{"id": "all", "label": "All"}]},
  "lead": {"kicker": "...", "title": "...", "standfirst": "...", "meta": "...", "chips": ["..."], "url": "https://..."},
  "sections": [{"name": "...", "nav": "Short", "cat": "read", "items": [{"kind": "text", "kicker": "...", "title": "...", "summary": "...", "meta": "...", "url": "https://..."}]}],
  "sidebar": {
    "note": {"title": "...", "body": "..."},
    "watch": {"title": "...", "items": [{"title": "...", "why": "..."}]},
    "scanned": "...",
    "creators": [{"name": "...", "meta": "...", "body": "...", "url": "https://..."}]
  },
  "footer": "..."
}
```

`slug` controls the output filename. `nav` is the short label for the mobile jump bar. `tabs` is optional; when present, sections need `cat` (`read`, `watch`, `ran`, `code`) and the page gets CSS-only view tabs.

## Multi-format item blocks

- `kind`: `text` (default), `video`, `image`, `task`, `code`, `alert`.
- `media`: `{"type": "video" | "image", "platform": "YouTube", "label": "YT", "duration": "18:42", "image": "https://...", "alt": "..."}` — omit `image` to use the built-in CSS placeholder.
- `status`: `{"label": "done", "tone": "ok" | "warn" | "bad" | "neutral"}`.
- `details`: `{"summary": "View log", "body": "line 1\nline 2", "table": [{"label": "...", "value": "..."}]}` — renders a no-JS `<details>` drawer.

The design is single-column; `columns` is ignored. The sample edition exercises every block: `data/sample.json` → `examples/sample-edition.html`.

## Output

By default the renderer writes `editions/<slug>.html` next to `render.py`. `--out` accepts either a file path (`.html`) or a directory. The template is loaded relative to `render.py`, so the folder can be cloned anywhere.

## Limits

- Quick Look on iOS renders inline CSS but does not run JavaScript: tabs, theme, links and `<details>` work; Copy and Mark read are hidden there.
- The file is self-contained by default. An `image` URL in `media` is the only remote asset.
- No server, no accounts, no database.

## License

MIT. No support guarantee; issues are welcome.
