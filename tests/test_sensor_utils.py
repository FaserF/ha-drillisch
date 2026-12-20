"""Unit tests for sensor data volume formatting and device URL helpers."""

from __future__ import annotations

from custom_components.drillisch.sensor import (
    format_data_volume,
    format_data_volume_detailed,
)


def test_format_data_volume_whole_gb() -> None:
    value, unit = format_data_volume(3072.0)
    assert value == 3
    assert unit == "GB"


def test_format_data_volume_fractional_gb_over_1gb() -> None:
    value, unit = format_data_volume(2641.0)
    assert value == 2.6
    assert unit == "GB"


def test_format_data_volume_sub_1gb_over_100mb() -> None:
    value, unit = format_data_volume(431.0)
    assert value == 0.42
    assert unit == "GB"


def test_format_data_volume_under_100mb() -> None:
    value, unit = format_data_volume(42.56)
    assert value == 42.6
    assert unit == "MB"


def test_format_data_volume_detailed() -> None:
    assert format_data_volume_detailed(2641.0) == "2.58 GB (2641.0 MB)"
    assert format_data_volume_detailed(45.2) == "45.2 MB"


def test_build_scoped_attributes() -> None:
    from datetime import date

    from custom_components.drillisch.models import DrillischContract
    from custom_components.drillisch.sensor import build_scoped_attributes

    contract = DrillischContract(
        contract_id="cid123",
        tariff_name="Allnet Flat 3 GB",
        phone_number="01701234567",
        customer_number="D1234567",
        status="customer",
        network="1&1 5G Netz",
        data_used_mb=431.0,
        is_throttled=False,
        contract_start=date(2024, 12, 15),
        contract_end=date(2026, 12, 20),
        last_period_extra_costs_eur=1.5,
        last_invoice_pdf_path="/mytariff/invoice/showPDF/9",
        sim_role="Haupt-SIM",
        esim_status="Profil installiert",
    )

    data_attrs = build_scoped_attributes(
        "data_used", contract, lambda c: c.data_used_mb
    )
    assert data_attrs["value_mb"] == 431.0
    assert "last_invoice_pdf_path" not in data_attrs
    assert "sim_role" not in data_attrs

    contract_attrs = build_scoped_attributes("contract", contract)
    assert contract_attrs["contract_status"] == "customer"
    assert contract_attrs["network"] == "1&1 5G Netz"
    assert "value_mb" not in contract_attrs
    assert "last_invoice_pdf_path" not in contract_attrs

    invoice_attrs = build_scoped_attributes("last_invoice", contract)
    assert invoice_attrs == {
        "contract_id": "cid123",
        "last_invoice_pdf_path": "/mytariff/invoice/showPDF/9",
    }

    sim_attrs = build_scoped_attributes("sim_type", contract)
    assert sim_attrs == {
        "contract_id": "cid123",
        "sim_role": "Haupt-SIM",
        "esim_status": "Profil installiert",
    }
