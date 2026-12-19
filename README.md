# Drillisch Servicewelt (for Home Assistant)

<!-- ha-marketplace:exclude-start -->
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-drillisch?style=for-the-badge)](https://github.com/FaserF/ha-drillisch/releases)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)
[![License](https://img.shields.io/github/license/FaserF/ha-drillisch?style=for-the-badge)](LICENSE)
<!-- ha-marketplace:exclude-end -->

Async Home Assistant custom integration for **GMX FreePhone** and all **Drillisch Online GmbH Servicewelt** mobile brands. Built purely on `aiohttp` + `BeautifulSoup` (no headless browser required), with native **2FA / TOTP** support and an optional authenticated **Servicewelt sidebar panel** (Ingress-style reverse proxy).

## Supported Providers

All Drillisch Online GmbH white-label portals share the identical `service.*` Symfony Servicewelt architecture (verified live):

| Brand | Servicewelt URL | Status |
|---|---|---|
| **GMX FreePhone** | `https://service.freephone.gmx.net/` | Verified (live + 2FA) |
| **sim.de** | `https://service.sim.de/` | Verified (login form) |
| **handyvertrag.de** | `https://service.handyvertrag.de/` | Verified (login form) |
| **winSIM** | `https://service.winsim.de/` | Verified (login form) |
| **PremiumSIM** | `https://service.premiumsim.de/` | Verified (login form) |
| **smartmobil.de** | `https://service.smartmobil.de/` | Verified (login form) |
| **maXXim** | `https://service.maxxim.de/` | Verified (login form) |
| **sim24** | `https://service.sim24.de/` | Verified (login form) |
| **blacksim** | `https://service.blacksim.de/` | Verified (login form) |
| **cyberSIM** | `https://service.cybersim.de/` | Verified (login form) |
| **simplytel** | `https://service.simplytel.de/` | Verified (login form) |
| **yourfone** | `https://service.yourfone.de/` | Verified (login form) |
| **DeutschlandSIM** | `https://service.deutschlandsim.de/` | Verified (login form) |
| **Custom** | Any Drillisch Servicewelt URL | Supported via Config Flow |

## Features

- **Data volume & usage sensors**: remaining (MB), used (MB), total allowance (MB), usage percentage (%) — binary 1024 MB/GB matching Servicewelt.
- **Contract metadata sensors & attributes**: contract start date, contract end date, customer/contract status, throttling flag, cancellation status, tariff name, phone number.
- **Manual refresh button** (`button.refresh`) for on-demand updates.
- **Full 2FA / TOTP MFA support**:
  - Optional Base32 `totp_secret` for unattended automatic re-login (pure stdlib RFC 6238, zero extra dependencies).
  - Interactive 2FA step in Config Flow and Reauth (6-digit TOTP code or 8-char backup code).
- **Optional embedded Servicewelt panel** ("App as Ingress"): toggle in integration options to open the logged-in Servicewelt inside Home Assistant's sidebar via an authenticated reverse proxy (`requires_auth = True`).
- **Home Assistant 2026.12+ best practices**: `UpdateFailedUnreachable`, `ISSUE_KEYS_TO_REDACT`, `entry.runtime_data`, `reauth` + `reconfigure` + `OptionsFlow`, strict diagnostics PII redaction.

<!-- ha-marketplace:exclude-start -->
## Installation (HACS)

1. Open HACS in Home Assistant → **Integrations** → **⋮** → **Custom repositories**.
2. Add `https://github.com/FaserF/ha-drillisch` with category **Integration**.
3. Install **Drillisch Servicewelt** and restart Home Assistant.
4. Go to **Settings** → **Devices & Services** → **Add Integration** → **Drillisch Servicewelt**.

## Minimum Requirements

- Home Assistant **2026.12.0** or newer.
<!-- ha-marketplace:exclude-end -->

## Privacy & Security

- Credentials, TOTP secrets, cookies, phone numbers, and contract hashes are strictly redacted in `diagnostics.py`.
- Default polling interval is **3 hours** to avoid Drillisch rate limits.
