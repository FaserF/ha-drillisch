"""Unit tests for portal_proxy HTML URL rewriting."""

from __future__ import annotations

from custom_components.drillisch.portal_proxy import rewrite_html_paths


def test_rewrite_html_paths_rewrites_root_relative_urls() -> None:
    html = (
        b'<a href="/mytariff/overview">Tarif</a>'
        b'<img src="/assets/logo.png">'
        b'<form action="/public/search">'
        b'<a href="https://example.com/ext">Ext</a>'
        b'<script src="//cdn.example.com/lib.js"></script>'
    )
    out = rewrite_html_paths(html, "/api/drillisch/portal/abc123/tok999")
    assert b'href="/api/drillisch/portal/abc123/tok999/mytariff/overview"' in out
    assert b'src="/api/drillisch/portal/abc123/tok999/assets/logo.png"' in out
    assert b'action="/api/drillisch/portal/abc123/tok999/public/search"' in out
    assert b'href="https://example.com/ext"' in out
    assert b'src="//cdn.example.com/lib.js"' in out


def test_portal_proxy_validates_capability_token() -> None:
    from types import SimpleNamespace

    from custom_components.drillisch.portal_proxy import DrillischPortalProxyView

    hass = SimpleNamespace(data={"drillisch_portal_tokens": {"entry1": "secret-tok"}})
    view = DrillischPortalProxyView(hass)  # type: ignore[arg-type]
    assert view.requires_auth is False
    assert view._validate_token("entry1", "secret-tok") is True
    assert view._validate_token("entry1", "wrong-tok") is False
    assert view._validate_token("other", "secret-tok") is False


def test_rewrite_css_paths_rewrites_root_relative_urls() -> None:
    from custom_components.drillisch.portal_proxy import rewrite_css_paths

    css = b"body{background:url(/img/bg.png);src:url('/fonts/a.woff2');ext:url(https://cdn.example/x.png)}"
    out = rewrite_css_paths(css, "/api/drillisch/portal/e1/t1")
    assert b"url(/api/drillisch/portal/e1/t1/img/bg.png)" in out
    assert b"url('/api/drillisch/portal/e1/t1/fonts/a.woff2')" in out
    assert b"url(https://cdn.example/x.png)" in out
