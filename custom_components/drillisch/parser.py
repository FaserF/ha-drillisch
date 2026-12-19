"""HTML & JSON parsers for Drillisch Servicewelt (verified against live captures)."""

from __future__ import annotations

import hashlib
import re
from datetime import date

from bs4 import BeautifulSoup

from .exceptions import DrillischParseError
from .models import DrillischContract

_DATA_AMOUNT_RE = re.compile(
    r"(?P<value>\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:[.,]\d+)?)\s*(?P<unit>TB|GB|MB|KB)\b",
    re.IGNORECASE,
)
_EUR_AMOUNT_RE = re.compile(
    r"(?P<sign>-?)\s*(?P<value>\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)\s*(?:€|EUR\b)",
    re.IGNORECASE,
)
_GERMAN_DATE_RE = re.compile(r"\b(?P<day>\d{2})\.(?P<month>\d{2})\.(?P<year>\d{4})\b")
_ISO_DATE_RE = re.compile(r"\b(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})\b")
_TO_WIDTH_RE = re.compile(r"--to-width:\s*(?P<pct>\d+(?:\.\d+)?)%")
_DIGITAL_DATA_KV_RE = re.compile(r'"(?P<key>[a-zA-Z0-9_.]+)"\s*:\s*"(?P<val>[^"]*)"')


def parse_german_number(raw: str) -> float | None:
    """Parse a German localized decimal string (e.g. '1.234,56') into a float."""
    cleaned = raw.strip()
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_data_size_mb(text: str) -> float | None:
    """Parse localized data size (e.g. '431,00 MB', '3,00 GB') into binary MB (MiB)."""
    match = _DATA_AMOUNT_RE.search(text)
    if match is None:
        return None
    value = parse_german_number(match.group("value"))
    if value is None:
        return None
    unit = match.group("unit").upper()
    if unit == "KB":
        return round(value / 1024.0, 2)
    if unit == "MB":
        return round(value, 2)
    if unit == "GB":
        return round(value * 1024.0, 2)
    if unit == "TB":
        return round(value * 1024.0 * 1024.0, 2)
    return None


def parse_eur_amount(text: str) -> float | None:
    """Parse a localized Euro string (e.g. '9,99 €') into a float."""
    match = _EUR_AMOUNT_RE.search(text)
    if match is None:
        return None
    value = parse_german_number(match.group("value"))
    if value is None:
        return None
    if match.group("sign") == "-":
        value = -value
    return round(value, 2)


def parse_date(text: str) -> date | None:
    """Parse an ISO (YYYY-MM-DD) or German (DD.MM.YYYY) date string."""
    cleaned = text.strip()
    if not cleaned:
        return None
    iso_match = _ISO_DATE_RE.search(cleaned)
    if iso_match:
        return date(
            int(iso_match.group("year")),
            int(iso_match.group("month")),
            int(iso_match.group("day")),
        )
    de_match = _GERMAN_DATE_RE.search(cleaned)
    if de_match:
        return date(
            int(de_match.group("year")),
            int(de_match.group("month")),
            int(de_match.group("day")),
        )
    return None


def parse_login_form(html: str) -> tuple[str, dict[str, str]]:
    """Extract the Symfony login form action URL and hidden fields from GET /."""
    soup = BeautifulSoup(html, "html.parser")
    form = soup.find("form", id="loginAction")
    if form is None:
        raise DrillischParseError("Could not find login form (#loginAction)")

    action = str(form.get("action") or "/public/login_check")
    fields: dict[str, str] = {}
    for inp in form.find_all("input"):
        name = inp.get("name")
        if name:
            fields[str(name)] = str(inp.get("value") or "")

    if "UserLoginType[_token]" not in fields:
        raise DrillischParseError(
            "Missing CSRF token (UserLoginType[_token]) in login form"
        )
    return action, fields


def parse_2fa_form(html: str) -> tuple[str, dict[str, str]]:
    """Extract the 2FA form action URL and hidden fields from GET/POST /login/2fa."""
    soup = BeautifulSoup(html, "html.parser")
    form = soup.find("form", id="loginAction")
    if form is None:
        raise DrillischParseError("Could not find 2FA form (#loginAction)")

    action = str(form.get("action") or "/login/2fa_check")
    fields: dict[str, str] = {}
    for inp in form.find_all("input"):
        name = inp.get("name")
        if name:
            fields[str(name)] = str(inp.get("value") or "")

    if "_csrf_token" not in fields:
        raise DrillischParseError("Missing CSRF token (_csrf_token) in 2FA form")
    return action, fields


def is_login_page(html: str) -> bool:
    """Return True if the HTML contains the Servicewelt login form."""
    return "UserLoginType[password]" in html and 'id="loginAction"' in html


def is_2fa_page(html: str) -> bool:
    """Return True if the HTML contains the Servicewelt 2FA/TOTP challenge form."""
    return 'name="totpCode"' in html and "_csrf_token" in html


def parse_digital_data(html: str) -> dict[str, str]:
    """Extract string key-value pairs from the inline var digitalData = {...} block."""
    marker = html.find("var digitalData")
    if marker == -1:
        return {}
    brace_start = html.find("{", marker)
    brace_end = html.find("}", brace_start)
    if brace_start == -1 or brace_end == -1:
        return {}
    block = html[brace_start : brace_end + 1]
    return {
        match.group("key"): match.group("val")
        for match in _DIGITAL_DATA_KV_RE.finditer(block)
    }


def extract_alert_message(html: str) -> str | None:
    """Extract any visible alert or error text from a login/2FA response."""
    soup = BeautifulSoup(html, "html.parser")
    for el in soup.select(".alert, .error, .notification, .c-notification"):
        text = " ".join(el.get_text(" ", strip=True).split())
        if text:
            return text[:200]
    return None


def parse_start_page(html: str) -> dict[str, DrillischContract]:
    """Parse authenticated /start HTML into a dict of contract_id -> DrillischContract."""
    if is_login_page(html):
        raise DrillischParseError(
            "Received login page instead of authenticated /start page"
        )

    soup = BeautifulSoup(html, "html.parser")
    fast_bar = soup.select_one(".e-fast_bar")
    if fast_bar is None:
        raise DrillischParseError(
            "Could not find fast bar (.e-fast_bar) on /start page"
        )

    tariff_name: str | None = None
    phone_number: str | None = None
    control = fast_bar.select_one(".e-fast_bar-content-user-tarif .form-control")
    if control is not None:
        tariff_el = control.select_one(".l-txt-small")
        if tariff_el is not None:
            tariff_name = " ".join(tariff_el.get_text(" ", strip=True).split()) or None
        phone_el = control.select_one(".l-txt.font-weight-bold")
        if phone_el is not None:
            phone_number = " ".join(phone_el.get_text(" ", strip=True).split()) or None

    data_used_mb: float | None = None
    data_total_mb: float | None = None
    data_remaining_mb: float | None = None
    data_usage_percent: float | None = None
    is_throttled: bool | None = None

    info = fast_bar.select_one(".e-data_usage_graph-info-numbers")
    if info is not None:
        used_el = info.select_one(".l-h4.font-weight-bold")
        if used_el is not None:
            data_used_mb = parse_data_size_mb(used_el.get_text(" ", strip=True))
        total_el = info.select_one("span.l-txt-small")
        if total_el is not None:
            data_total_mb = parse_data_size_mb(total_el.get_text(" ", strip=True))

    beam = fast_bar.select_one(".e-data_usage_meter-used_data--beam")
    if beam is not None:
        style = str(beam.get("style") or "")
        pct_match = _TO_WIDTH_RE.search(style)
        if pct_match is not None:
            data_usage_percent = round(float(pct_match.group("pct")), 2)

    if data_used_mb is not None and data_total_mb is not None and data_total_mb > 0:
        data_remaining_mb = round(max(data_total_mb - data_used_mb, 0.0), 2)
        if data_usage_percent is None:
            data_usage_percent = round(
                min((data_used_mb / data_total_mb) * 100.0, 100.0), 2
            )
        is_throttled = data_used_mb >= data_total_mb

    digital_data = parse_digital_data(html)
    chash = digital_data.get("customer.chash", "").strip()
    if chash:
        contract_id = chash[:16]
    elif phone_number:
        contract_id = hashlib.sha256(phone_number.encode("utf-8")).hexdigest()[:16]
    else:
        raise DrillischParseError(
            "Could not determine stable contract_id on /start page"
        )

    days_till_raw = digital_data.get("customer.daysTillCancellation", "").strip()
    days_till_cancellation: int | None = None
    if days_till_raw.isdigit():
        days_till_cancellation = int(days_till_raw)

    contract = DrillischContract(
        contract_id=contract_id,
        phone_number=phone_number,
        tariff_name=tariff_name,
        status=digital_data.get("customer.status") or None,
        data_remaining_mb=data_remaining_mb,
        data_used_mb=data_used_mb,
        data_total_mb=data_total_mb,
        data_usage_percent=data_usage_percent,
        is_throttled=is_throttled,
        contract_start=parse_date(digital_data.get("customer.contractStart", "")),
        contract_end=parse_date(digital_data.get("customer.contractEnd", "")),
        cancellation_date=parse_date(digital_data.get("customer.cancellationDate", "")),
        cancellation_status=digital_data.get("customer.cancellationStatus") or None,
        days_till_cancellation=days_till_cancellation,
    )
    return {contract.contract_id: contract}


def _extract_div_rows(html: str) -> list[list[str]]:
    """Extract normalized text cells from Drillisch bootstrap-like <div class='row'> blocks."""
    soup = BeautifulSoup(html, "html.parser")
    rows: list[list[str]] = []
    for row in soup.select("div.row"):
        cols = [
            " ".join(col.get_text(" ", strip=True).split())
            for col in row.find_all("div", recursive=False)
        ]
        if len(cols) >= 2:
            rows.append(cols)
    return rows


def parse_cost_control_page(html: str) -> dict[str, float]:
    """Parse /mytariff/costControl for current & previous period usage costs (Brutto EUR)."""
    result: dict[str, float] = {}
    extra_values: list[float] = []
    for cols in _extract_div_rows(html):
        label = cols[0].lower()
        if "nutzungsentgelte gesamt" in label and len(cols) >= 4:
            brutto = parse_eur_amount(cols[3])
            if brutto is not None:
                extra_values.append(brutto)
    if extra_values:
        result["extra_costs_eur"] = extra_values[0]
    if len(extra_values) >= 2:
        result["last_period_extra_costs_eur"] = extra_values[1]
    return result


def parse_tariff_info_page(html: str) -> dict[str, str]:
    """Parse /mytariff/tariff/showTariffInfo for verified tariff metadata."""
    mapping = {
        "mobilfunknetz": "network",
        "kundennummer": "customer_number",
        "abrechnungsart": "billing_type",
        "mindestvertragslaufzeit": "min_contract_term",
        "kündigungsfrist": "notice_period",
    }
    result: dict[str, str] = {}
    for cols in _extract_div_rows(html):
        key = mapping.get(cols[0].lower().rstrip(":"))
        if key and cols[1]:
            result[key] = cols[1]
    return result


def parse_data_usage_page(html: str) -> dict[str, float]:
    """Parse /mytariff/invoice/showGprsDataUsage for previous month data usage."""
    soup = BeautifulSoup(html, "html.parser")
    blocks = soup.select(".e-data_usage_graph-info-numbers")
    result: dict[str, float] = {}
    if len(blocks) >= 2:
        last_month_mb = parse_data_size_mb(blocks[1].get_text(" ", strip=True))
        if last_month_mb is not None:
            result["data_used_last_month_mb"] = last_month_mb
    return result


def parse_invoices_page(html: str) -> dict[str, date | str]:
    """Parse /mytariff/invoice/showAll for latest invoice date and PDF path."""
    soup = BeautifulSoup(html, "html.parser")
    result: dict[str, date | str] = {}
    for a in soup.find_all("a", href=True):
        href = str(a["href"])
        if href.startswith("/mytariff/invoice/showPDF/"):
            result["last_invoice_pdf_path"] = href
            break
    date_match = re.search(r"Rechnung vom\s+(\d{2}\.\d{2}\.\d{4})", html)
    if date_match:
        parsed_date = parse_date(date_match.group(1))
        if parsed_date is not None:
            result["last_invoice_date"] = parsed_date
    return result


def parse_account_balance_page(html: str) -> dict[str, float]:
    """Parse /mytariff/account/balance for current customer account balance."""
    if "ausgeglichen" in html.lower():
        return {"account_balance_eur": 0.0}
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main, #content, .l-content, .content") or soup.body
    if main is None:
        return {}
    amount = parse_eur_amount(main.get_text(" ", strip=True))
    if amount is not None:
        return {"account_balance_eur": amount}
    return {}


def parse_pin_puk_page(html: str) -> dict[str, str]:
    """Parse /myData/showPinPuk for SIM metadata and PIN/PUK diagnostic values."""
    result: dict[str, str] = {}
    for cols in _extract_div_rows(html):
        label = cols[0].lower()
        val = cols[1].strip()
        if not val:
            continue
        if label.startswith("sim:"):
            result["sim_role"] = val
        elif label.startswith("sim-typ:"):
            result["sim_type"] = val
        elif label.startswith("sim-nummer:"):
            result["sim_number"] = val
        elif label.startswith("esim-status:"):
            result["esim_status"] = val
        elif label.startswith("pin1:"):
            result["pin1"] = val
        elif label.startswith("puk1"):
            result["puk1"] = val
        elif label.startswith("pin2:"):
            result["pin2"] = val
        elif label.startswith("puk2"):
            result["puk2"] = val
    return result


def merge_contract_details(
    contract: DrillischContract, details: dict[str, object]
) -> None:
    """Apply parsed subpage fields onto an existing DrillischContract instance."""
    for field_name, value in details.items():
        if value is not None and hasattr(contract, field_name):
            setattr(contract, field_name, value)
