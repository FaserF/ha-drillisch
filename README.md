<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=03a9f4&height=200&section=header&text=ha-drillisch&fontSize=44&fontColor=ffffff&fontAlignY=40&desc=ha-drillisch%20repository.&descAlignY=68&descSize=18" alt="ha-drillisch Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# ha-drillisch

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-drillisch/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-drillisch/actions/workflows/ci.yml)
[![Downloads (Current release)](https://img.shields.io/github/downloads/FaserF/ha-drillisch/latest/drillisch.zip?label=Downloads%20(Current%20release)&style=flat-square)](https://github.com/FaserF/ha-drillisch/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-drillisch?style=flat-square)](https://github.com/FaserF/ha-drillisch/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-drillisch.svg?style=flat-square)](LICENSE)
[![Home Assistant Marketplace (fka HACS)](https://img.shields.io/badge/HA-Marketplace-blue.svg?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-drillisch&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=drillisch)
[![Documentation](https://img.shields.io/badge/docs-Astro_Starlight-blue.svg?style=flat-square)](https://faserf.github.io/ha-drillisch/)
<!-- ha-marketplace:exclude-end -->

ha-drillisch repository.

## 🧭 Quick Links

| | | | |
| :--- | :--- | :--- | :--- |
| [📖 Docs](https://faserf.github.io/ha-drillisch/) | [✨ Features](#-features) | [📦 Installation](#-installation) | [🐛 Issues](https://github.com/FaserF/ha-drillisch/issues) |
| [🏠 All HA Projects](https://fabiseitz.de/ha) | [🤝 Contributing](#-contributing) | [❤️ Support](#-support-this-project) | [📄 License](#-license) |
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Documentation & Guides

> Browse the interactive documentation UI at **[https://faserf.github.io/ha-drillisch/](https://faserf.github.io/ha-drillisch/)** — featuring full-text search, dark/light mode, configuration guides, and FAQ.

[🛡️ Security](https://faserf.github.io/ha-drillisch/security/)
<!-- readme:docs-end -->

<!-- readme:custom-start -->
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
<!-- readme:custom-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-drillisch** (or add `https://github.com/FaserF/ha-drillisch` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`drillisch`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://fabiseitz.de/ha](https://fabiseitz.de/ha)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://fabiseitz.de/sponsor.html](https://fabiseitz.de/sponsor.html)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤖 Autonomous Agent Commands

Interact with `faserf-hermes-agent[bot]` in issues and pull requests:

- `@faserf-hermes-agent review` — Request an on-demand automated code review.
- `@faserf-hermes-agent resolve` — Request autonomous investigation and bugfix PR generation.
- `@faserf-hermes-agent help` — Display supported commands and capabilities.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-drillisch/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
