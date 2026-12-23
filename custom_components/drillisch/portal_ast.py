"""Semantic HTML -> Glass-Card AST adapter (delegates to centralized faserf_ha_templates)."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

try:
    from faserf_ha_templates.portal_ast import (
        html_to_portal_ast as _shared_html_to_portal_ast,
    )
except ImportError:
    _shared_html_to_portal_ast = None  # type: ignore[assignment]

_WS_RE = re.compile(r"\s+")
_DROP_TAGS = (
    "script",
    "style",
    "noscript",
    "iframe",
    "svg",
    "canvas",
    "header",
    "footer",
    "nav",
)
_ALERT_CLASS_RE = re.compile(
    r"(alert|notice|warn|error|danger|info|success|banner|toast)", re.I
)


def _clean_text(node: Tag | str | None, limit: int = 240) -> str:
    raw = node.get_text(" ", strip=True) if isinstance(node, Tag) else str(node or "")
    text = _WS_RE.sub(" ", raw).strip()
    return text[: limit - 1].rstrip() + "…" if len(text) > limit else text


def _normalize_href(href: str, base_path: str = "/") -> str:
    raw = (href or "").strip()
    if not raw or raw.startswith(("#", "javascript:", "data:", "vbscript:")):
        return ""
    if raw.startswith(("http://", "https://", "mailto:", "tel:")):
        return raw
    return urljoin(base_path if base_path.startswith("/") else f"/{base_path}", raw)


def _extract_table(table: Tag) -> dict[str, Any] | None:
    headers = [_clean_text(th, 80) for th in table.select("thead th")]
    rows: list[list[str]] = []
    for tr in table.select("tbody tr") or table.select("tr"):
        cells = [
            _clean_text(c, 160) for c in tr.find_all(["td", "th"], recursive=False)
        ]
        if not cells or all(not c for c in cells):
            continue
        if not headers and tr.find_all("th", recursive=False):
            headers = cells
            continue
        rows.append(cells)
        if len(rows) >= 40:
            break
    return {"headers": headers[:10], "rows": [r[:10] for r in rows]} if rows else None


def html_to_portal_ast(
    html: str,
    *,
    base_path: str = "/",
    max_sections: int = 12,
) -> dict[str, Any]:
    """Convert raw Servicewelt HTML into sanitized Modern UI card sections."""
    if _shared_html_to_portal_ast is not None:
        return _shared_html_to_portal_ast(
            html, base_path=base_path, max_sections=max_sections
        )

    if not html or not html.strip():
        return {
            "title": "",
            "alerts": [],
            "sections": [],
            "links": [],
            "has_forms": False,
        }

    soup = BeautifulSoup(html, "html.parser")
    page_title = _clean_text(soup.title, 120) if soup.title else ""
    for tag in soup.find_all(_DROP_TAGS):
        tag.decompose()
    for hidden in soup.select("input[type=hidden], input[type=password]"):
        hidden.decompose()

    root: Tag = soup.find("main") or soup.find("article") or soup.body or soup
    alerts = [
        t
        for el in root.find_all(class_=_ALERT_CLASS_RE, limit=6)
        if len(t := _clean_text(el, 220)) >= 8
    ]
    sections: list[dict[str, Any]] = []
    for h in root.find_all(["h1", "h2", "h3"], limit=max_sections):
        title = _clean_text(h, 100)
        if not title:
            continue
        items: list[str] = []
        tables: list[dict[str, Any]] = []
        sib = h.find_next_sibling()
        for _ in range(8):
            if sib is None:
                break
            if isinstance(sib, Tag):
                if sib.name in ("h1", "h2", "h3"):
                    break
                if sib.name == "table" and (tbl_data := _extract_table(sib)):
                    tables.append(tbl_data)
                elif sib.name in ("p", "li", "div"):
                    txt = _clean_text(sib, 220)
                    if len(txt) >= 8 and txt not in items:
                        items.append(txt)
            sib = sib.find_next_sibling()
        if items or tables:
            sections.append(
                {
                    "title": title,
                    "kv": [],
                    "items": items[:10],
                    "tables": tables[:2],
                    "links": [],
                }
            )

    if not sections:
        tables = [
            tbl_data2
            for tbl in root.find_all("table", limit=3)
            if (tbl_data2 := _extract_table(tbl))
        ]
        items = [
            t for p in root.find_all("p", limit=8) if len(t := _clean_text(p, 220)) >= 8
        ]
        if tables or items:
            sections.append(
                {
                    "title": page_title or "Overview",
                    "kv": [],
                    "items": items,
                    "tables": tables,
                    "links": [],
                }
            )

    links = [
        {"label": lbl, "href": href}
        for a in root.find_all("a", href=True, limit=16)
        if (href := _normalize_href(str(a["href"]), base_path))
        and (lbl := _clean_text(a, 60))
    ]
    return {
        "title": page_title,
        "alerts": alerts[:5],
        "sections": sections,
        "links": links[:12],
        "has_forms": bool(root.find("form")),
    }
