#!/usr/bin/env python3
"""Render a Hermes briefing JSON into a single-file HTML edition.

Usage:
    python render.py data/sample.json
    python render.py data/sample.json --out editions/sample-edition.html

The model writes the news (JSON); this script writes the page (template).
No third-party packages.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATE = (ROOT / "template.html").read_text(encoding="utf-8")


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def render_chips(values: list[str] | None) -> str:
    if not values:
        return ""
    parts = []
    for i, value in enumerate(values):
        cls = "chip hot" if i == 0 else "chip"
        parts.append(f'<span class="{cls}">{esc(value)}</span>')
    return "".join(parts)


def render_sources(values: list[dict] | None) -> str:
    if not values:
        return ""
    return " · ".join(
        f'<a href="{esc(s.get("url"))}" target="_blank" rel="noopener">{esc(s.get("label"))}</a>'
        for s in values
    )


def render_lead(lead: dict | None) -> str:
    if not lead:
        return ""
    url = esc(lead.get("url"))
    title = esc(lead.get("title"))
    if url:
        heading = f'<a href="{url}" target="_blank" rel="noopener">{title}</a>'
    else:
        heading = title
    return f"""
    <section class="lead">
      <div class="kicker">{esc(lead.get("kicker"))}</div>
      <h2 class="lead-title">{heading}</h2>
      <p class="lead-standfirst">{esc(lead.get("standfirst"))}</p>
      <div class="lead-meta"><span>{esc(lead.get("meta"))}</span>{render_chips(lead.get("chips"))}</div>
    </section>"""


ALLOWED_KINDS = {"text", "video", "image", "task", "code", "alert"}
ALLOWED_TONES = {"ok", "warn", "bad", "neutral"}


def render_status(status: object) -> str:
    if not isinstance(status, dict):
        return ""
    tone = status.get("tone", "neutral")
    if tone not in ALLOWED_TONES:
        tone = "neutral"
    return f'<span class="status status-{tone}">{esc(status.get("label"))}</span>'


def render_media(media: object, url: str) -> str:
    if not isinstance(media, dict):
        return ""
    kind = media.get("type", "image")
    if kind not in ("video", "image"):
        kind = "image"
    platform = esc(media.get("platform", "Media"))
    label = esc(media.get("label") or platform[:2].upper())
    duration = media.get("duration")
    image = media.get("image")
    if image:
        art = f'<img src="{esc(image)}" alt="{esc(media.get("alt", ""))}" loading="lazy">'
    else:
        art = f'<div class="media-placeholder"><span>{label}</span></div>'
    play = '<div class="play" aria-hidden="true"></div>' if kind == "video" else ""
    dur = f'<span class="duration">{esc(duration)}</span>' if duration else ""
    badge = f'<span class="platform">{platform}</span>'
    if url:
        return (
            f'<a class="item-media {kind}" href="{url}" target="_blank" rel="noopener" '
            f'aria-hidden="true" tabindex="-1">{art}{play}{badge}{dur}</a>'
        )
    return f'<div class="item-media {kind}">{art}{play}{badge}{dur}</div>'


def render_details(details: object) -> str:
    if not details:
        return ""
    if isinstance(details, str):
        details = {"summary": "Details", "body": details}
    if not isinstance(details, dict):
        return ""
    summary = esc(details.get("summary") or "Details")
    parts: list[str] = []
    table = details.get("table")
    if isinstance(table, list) and table:
        rows = "".join(
            f'<tr><th>{esc(row.get("label"))}</th><td>{esc(row.get("value"))}</td></tr>'
            for row in table
            if isinstance(row, dict)
        )
        if rows:
            parts.append(f'<div class="table-wrap"><table>{rows}</table></div>')
    body = details.get("body")
    if body:
        parts.append(f'<p class="details-text">{esc(body)}</p>')
    if not parts:
        return ""
    return f'<details class="item-details"><summary>{summary}</summary>{"".join(parts)}</details>'


def render_item(item: dict) -> str:
    url = esc(item.get("url"))
    title = esc(item.get("title"))
    kind = item.get("kind", "text")
    if kind not in ALLOWED_KINDS:
        kind = "text"
    status = render_status(item.get("status"))
    details = render_details(item.get("details"))
    media = render_media(item.get("media"), url) if item.get("media") else ""
    if url:
        heading = f'<a href="{url}" target="_blank" rel="noopener">{title}</a>'
        open_link = f'<a class="open" href="{url}" target="_blank" rel="noopener">Open ↗</a>'
    else:
        heading = title
        open_link = ""
    item_key = item.get("url") or slugify(item.get("title"))
    copy_text = esc(f'{item.get("title", "")} — {item.get("url", "")}')
    body = f"""
        <div class="item-kicker">{esc(item.get("kicker"))}{status}</div>
        <h3 class="item-title">{heading}</h3>
        <p class="item-summary">{esc(item.get("summary"))}</p>
        <div class="item-foot">
          <span class="item-meta">{esc(item.get("meta"))}</span>
          <span class="item-actions">
            <button class="copy" type="button" data-copy="{copy_text}" title="Copy headline and link">Copy</button>
            <button class="mark" type="button">Mark read</button>
            {open_link}
          </span>
        </div>
        {details}"""
    media_cls = " has-media" if media else ""
    return f"""
      <article class="item item--{kind}{media_cls}" data-url="{url}" data-key="{esc(item_key)}">
        {media}<div class="item-body">{body}</div>
      </article>"""


def render_section(section: dict, section_id: str) -> str:
    items = "\n".join(render_item(item) for item in section.get("items", []))
    items_cls = "items single" if section.get("columns") == 1 else "items"
    cat = section.get("cat")
    cat_attr = f' data-cat="{esc(cat)}"' if cat else ""
    return f"""
    <section class="section" id="{esc(section_id)}"{cat_attr}>
      <h2 class="section-title">{esc(section.get("name"))}</h2>
      <div class="{items_cls}">{items}</div>
    </section>"""


def slugify(value: object) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")
    return text or "section"


def section_ids(sections: list[dict]) -> list[str]:
    used: dict[str, int] = {}
    ids: list[str] = []
    for section in sections:
        base = slugify(section.get("name"))
        count = used.get(base, 0) + 1
        used[base] = count
        ids.append(base if count == 1 else f"{base}-{count}")
    return ids


def render_nav(sections: list[dict], ids: list[str], has_sidebar: bool, has_tabs: bool = False) -> str:
    if has_tabs:
        return ""
    links = [
        f'<a href="#{esc(section_id)}">{esc(section.get("nav") or section.get("name"))}</a>'
        for section, section_id in zip(sections, ids)
    ]
    if has_sidebar:
        links.append('<a href="#notes">Notes</a>')
    if len(links) < 2:
        return ""
    return '<nav class="jump-nav" aria-label="Sections">' + "".join(links) + "</nav>"


def render_tabs(edition: dict, sections: list[dict], lead: object) -> str:
    tabs = edition.get("tabs")
    if not tabs:
        return ""
    normalized: list[dict] = []
    for tab in tabs:
        if isinstance(tab, str):
            normalized.append({"id": tab, "label": tab.title()})
        elif isinstance(tab, dict) and tab.get("id"):
            normalized.append({"id": tab["id"], "label": tab.get("label") or str(tab["id"]).title()})
    if not normalized:
        return ""

    counts: dict[str, int] = {}
    if lead:
        counts["read"] = counts.get("read", 0) + 1
    for section in sections:
        cat = section.get("cat")
        if cat:
            counts[cat] = counts.get(cat, 0) + len(section.get("items", []))

    inputs: list[str] = []
    labels: list[str] = []
    for index, tab in enumerate(normalized):
        tid = str(tab["id"])
        checked = " checked" if index == 0 else ""
        inputs.append(f'<input type="radio" name="view" id="view-{esc(tid)}" class="view-radio"{checked}>')
        count = counts.get(tid, 0)
        count_html = f'<span class="count">{count}</span>' if tid != "all" and count else ""
        labels.append(f'<label for="view-{esc(tid)}">{esc(tab["label"])}{count_html}</label>')
    return "".join(inputs) + f'<nav class="tabs" aria-label="Views">{"".join(labels)}</nav>'


def render_sidebar(sidebar: dict) -> str:
    parts: list[str] = []

    note = sidebar.get("note") or {}
    if note:
        parts.append(
            f'<div class="note"><h2>{esc(note.get("title"))}</h2><p>{esc(note.get("body"))}</p></div>'
        )

    watch = sidebar.get("watch") or {}
    if watch and watch.get("items"):
        lis = "".join(
            f'<li>{esc(w.get("title"))}<span class="why">{esc(w.get("why"))}</span></li>'
            for w in watch["items"]
        )
        parts.append(
            f'<h2 class="side-title">{esc(watch.get("title"))}</h2><ul class="watch">{lis}</ul>'
        )

    scanned = sidebar.get("scanned")
    if scanned:
        parts.append(f'<p class="scanned">{esc(scanned)}</p>')

    creators = sidebar.get("creators") or []
    if creators:
        cards = []
        for c in creators:
            name = esc(c.get("name"))
            url = esc(c.get("url"))
            label = f'<a href="{url}" target="_blank" rel="noopener"><b>{name}</b></a>' if url else f"<b>{name}</b>"
            initials = esc((c.get("name") or "?").lstrip("@")[:1].upper())
            cards.append(
                f'<div class="creator"><div class="avatar">{initials}</div><div>'
                f'{label}<span class="meta">{esc(c.get("meta"))}</span>'
                f'<p>{esc(c.get("body"))}</p></div></div>'
            )
        parts.append(f'<h2 class="side-title">Creators worth following</h2>{"".join(cards)}')

    return "\n".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render a briefing edition JSON into a single-file HTML page."
    )
    parser.add_argument("source", help="Path to the edition JSON (e.g. data/sample.json)")
    parser.add_argument(
        "--out",
        help="Output file or directory. Default: ./editions/<slug>.html",
    )
    args = parser.parse_args()

    source = Path(args.source)
    data = json.loads(source.read_text(encoding="utf-8"))
    edition = data["edition"]
    sections = data.get("sections", [])
    ids = section_ids(sections)
    tabs = edition.get("tabs")
    body_class = "has-tabs" if tabs else ""

    replacements = {
        "{{PAGE_TITLE}}": esc(f'{edition.get("title")} · {edition.get("date_line")}'),
        "{{TITLE}}": esc(edition.get("title")),
        "{{SUBTITLE}}": esc(edition.get("subtitle")),
        "{{ISSUE}}": esc(edition.get("issue")),
        "{{DATE_LINE}}": esc(edition.get("date_line")),
        "{{SOURCE_LINE}}": esc(edition.get("source_line")),
        "{{DATE}}": esc(edition.get("slug") or edition.get("date")),
        "{{BODY_CLASS}}": body_class,
        "{{TABS}}": render_tabs(edition, sections, data.get("lead")),
        "{{NAV}}": render_nav(sections, ids, bool(data.get("sidebar")), bool(tabs)),
        "{{LEAD}}": render_lead(data.get("lead")),
        "{{SECTIONS}}": "\n".join(render_section(s, i) for s, i in zip(sections, ids)),
        "{{SIDEBAR}}": render_sidebar(data.get("sidebar") or {}),
        "{{FOOTER}}": esc(data.get("footer")),
    }

    page = TEMPLATE
    for placeholder, value in replacements.items():
        page = page.replace(placeholder, value)

    leftovers = [p for p in ("{{",) if p in page]
    if leftovers:
        print("warning: unresolved placeholders remain in output", file=sys.stderr)

    slug = edition.get("slug") or edition.get("date")
    if args.out:
        out = Path(args.out)
        dest = out if out.suffix.lower() == ".html" else out / f"{slug}.html"
        out_dir = dest.parent
    else:
        out_dir = ROOT / "editions"
        dest = out_dir / f"{slug}.html"
    out_dir.mkdir(parents=True, exist_ok=True)
    dest.write_text(page, encoding="utf-8")
    print(dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
