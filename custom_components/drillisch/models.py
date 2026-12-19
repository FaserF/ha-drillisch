"""Typed data models for Drillisch Servicewelt accounts and contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(slots=True)
class DrillischContract:
    """Normalized representation of a single Drillisch mobile contract / SIM."""

    contract_id: str
    phone_number: str | None = None
    customer_number: str | None = None
    tariff_name: str | None = None
    status: str | None = None
    network: str | None = None
    billing_type: str | None = None
    min_contract_term: str | None = None
    notice_period: str | None = None
    data_remaining_mb: float | None = None
    data_used_mb: float | None = None
    data_total_mb: float | None = None
    data_usage_percent: float | None = None
    data_used_last_month_mb: float | None = None
    is_throttled: bool | None = None
    contract_start: date | None = None
    contract_end: date | None = None
    cancellation_date: date | None = None
    cancellation_status: str | None = None
    days_till_cancellation: int | None = None
    billing_cycle_start: date | None = None
    billing_cycle_end: date | None = None
    billing_cycle_days_remaining: int | None = None
    monthly_cost_eur: float | None = None
    extra_costs_eur: float | None = None
    last_period_extra_costs_eur: float | None = None
    account_balance_eur: float | None = None
    last_invoice_date: date | None = None
    last_invoice_pdf_path: str | None = None
    sim_role: str | None = None
    sim_type: str | None = None
    sim_number: str | None = None
    esim_status: str | None = None
    pin1: str | None = None
    puk1: str | None = None
    pin2: str | None = None
    puk2: str | None = None


@dataclass(slots=True)
class DrillischAccount:
    """Container for all contracts retrieved from a Servicewelt account."""

    brand_slug: str
    base_url: str
    contracts: dict[str, DrillischContract] = field(default_factory=dict)
