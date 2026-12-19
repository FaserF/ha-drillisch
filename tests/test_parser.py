"""Unit tests for Drillisch Servicewelt HTML & German locale parsers."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from custom_components.drillisch.exceptions import DrillischParseError
from custom_components.drillisch.parser import (
    is_2fa_page,
    is_login_page,
    parse_2fa_form,
    parse_data_size_mb,
    parse_date,
    parse_eur_amount,
    parse_german_number,
    parse_login_form,
    parse_start_page,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_parse_german_number() -> None:
    assert parse_german_number("431,00") == 431.0
    assert parse_german_number("1.234,56") == 1234.56
    assert parse_german_number("3.0") == 3.0
    assert parse_german_number("") is None


def test_parse_data_size_mb() -> None:
    assert parse_data_size_mb("431,00 MB") == 431.0
    assert parse_data_size_mb("von 3,00 GB verbraucht") == 3072.0
    assert parse_data_size_mb("512 KB") == 0.5
    assert parse_data_size_mb("1 TB") == 1048576.0
    assert parse_data_size_mb("no unit here") is None


def test_parse_eur_amount() -> None:
    assert parse_eur_amount("9,99 €") == 9.99
    assert parse_eur_amount("1.234,50 EUR") == 1234.5
    assert parse_eur_amount("-2,50 €") == -2.5
    assert parse_eur_amount("free") is None


def test_parse_date() -> None:
    assert parse_date("2024-12-15") == date(2024, 12, 15)
    assert parse_date("20.12.2026") == date(2026, 12, 20)
    assert parse_date("") is None


def test_parse_login_form() -> None:
    html = (FIXTURES / "login_sanitized.html").read_text(encoding="utf-8")
    assert is_login_page(html) is True
    action, fields = parse_login_form(html)
    assert action == "/public/login_check"
    assert fields["UserLoginType[_token]"] == "redacted_csrf_token"
    assert fields["_SID"] == "redacted_sid"


def test_parse_2fa_form() -> None:
    html = (FIXTURES / "two_fa_sanitized.html").read_text(encoding="utf-8")
    assert is_2fa_page(html) is True
    action, fields = parse_2fa_form(html)
    assert action == "/login/2fa_check"
    assert fields["_csrf_token"] == "redacted_csrf_token"
    assert "totpCode" in fields


def test_parse_start_page_real_sanitized_fixture() -> None:
    html = (FIXTURES / "start_sanitized.html").read_text(encoding="utf-8")
    contracts = parse_start_page(html)
    assert len(contracts) == 1
    contract = next(iter(contracts.values()))
    assert contract.contract_id == "abcdef0123456789"
    assert contract.tariff_name == "Allnet Flat 3 GB"
    assert contract.phone_number == "01701234567"
    assert contract.status == "customer"
    assert contract.data_used_mb == 431.0
    assert contract.data_total_mb == 3072.0
    assert contract.data_remaining_mb == 2641.0
    assert contract.data_usage_percent == 14.02
    assert contract.is_throttled is False
    assert contract.contract_start == date(2024, 12, 15)
    assert contract.contract_end == date(2026, 12, 20)
    assert contract.cancellation_status == "customerterminationok"


def test_parse_start_page_raises_on_login_html() -> None:
    html = (FIXTURES / "login_sanitized.html").read_text(encoding="utf-8")
    with pytest.raises(DrillischParseError, match="login page"):
        parse_start_page(html)


def test_parse_start_page_raises_on_unexpected_html() -> None:
    with pytest.raises(DrillischParseError, match="fast bar"):
        parse_start_page("<html><body><h1>Changed layout</h1></body></html>")


def test_parse_cost_control_page() -> None:
    from custom_components.drillisch.parser import parse_cost_control_page

    html = (
        '<div class="row"><div>Nutzungsentgelte Gesamt:</div>'
        "<div>0,00 €</div><div>0,00 €</div><div>1,25 €</div></div>"
        '<div class="row"><div>Nutzungsentgelte Gesamt:</div>'
        "<div>0,00 €</div><div>0,00 €</div><div>3,50 €</div></div>"
    )
    assert parse_cost_control_page(html) == {
        "extra_costs_eur": 1.25,
        "last_period_extra_costs_eur": 3.5,
    }


def test_parse_tariff_info_page() -> None:
    from custom_components.drillisch.parser import parse_tariff_info_page

    html = (
        '<div class="row"><div>Mobilfunknetz</div><div>1&amp;1 5G Netz</div></div>'
        '<div class="row"><div>Abrechnungsart</div><div>Postpaid - Monatliche Rechnung</div></div>'
        '<div class="row"><div>Mindestvertragslaufzeit</div><div>keine</div></div>'
        '<div class="row"><div>Kündigungsfrist</div><div>7 Tage</div></div>'
        '<div class="row"><div>Kundennummer</div><div>D0000000</div></div>'
    )
    assert parse_tariff_info_page(html) == {
        "network": "1&1 5G Netz",
        "billing_type": "Postpaid - Monatliche Rechnung",
        "min_contract_term": "keine",
        "notice_period": "7 Tage",
        "customer_number": "D0000000",
    }


def test_parse_data_usage_page() -> None:
    from custom_components.drillisch.parser import parse_data_usage_page

    html = (
        '<div class="e-data_usage_graph-info-numbers">431,01 MB von 3,00 GB</div>'
        '<div class="e-data_usage_graph-info-numbers">2,65 GB von 3,00 GB</div>'
    )
    assert parse_data_usage_page(html) == {"data_used_last_month_mb": 2713.6}


def test_parse_invoices_page() -> None:
    from custom_components.drillisch.parser import parse_invoices_page

    html = (
        "<div>Rechnung vom 31.12.2024</div>"
        '<a href="/mytariff/invoice/showPDF/999999">Rechnung</a>'
    )
    assert parse_invoices_page(html) == {
        "last_invoice_date": date(2024, 12, 31),
        "last_invoice_pdf_path": "/mytariff/invoice/showPDF/999999",
    }


def test_parse_account_balance_page() -> None:
    from custom_components.drillisch.parser import parse_account_balance_page

    assert parse_account_balance_page("<p>Ihr Kundenkonto ist ausgeglichen.</p>") == {
        "account_balance_eur": 0.0
    }
    assert parse_account_balance_page("<main><p>Offen: 12,34 €</p></main>") == {
        "account_balance_eur": 12.34
    }


def test_parse_pin_puk_page() -> None:
    from custom_components.drillisch.parser import parse_pin_puk_page

    html = (
        '<div class="row"><div>SIM:</div><div>Haupt-SIM</div></div>'
        '<div class="row"><div>SIM-Typ:</div><div>eSIM</div></div>'
        '<div class="row"><div>eSIM-Status:</div><div>Profil installiert</div></div>'
        '<div class="row"><div>PIN1:</div><div>1234</div></div>'
        '<div class="row"><div>PUK1 (SuperPIN1):</div><div>12345678</div></div>'
    )
    assert parse_pin_puk_page(html) == {
        "sim_role": "Haupt-SIM",
        "sim_type": "eSIM",
        "esim_status": "Profil installiert",
        "pin1": "1234",
        "puk1": "12345678",
    }
