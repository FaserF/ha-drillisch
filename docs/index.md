# Drillisch Servicewelt (`ha-drillisch`)

Universal Home Assistant custom integration for all Drillisch Online GmbH "Servicewelt" brands — with full embedded Web UI parity, tiered anti-ban polling, live piggyback sync, and MFA/TOTP support.

## Highlights

- **13 Drillisch brands + Custom URL:** GMX FreePhone, sim.de, handyvertrag.de, winSIM, PremiumSIM, smartmobil.de, maXXim, sim24, blacksim, cyberSIM, simplytel, yourfone, DeutschlandSIM.
- **No headless browser:** Pure async `aiohttp` + `BeautifulSoup` parsing.
- **Full Embedded Web UI:** Token-protected reverse proxy panel with HTML/CSS rewriting and passive live entity updates (0 extra requests).
- **Resource-friendly defaults:** 24h Tier-1 poll (±15m jitter), 30-day Tier-2 poll for invoices/costs/tariff/SIM data, night pause (23:00–06:00), exponential backoff on HTTP 429, 60s manual refresh cooldown.
- **Diagnostics safety:** `pin1`, `puk1`, `pin2`, `puk2` are disabled by default and strictly redacted from diagnostics exports.

## Configuration Flow

1. **Brand / Provider:** Select your Drillisch brand or choose `Custom Servicewelt URL`.
2. **Username & Password:** Same credentials as the Servicewelt mobile app.
3. **2FA Setup Key / Seed (optional):**
   - Leave blank to enter a 6-digit one-time code on step 2 (or paste the 6-digit code directly).
   - Provide the long **Base32 setup key** from initial 2FA setup for unattended re-login.
4. **Options Flow:**
   - Polling interval (hours, default `24`)
   - Separate monthly polling toggle & interval (days, default `30`)
   - Night pause (`23:00–06:00`, default `on`)
   - Embedded Servicewelt sidebar panel toggle & default start page selector

## Verification & Quality

All HTML selectors are verified against live authenticated Servicewelt captures with PII-sanitized test fixtures in `tests/`.
