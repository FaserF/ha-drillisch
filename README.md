# Drillisch Servicewelt for Home Assistant (`ha-drillisch`)

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-drillisch/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-drillisch/actions/workflows/ci.yml)
[![Linter](https://github.com/FaserF/ha-drillisch/actions/workflows/linter.yml/badge.svg)](https://github.com/FaserF/ha-drillisch/actions/workflows/linter.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
<!-- ha-marketplace:exclude-end -->

Universal Home Assistant custom integration for **all Drillisch Online GmbH "Servicewelt" mobile brands** (including GMX FreePhone, sim.de, winSIM, handyvertrag.de, PremiumSIM, and more).

Uses lightweight async `aiohttp` + `BeautifulSoup` parsing (**no headless browser**) and includes an **authenticated embedded Servicewelt sidebar panel** so you can view and manage your entire contract directly inside Home Assistant.

---

## Supported Providers

| Brand | Portal URL |
|---|---|
| **GMX FreePhone** | `https://service.freephone.gmx.net/` |
| **sim.de** | `https://service.sim.de/` |
| **handyvertrag.de** | `https://service.handyvertrag.de/` |
| **winSIM** | `https://service.winsim.de/` |
| **PremiumSIM** | `https://service.premiumsim.de/` |
| **smartmobil.de** | `https://service.smartmobil.de/` |
| **maXXim** | `https://service.maxxim.de/` |
| **sim24** | `https://service.sim24.de/` |
| **blacksim** | `https://service.blacksim.de/` |
| **cyberSIM** | `https://service.cybersim.de/` |
| **simplytel** | `https://service.simplytel.de/` |
| **yourfone** | `https://service.yourfone.de/` |
| **DeutschlandSIM** | `https://service.deutschlandsim.de/` |
| **Custom Servicewelt URL** | Any Drillisch white-label portal URL |

---

## Features

- **Full Embedded Servicewelt Web UI (Ingress-style Sidebar Panel)**
  - Token-protected reverse proxy (`/api/drillisch/portal/{entry_id}/{token}/...`) with HTML/CSS URL rewriting so navigation, forms, and invoice PDFs stay inside Home Assistant.
  - Configurable default start page in Options Flow (Start, Vertrag, Kostenkontrolle, Rechnungen, Services, Kundendaten).
  - **Live Piggyback Sync:** Any supported page you open in the embedded Web UI is passively parsed to update Home Assistant entities immediately (**zero extra HTTP requests**).
- **Dynamic "Visit" Button:** Native HA Device `configuration_url` links directly to your selected provider's `/start` portal.
- **MFA / TOTP Support:**
  - Leave the optional **Base32 Setup Key / Seed** blank to enter a 6-digit one-time code on step 2 (typing a 6-digit code into the seed field also works automatically).
  - Paste your long **Base32 setup key** (shown once during 2FA setup) to enable unattended code generation and automatic session renewal.
- **Anti-Ban & Resource-Friendly Tiered Polling:**
  - **Tier 1 (`/start`):** Default **every 24 hours** with ±15 min random jitter.
  - **Tier 2 (Costs, tariff details, last month usage, invoices, balance, SIM/PIN/PUK):** Separate configurable interval, default **once every 30 days** (monthly) with polite 2s pacing between subpages.
  - **Night Pause:** Automatically pauses background polls between `23:00–06:00` (enabled by default; toggleable via Options Flow or the `night_pause` switch).
  - **Exponential Backoff:** Automatically backs off (`15m → 30m → 60m → ... → 6h`) on HTTP `429` rate limits.
  - **Manual Refresh Cooldown:** 60-second cooldown on the Refresh button.
- **Smart Data Volume Scaling:** Automatically displays volumes in `GB` (`3 GB`, `2.6 GB`, `0.42 GB`) or `MB` (`42.5 MB`) with exact `value_mb`, `value_gb`, and `value_formatted` attributes.

---

## Entities

### Sensors

- `data_remaining`, `data_used`, `data_total`, `data_usage_percent` (from `/start`)
- `contract` (`TIMESTAMP` showing contract start; `contract_end`, `contract_status`, `cancellation_status`, `network`, `billing_type`, `min_contract_term`, `notice_period`, `last_period_extra_costs_eur` as attributes)
- `extra_costs` — Current period usage fees / **Nutzungsentgelte** (`EUR`, from `/mytariff/costControl`)
- `account_balance` — Customer account balance (`EUR`, from `/mytariff/account/balance`)
- `data_used_last_month` — Previous month data usage (smart `GB`/`MB`, from `/mytariff/invoice/showGprsDataUsage`)
- `last_invoice` — Latest invoice date (`DATE`, `last_invoice_pdf_path` attribute, from `/mytariff/invoice/showAll`)
- `sim_type` — Diagnostic SIM type (`eSIM` / physical, with `sim_role` and `esim_status` attributes)
- `pin1`, `puk1`, `pin2`, `puk2` — Diagnostic entities (**disabled by default**)

### Binary Sensors

- `is_throttled` (problem), `session_active` (diagnostic), `auto_2fa_enabled` (diagnostic), `night_pause_active` (diagnostic)

### Switches & Buttons

- `night_pause` switch (config entity, synced with Options Flow)
- `refresh` button (respects 60s anti-ban cooldown)

---

## Installation (HACS)

1. Open **HACS** → **Integrations** → Menu (⋮) → **Custom repositories**.
2. Add `https://github.com/FaserF/ha-drillisch` as category **Integration**.
3. Install **Drillisch Servicewelt** and restart Home Assistant.
4. Go to **Settings → Devices & Services → Add Integration → Drillisch Servicewelt**.

---

## Privacy & Diagnostics

- Credentials, TOTP secrets/codes, phone numbers, customer numbers, contract IDs, session cookies, CSRF tokens, proxy tokens, SIM numbers, invoice PDF paths, and PIN/PUK values are **redacted** in Home Assistant Diagnostics exports.
- Destructive portal actions (SIM lock, cancellation, bank/address changes) intentionally remain inside the embedded real Servicewelt Web UI.

---

## License

MIT — see [LICENSE](LICENSE).
