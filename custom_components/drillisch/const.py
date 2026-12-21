"""Constants for the Drillisch Servicewelt integration."""

from __future__ import annotations

from dataclasses import dataclass

DOMAIN = "drillisch"
DEFAULT_BRAND = "gmx_freephone"
CUSTOM_BRAND = "custom"

DEFAULT_SCAN_INTERVAL_HOURS = 24
DEFAULT_EXTENDED_POLL_DAYS = 30
MIN_SCAN_INTERVAL_MINUTES = 30
REQUEST_TIMEOUT_SECONDS = 30
POLL_JITTER_SECONDS = 900  # ±15 min jitter so requests never look robotic
MANUAL_REFRESH_COOLDOWN_SECONDS = 60
EXTENDED_POLL_DELAY_SECONDS = 2.0
NIGHT_PAUSE_START_HOUR = 23
NIGHT_PAUSE_END_HOUR = 6
MAX_BACKOFF_SECONDS = 6 * 3600  # 6 hours

CONF_BRAND = "brand"
CONF_BASE_URL = "base_url"
CONF_TOTP_SECRET = "totp_secret"
CONF_TOTP_CODE = "totp_code"
CONF_BACKUP_CODE = "backup_code"
CONF_ENABLE_PORTAL_PANEL = "enable_portal_panel"
CONF_DEFAULT_PANEL_PATH = "default_panel_path"
CONF_DEFAULT_UI_MODE = "default_ui_mode"
CONF_ENABLE_STANDALONE_PWA = "enable_standalone_pwa"
CONF_PWA_AUTH_MODE = "pwa_auth_mode"
CONF_PWA_OIDC_ISSUER = "pwa_oidc_issuer"
CONF_NIGHT_PAUSE = "night_pause"
CONF_SCAN_INTERVAL_HOURS = "scan_interval_hours"
CONF_ENABLE_EXTENDED_POLL = "enable_extended_poll"
CONF_EXTENDED_POLL_DAYS = "extended_poll_days"

UI_MODE_MODERN = "modern"
UI_MODE_OFFICIAL = "official"
DEFAULT_UI_MODE = UI_MODE_MODERN
STANDALONE_PWA_URL_PREFIX = "/drillisch-pwa"

LOGIN_PATH = "/public/login_check"
TWO_FA_PATH = "/login/2fa"
TWO_FA_CHECK_PATH = "/login/2fa_check"
START_PATH = "/start"
MY_DATA_PATH = "/myData/overview"
MY_TARIFF_PATH = "/mytariff/overview"
TARIFF_INFO_PATH = "/mytariff/tariff/showTariffInfo"
DATA_USAGE_PATH = "/mytariff/invoice/showGprsDataUsage"
COST_CONTROL_PATH = "/mytariff/costControl"
INVOICES_PATH = "/mytariff/invoice/showAll"
ACCOUNT_BALANCE_PATH = "/mytariff/account/balance"
OPTIONS_PATH = "/mytariff/invoice/showServicesAndOptions"
ORDER_STATUS_PATH = "/mytariff/order/status"
PIN_PUK_PATH = "/myData/showPinPuk"
MARKETING_PATH = "/myData/showMarketing"
SERVICES_PATH = "/services/overview"
APP_MAIN_DATA_PATH = "/rest/get-app-main-data"

PANEL_START_PAGES: dict[str, str] = {
    START_PATH: "Startseite",
    MY_TARIFF_PATH: "Vertrag",
    COST_CONTROL_PATH: "Kostenkontrolle",
    INVOICES_PATH: "Rechnungen",
    SERVICES_PATH: "Services",
    MY_DATA_PATH: "Kundendaten",
}

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 15; Pixel 10 Pro) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)
APP_USER_AGENT_HEADER = "X-App-User-Agent"
APP_USER_AGENT_VALUE = "ServiceWorldAndroid/1.0"

PORTAL_PROXY_URL_PREFIX = "/api/drillisch/portal"
PANEL_URL_PATH = "drillisch"
PANEL_TITLE = "Drillisch Servicewelt"
PANEL_ICON = "mdi:cellphone-cog"


@dataclass(frozen=True, slots=True)
class DrillischBrand:
    """Metadata for a Drillisch Online GmbH Servicewelt brand."""

    slug: str
    name: str
    base_url: str


DRILLISCH_BRANDS: dict[str, DrillischBrand] = {
    "gmx_freephone": DrillischBrand(
        slug="gmx_freephone",
        name="GMX FreePhone",
        base_url="https://service.freephone.gmx.net/",
    ),
    "sim_de": DrillischBrand(
        slug="sim_de",
        name="sim.de",
        base_url="https://service.sim.de/",
    ),
    "handyvertrag_de": DrillischBrand(
        slug="handyvertrag_de",
        name="handyvertrag.de",
        base_url="https://service.handyvertrag.de/",
    ),
    "winsim": DrillischBrand(
        slug="winsim",
        name="winSIM",
        base_url="https://service.winsim.de/",
    ),
    "premiumsim": DrillischBrand(
        slug="premiumsim",
        name="PremiumSIM",
        base_url="https://service.premiumsim.de/",
    ),
    "smartmobil": DrillischBrand(
        slug="smartmobil",
        name="smartmobil.de",
        base_url="https://service.smartmobil.de/",
    ),
    "maxxim": DrillischBrand(
        slug="maxxim",
        name="maXXim",
        base_url="https://service.maxxim.de/",
    ),
    "sim24": DrillischBrand(
        slug="sim24",
        name="sim24",
        base_url="https://service.sim24.de/",
    ),
    "blacksim": DrillischBrand(
        slug="blacksim",
        name="blacksim",
        base_url="https://service.blacksim.de/",
    ),
    "cybersim": DrillischBrand(
        slug="cybersim",
        name="cyberSIM",
        base_url="https://service.cybersim.de/",
    ),
    "simplytel": DrillischBrand(
        slug="simplytel",
        name="simplytel",
        base_url="https://service.simplytel.de/",
    ),
    "yourfone": DrillischBrand(
        slug="yourfone",
        name="yourfone",
        base_url="https://service.yourfone.de/",
    ),
    "deutschlandsim": DrillischBrand(
        slug="deutschlandsim",
        name="DeutschlandSIM",
        base_url="https://service.deutschlandsim.de/",
    ),
}
