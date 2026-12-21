"""Tests for semantic HTML -> Glass-Card portal_ast and WS privacy redaction."""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace

from custom_components.drillisch.portal_ast import html_to_portal_ast
from custom_components.drillisch.ws_api import (
    serialize_contract_public,
    serialize_contract_secrets,
)


def test_portal_ast_strips_scripts_and_secrets_and_extracts_sections() -> None:
    html = """
    <html><head><title>Servicewelt</title></head><body>
      <script>alert("xss")</script>
      <main>
        <div class="alert">Wichtiger Hinweis zu Ihrem Tarif</div>
        <input type="hidden" name="_csrf_token" value="secret-csrf">
        <input type="password" name="pw" value="hunter2">
        <h1>Mein Tarif</h1>
        <p>Aktive Datenoption: 25 GB Allnet Flat</p>
        <table><thead><tr><th>Position</th><th>Betrag</th></tr></thead>
          <tbody><tr><td>Grundgebühr</td><td>9,99 €</td></tr></tbody>
        </table>
      </main>
    </body></html>
    """
    ast = html_to_portal_ast(html, base_path="/mytariff/overview")
    assert ast["title"] == "Servicewelt"
    assert ast["alerts"] == ["Wichtiger Hinweis zu Ihrem Tarif"]
    assert len(ast["sections"]) == 1
    sec = ast["sections"][0]
    assert sec["title"] == "Mein Tarif"
    assert "Grundgebühr" in sec["tables"][0]["rows"][0]
    serialized = str(ast)
    assert "secret-csrf" not in serialized
    assert "hunter2" not in serialized
    assert "xss" not in serialized


def test_portal_ast_handles_empty_html() -> None:
    assert html_to_portal_ast("") == {
        "title": "",
        "alerts": [],
        "sections": [],
        "links": [],
        "has_forms": False,
    }


def test_serialize_contract_public_omits_sensitive_credentials() -> None:
    contract = SimpleNamespace(
        contract_id="c1",
        phone_number="+49170123456",
        customer_number="998877",
        tariff_name="Allnet 25 GB",
        status="Aktiv",
        network="1&1",
        billing_type="Postpaid",
        min_contract_term="24 Monate",
        notice_period="1 Monat",
        data_remaining_mb=15360.0,
        data_used_mb=10240.0,
        data_total_mb=25600.0,
        data_usage_percent=40.0,
        data_used_last_month_mb=12000.0,
        is_throttled=False,
        contract_start=date(2025, 1, 1),
        contract_end=date(2027, 1, 1),
        cancellation_date=None,
        cancellation_status=None,
        days_till_cancellation=None,
        billing_cycle_start=date(2026, 12, 1),
        billing_cycle_end=date(2026, 12, 31),
        billing_cycle_days_remaining=10,
        monthly_cost_eur=9.99,
        extra_costs_eur=0.0,
        last_period_extra_costs_eur=0.0,
        account_balance_eur=0.0,
        last_invoice_date=date(2026, 12, 2),
        last_invoice_pdf_path="/mytariff/invoice/pdf/1",
        sim_role="Hauptkarte",
        sim_type="eSIM",
        sim_number="8949000111",
        esim_status="Aktiv",
        pin1="1234",
        puk1="87654321",
        pin2="4321",
        puk2="11223344",
    )
    pub = serialize_contract_public("e1", "GMX", "gmx_freephone", contract)
    assert "pin1" not in pub
    assert "puk1" not in pub
    assert "pin2" not in pub
    assert "puk2" not in pub
    assert "customer_number" not in pub
    assert "sim_number" not in pub
    assert pub["has_invoice_pdf"] is True

    sec = serialize_contract_secrets(contract)
    assert sec["pin1"] == "1234"
    assert sec["puk1"] == "87654321"
    assert sec["customer_number"] == "998877"
