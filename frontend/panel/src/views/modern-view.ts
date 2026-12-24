import { html, nothing, type TemplateResult } from "lit";
import {
  fmtBytes,
  fmtCurrency,
  fmtPercent,
  renderAsyncView,
  renderHeroCard,
  renderStatusPill,
} from "@faserf/ha-ui";

export interface DrillischContractPublic {
  entry_id: string;
  entry_title: string;
  brand: string;
  contract_id: string;
  phone_number?: string | null;
  tariff_name?: string | null;
  status?: string | null;
  network?: string | null;
  billing_type?: string | null;
  min_contract_term?: string | null;
  notice_period?: string | null;
  data_remaining_mb?: number | null;
  data_used_mb?: number | null;
  data_total_mb?: number | null;
  data_usage_percent?: number | null;
  data_used_last_month_mb?: number | null;
  is_throttled?: boolean | null;
  contract_start?: string | null;
  contract_end?: string | null;
  cancellation_date?: string | null;
  cancellation_status?: string | null;
  days_till_cancellation?: number | null;
  billing_cycle_start?: string | null;
  billing_cycle_end?: string | null;
  billing_cycle_days_remaining?: number | null;
  monthly_cost_eur?: number | null;
  extra_costs_eur?: number | null;
  last_period_extra_costs_eur?: number | null;
  account_balance_eur?: number | null;
  last_invoice_date?: string | null;
  has_invoice_pdf?: boolean;
  sim_role?: string | null;
  sim_type?: string | null;
  esim_status?: string | null;
}

export interface DrillischContractSecrets {
  contract_id: string;
  customer_number?: string | null;
  sim_number?: string | null;
  pin1?: string | null;
  puk1?: string | null;
  pin2?: string | null;
  puk2?: string | null;
}

export interface PortalAstTable {
  headers: string[];
  rows: string[][];
}

export interface PortalAstSection {
  title: string;
  kv: Array<{ label: string; value: string }>;
  items: string[];
  tables: PortalAstTable[];
  links: Array<{ label: string; href: string }>;
}

export interface PortalAstPage {
  path: string;
  title: string;
  alerts: string[];
  sections: PortalAstSection[];
  links: Array<{ label: string; href: string }>;
  has_forms: boolean;
}

export interface ModernViewCallbacks {
  de: boolean;
  loading?: boolean;
  offlineAt?: string;
  refreshing?: boolean;
  secrets?: DrillischContractSecrets | null;
  secretsLoading?: boolean;
  portalPages: Array<{ path: string; label: string }>;
  activePagePath: string;
  pageAst?: PortalAstPage | null;
  pageLoading?: boolean;
  onRefresh: () => void;
  onRevealSecrets: (entryId: string, contractId: string) => void;
  onHideSecrets: () => void;
  onSelectPage: (path: string) => void;
  onSwitchOfficial: () => void;
}

export function formatDataMb(mb?: number | null): string {
  if (mb == null || Number.isNaN(mb)) return "—";
  return fmtBytes(mb * 1024 * 1024);
}

export function formatEur(val?: number | null): string {
  if (val == null || Number.isNaN(val)) return "—";
  return fmtCurrency(val, "EUR");
}

function kvRow(label: string, value: string | number | null | undefined): TemplateResult | typeof nothing {
  if (value == null || value === "") return nothing;
  return html`
    <div class="dr-kv-row">
      <span class="dr-kv-label">${label}</span>
      <strong class="dr-kv-value">${value}</strong>
    </div>
  `;
}

export function renderModernDashboard(
  contract: DrillischContractPublic | undefined,
  cb: ModernViewCallbacks,
): TemplateResult {
  const { de } = cb;

  return html`${renderAsyncView(
    {
      loading: Boolean(cb.loading && !contract),
      data: contract,
      emptyHeading: de ? "Noch keine Vertragsdaten geladen" : "No contract data loaded yet",
      emptyDescription: de
        ? "Aktualisiere die Daten oder wechsle zum offiziellen Portal."
        : "Refresh data or switch to the official portal.",
      emptyActionLabel: de ? "Aktualisieren" : "Refresh",
    },
    {
      skeletonCount: 3,
      onEmptyAction: cb.onRefresh,
      renderData: (active) => {
        const pct = Math.max(0, Math.min(100, active.data_usage_percent ?? 0));
        const meterClass = active.is_throttled
          ? "dr-progress-fill is-neg"
          : pct >= 85
            ? "dr-progress-fill is-warn"
            : "dr-progress-fill";

        return html`
          ${cb.offlineAt
            ? html`
                <div class="ha-glass-card dr-snapshot">
                  <span class="dr-snapshot-text">
                    ${de ? `Offline-Snapshot (${cb.offlineAt})` : `Offline snapshot (${cb.offlineAt})`}
                  </span>
                </div>
              `
            : nothing}
          ${renderHeroCard({
            eyebrow: `${active.brand || "Drillisch"}${active.phone_number ? ` • ${active.phone_number}` : ""}`,
            value: active.tariff_name || active.entry_title,
            subtitle:
              active.billing_cycle_days_remaining != null
                ? de
                  ? `Abrechnungszeitraum endet in ${active.billing_cycle_days_remaining} Tagen`
                  : `Billing cycle ends in ${active.billing_cycle_days_remaining} days`
                : active.status || "",
            badge: renderStatusPill(
              active.is_throttled ? (de ? "Gedrosselt" : "Throttled") : (active.status || "Aktiv"),
              active.is_throttled ? "neg" : "pos",
            ),
            actions: html`
              <button type="button" class="ha-ui-btn" ?disabled=${cb.refreshing} @click=${cb.onRefresh}>
                ${cb.refreshing ? (de ? "Lädt…" : "Refreshing…") : (de ? "Aktualisieren" : "Refresh")}
              </button>
            `,
          })}

          <div class="ha-glass-card dr-card">
            <div class="dr-row-between">
              <span class="ha-hero-eyebrow">${de ? "Datenvolumen" : "Data Usage"}</span>
              <strong class="dr-data-left">${formatDataMb(active.data_remaining_mb)} ${de ? "übrig" : "left"}</strong>
            </div>
            <div class="dr-progress-track">
              <progress class=${meterClass} max="100" .value=${pct} aria-label=${de ? "Datenverbrauch" : "Data usage"}></progress>
            </div>
            <div class="dr-progress-meta">
              <span>${formatDataMb(active.data_used_mb)} ${de ? "verbraucht" : "used"} (${fmtPercent(pct / 100)})</span>
              <span>${formatDataMb(active.data_total_mb)} ${de ? "gesamt" : "total"}</span>
            </div>
          </div>

          <div class="dr-kpi-grid">
            <div class="ha-glass-card dr-kpi-card">
              <div class="ha-hero-eyebrow">${de ? "Monatlich" : "Monthly"}</div>
              <strong class="dr-kpi-val">${formatEur(active.monthly_cost_eur)}</strong>
            </div>
            <div class="ha-glass-card dr-kpi-card">
              <div class="ha-hero-eyebrow">${de ? "Zusatzkosten" : "Extra Costs"}</div>
              <strong class="dr-kpi-val ${(active.extra_costs_eur ?? 0) > 0 ? "is-warn" : ""}">
                ${formatEur(active.extra_costs_eur)}
              </strong>
            </div>
            <div class="ha-glass-card dr-kpi-card">
              <div class="ha-hero-eyebrow">${de ? "Guthaben / Saldo" : "Balance"}</div>
              <strong class="dr-kpi-val">${formatEur(active.account_balance_eur)}</strong>
            </div>
          </div>

          <div class="ha-glass-card dr-card">
            <div class="ha-hero-eyebrow dr-card-eyebrow">${de ? "Vertrag & Tarif" : "Contract & Tariff"}</div>
            ${kvRow(de ? "Netz" : "Network", active.network)}
            ${kvRow(de ? "Abrechnung" : "Billing", active.billing_type)}
            ${kvRow(de ? "Vertragsbeginn" : "Contract Start", active.contract_start)}
            ${kvRow(de ? "Vertragsende" : "Contract End", active.contract_end)}
            ${kvRow(de ? "Mindestlaufzeit" : "Min. Term", active.min_contract_term)}
            ${kvRow(de ? "Kündigungsfrist" : "Notice Period", active.notice_period)}
            ${kvRow(de ? "Letzte Rechnung" : "Last Invoice", active.last_invoice_date)}
          </div>

          <div class="ha-glass-card dr-card">
            <div class="dr-row-center">
              <span class="ha-hero-eyebrow">${de ? "SIM & Zugangsdaten (Live-only)" : "SIM & Credentials (Live-only)"}</span>
              ${cb.secrets
                ? html`<button type="button" class="ha-ui-btn dr-btn-sm" @click=${cb.onHideSecrets}>${de ? "Verbergen" : "Hide"}</button>`
                : html`<button type="button" class="ha-ui-btn dr-btn-sm" ?disabled=${cb.secretsLoading} @click=${() => cb.onRevealSecrets(active.entry_id, active.contract_id)}>${cb.secretsLoading ? "…" : de ? "PIN/PUK anzeigen" : "Reveal PIN/PUK"}</button>`}
            </div>
            ${kvRow(de ? "SIM-Typ" : "SIM Type", active.sim_type)}
            ${kvRow(de ? "eSIM-Status" : "eSIM Status", active.esim_status)}
            ${cb.secrets
              ? html`
                  ${kvRow(de ? "Kundennummer" : "Customer #", cb.secrets.customer_number)}
                  ${kvRow(de ? "SIM-Nummer" : "SIM #", cb.secrets.sim_number)}
                  ${kvRow("PIN 1", cb.secrets.pin1)}
                  ${kvRow("PUK 1", cb.secrets.puk1)}
                  ${kvRow("PIN 2", cb.secrets.pin2)}
                  ${kvRow("PUK 2", cb.secrets.puk2)}
                `
              : html`<div class="dr-muted-note">${de ? "Sensible Daten werden nie im Offline-Cache gespeichert." : "Sensitive fields are never stored in offline cache."}</div>`}
          </div>
        `;
      },
    },
  )}`;
}

export function renderModernPortalPage(cb: ModernViewCallbacks): TemplateResult {
  const { de } = cb;
  return html`
    <div class="ha-subtabs dr-subtabs" role="tablist">
      ${cb.portalPages.map(
        (pg) => html`
          <button
            type="button"
            role="tab"
            aria-selected=${cb.activePagePath === pg.path ? "true" : "false"}
            class="ha-subtab ${cb.activePagePath === pg.path ? "active" : ""}"
            @click=${() => cb.onSelectPage(pg.path)}
          >
            ${pg.label}
          </button>
        `,
      )}
    </div>
    ${cb.pageLoading
      ? html`<div class="ha-glass-card dr-loading-card">${de ? "Lade Portal-Seite…" : "Loading portal page…"}</div>`
      : !cb.pageAst || !cb.pageAst.sections.length
        ? html`
            <div class="ha-glass-card dr-card-pad">
              <div class="dr-card-title">${de ? "Ansicht nicht automatisch konvertierbar" : "Page could not be auto-converted"}</div>
              <button type="button" class="ha-ui-btn primary" @click=${cb.onSwitchOfficial}>
                ${de ? "Im Official-Portal öffnen" : "Open in Official Portal"}
              </button>
            </div>
          `
        : html`
            ${cb.pageAst.alerts.map((a) => html`<div class="ha-glass-card dr-alert-card">${a}</div>`)}
            ${cb.pageAst.sections.map(
              (sec) => html`
                <div class="ha-glass-card dr-card">
                  <div class="ha-hero-eyebrow dr-card-eyebrow">${sec.title}</div>
                  ${sec.kv.map((p) => kvRow(p.label, p.value))}
                  ${sec.items.map((item) => html`<p class="dr-item-copy">${item}</p>`)}
                  ${sec.tables.map(
                    (tbl) => html`
                      <div class="dr-table-wrap">
                        <table class="dr-table">
                          ${tbl.headers.length
                            ? html`<thead><tr>${tbl.headers.map((h) => html`<th>${h}</th>`)}</tr></thead>`
                            : nothing}
                          <tbody>
                            ${tbl.rows.map((r) => html`<tr>${r.map((c) => html`<td>${c}</td>`)}</tr>`)}
                          </tbody>
                        </table>
                      </div>
                    `,
                  )}
                </div>
              `,
            )}
            ${cb.pageAst.has_forms
              ? html`
                  <div class="ha-glass-card dr-forms-note">
                    <span class="dr-forms-copy">${de ? "Interaktive Formulare sind im Official-Modus verfügbar." : "Interactive forms are available in Official mode."}</span>
                    <button type="button" class="ha-ui-btn" @click=${cb.onSwitchOfficial}>Official</button>
                  </div>
                `
              : nothing}
          `}
  `;
}
