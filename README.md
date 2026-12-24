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
## 📖 Website, Live Demo & Documentation

> Explore the website & interactive documentation at **[https://faserf.github.io/ha-drillisch/](https://faserf.github.io/ha-drillisch/)** — featuring full-text search, dark/light mode, configuration guides, and FAQ.

[🛡️ Security](https://faserf.github.io/ha-drillisch/security/)
<!-- readme:docs-end -->

<!-- readme:auto-start -->

## 🏗️ Architecture Overview

ha-drillisch repository. (`v0.1.0`)

- **Type:** `ha-integration`
- **Repository:** `https://github.com/FaserF/ha-drillisch`
- **HA Domain:** `drillisch` (`cloud_polling`)

## 📋 Prerequisites

- Home Assistant `2025.1.0+`
- HACS / Home Assistant Marketplace (recommended) or manual copy

## 🚀 Quickstart

1. Install via **Home Assistant Marketplace (fka HACS)** or copy `custom_components/drillisch` into your HA `/config/custom_components/`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & Services → Add Integration** and select **Drillisch Servicewelt**.

## ⚙️ Configuration

| Key | Scope | Type | Description |
| :--- | :--- | :--- | :--- |
| `brand` | `config:user, config:reconfigure` | `string/auto` | Brand / Provider |
| `base_url` | `config:user, config:reconfigure` | `string/auto` | Custom Servicewelt URL (only for 'Custom') |
| `username` | `config:user, config:reconfigure` | `string/auto` | Username / Phone number |
| `password` | `config:user, config:reauth_confirm, config:reconfigure` | `string/auto` | Password |
| `totp_secret` | `config:user, config:reauth_confirm, config:reconfigure` | `string/auto` | 2FA Setup Key / Seed (Base32, NOT the 6-digit code — optional) |
| `totp_code` | `config:2fa` | `string/auto` | 6-digit TOTP code |
| `backup_code` | `config:2fa` | `string/auto` | Backup code (optional) |
| `privacy_accepted` | `config:privacy` | `string/auto` | I understand and accept this data processing |
| `sentinel_issues_opt_in` | `config:privacy` | `string/auto` | Optional: Share redacted error & diagnostic reports via HA Sentinel |
| `sentinel_analytics_opt_in` | `config:privacy` | `string/auto` | Optional: Share anonymous usage counters via HA Sentinel |
| `scan_interval_hours` | `options:init` | `option` | Polling interval (hours, default 24h with ±15m anti-ban jitter) |
| `enable_extended_poll` | `options:init` | `option` | Enable separate monthly poll for rarely changing data (invoices, tariff details, options) |
| `extended_poll_days` | `options:init` | `option` | Interval for rarely changing data (days, default 30d) |
| `night_pause` | `options:init` | `option` | Pause automatic updates overnight (23:00–06:00, anti-ban protection) |
| `enable_portal_panel` | `options:init` | `option` | Show embedded Servicewelt sidebar panel (Ingress-style) |
| `default_panel_path` | `options:init` | `option` | Default start page in embedded Servicewelt panel |

## 🔗 Automatic FaserF Ecosystem Connectors

| Connector | Protocol | Integration |
| :--- | :--- | :--- |
| **Home Assistant Supervisor / Core** | `native` | Standardized `faserf-ha-templates` / `faserf-addon-sdk` lifecycle & repairs |

## 🛠️ Troubleshooting

- `cannot_connect`: Failed to connect to the Servicewelt portal.
- `invalid_2fa_code`: Invalid two-factor authentication code.
- `invalid_auth`: Invalid username or password.
- `invalid_base_url`: Custom URL must start with http:// or `https://.`
- `invalid_totp_secret`: Invalid Base32 TOTP secret.
- `invalid_url`: Invalid URL format.
- `no_results`: No matching results found. Please adjust your search.
- `privacy_required`: Please confirm the data processing notice to continue.
- `timeout`: Connection timed out. Please try again.
- `unknown`: Unexpected error occurred.

<!-- readme:auto-end -->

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

More sponsorship options: [https://github.com/sponsors/FaserF](https://github.com/sponsors/FaserF)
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
