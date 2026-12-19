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
    out = rewrite_html_paths(html, "/api/drillisch/portal/abc123")
    assert b'href="/api/drillisch/portal/abc123/mytariff/overview"' in out
    assert b'src="/api/drillisch/portal/abc123/assets/logo.png"' in out
    assert b'action="/api/drillisch/portal/abc123/public/search"' in out
    assert b'href="https://example.com/ext"' in out
    assert b'src="//cdn.example.com/lib.js"' in out
