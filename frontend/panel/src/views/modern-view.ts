import { html, nothing, type TemplateResult } from "lit";
import { renderHeroCard, renderStatusPill } from "@faserf/ha-ui";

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

function fmtData(mb?: number | null): string {
  if (mb == null || Number.isNaN(mb)) return "—";
  if (mb >= 1024) return `${(mb / 1024).toFixed(2).replace(".", ",")} GB`;
  return `${Math.round(mb)} MB`;
}

function fmtEur(val?: number | null): string {
  if (val == null || Number.isNaN(val)) return "—";
  return `${val.toFixed(2).replace(".", ",")} €`;
}

function kvRow(label: string, value: string | number | null | undefined): TemplateResult | typeof nothing {
  if (value == null || value === "") return nothing;
  return html`
    <div style="display:flex;justify-content:space-between;gap:12px;padding:7px 0;border-bottom:1px solid var(--ha-ui-glass-border);font-size:0.84rem">
      <span style="color:var(--muted)">${label}</span>
      <strong style="text-align:right">${value}</strong>
    </div>
  `;
}

export function renderModernDashboard(
  contract: DrillischContractPublic | undefined,
  cb: ModernViewCallbacks,
): TemplateResult {
  const { de } = cb;
  if (!contract) {
    return html`
      <div class="ha-glass-card" style="padding:18px;margin-bottom:14px">
        <div style="font-weight:600;margin-bottom:6px">
          ${de ? "Noch keine Vertragsdaten geladen" : "No contract data loaded yet"}
        </div>
        <div style="font-size:0.82rem;color:var(--muted);margin-bottom:12px">
          ${de ? "Aktualisiere die Daten oder wechsle zum offiziellen Portal." : "Refresh data or switch to the official portal."}
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button type="button" class="ha-ui-btn primary" @click=${cb.onRefresh}>
            ${de ? "Aktualisieren" : "Refresh"}
          </button>
          <button type="button" class="ha-ui-btn" @click=${cb.onSwitchOfficial}>
            ${de ? "Official öffnen" : "Open Official"}
          </button>
        </div>
      </div>
    `;
  }

  const pct = Math.max(0, Math.min(100, contract.data_usage_percent ?? 0));
  const barColor = contract.is_throttled ? "var(--neg)" : pct >= 85 ? "var(--warn)" : "var(--accent)";

  return html`
    ${cb.offlineAt
      ? html`
          <div class="ha-glass-card" style="padding:8px 12px;margin-bottom:10px;border-color:color-mix(in srgb, var(--warn) 45%, transparent)">
            <span style="font-size:0.78rem;color:var(--warn)">
              ${de ? `Offline-Snapshot (${cb.offlineAt})` : `Offline snapshot (${cb.offlineAt})`}
            </span>
          </div>
        `
      : nothing}
    ${renderHeroCard({
      eyebrow: `${contract.brand || "Drillisch"}${contract.phone_number ? ` • ${contract.phone_number}` : ""}`,
      value: contract.tariff_name || contract.entry_title,
      subtitle: contract.billing_cycle_days_remaining != null
        ? de
          ? `Abrechnungszeitraum endet in ${contract.billing_cycle_days_remaining} Tagen`
          : `Billing cycle ends in ${contract.billing_cycle_days_remaining} days`
        : contract.status || "",
      badge: renderStatusPill(
        contract.is_throttled ? (de ? "Gedrosselt" : "Throttled") : (contract.status || "Aktiv"),
        contract.is_throttled ? "neg" : "pos",
      ),
      actions: html`
        <button type="button" class="ha-ui-btn" ?disabled=${cb.refreshing} @click=${cb.onRefresh}>
          ${cb.refreshing ? (de ? "Lädt…" : "Refreshing…") : (de ? "Aktualisieren" : "Refresh")}
        </button>
      `,
    })}

    <div class="ha-glass-card" style="margin-bottom:12px">
      <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:8px">
        <span class="ha-hero-eyebrow">${de ? "Datenvolumen" : "Data Usage"}</span>
        <strong style="font-size:1rem">${fmtData(contract.data_remaining_mb)} ${de ? "übrig" : "left"}</strong>
      </div>
      <div style="height:12px;border-radius:999px;background:var(--surface-2);overflow:hidden;border:1px solid var(--ha-ui-glass-border)">
        <div style=${`height:100%;width:${pct}%;background:${barColor};border-radius:999px;transition:width 260ms ease`}></div>
      </div>
      <div style="display:flex;justify-content:space-between;font-size:0.76rem;color:var(--muted);margin-top:6px">
        <span>${fmtData(contract.data_used_mb)} ${de ? "verbraucht" : "used"} (${pct.toFixed(0)}%)</span>
        <span>${fmtData(contract.data_total_mb)} ${de ? "gesamt" : "total"}</span>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin-bottom:12px">
      <div class="ha-glass-card" style="padding:12px 14px">
        <div class="ha-hero-eyebrow">${de ? "Monatlich" : "Monthly"}</div>
        <strong style="font-size:1.15rem">${fmtEur(contract.monthly_cost_eur)}</strong>
      </div>
      <div class="ha-glass-card" style="padding:12px 14px">
        <div class="ha-hero-eyebrow">${de ? "Zusatzkosten" : "Extra Costs"}</div>
        <strong style="font-size:1.15rem;color:${(contract.extra_costs_eur ?? 0) > 0 ? "var(--warn)" : "inherit"}">${fmtEur(contract.extra_costs_eur)}</strong>
      </div>
      <div class="ha-glass-card" style="padding:12px 14px">
        <div class="ha-hero-eyebrow">${de ? "Guthaben / Saldo" : "Balance"}</div>
        <strong style="font-size:1.15rem">${fmtEur(contract.account_balance_eur)}</strong>
      </div>
    </div>

    <div class="ha-glass-card" style="margin-bottom:12px">
      <div class="ha-hero-eyebrow" style="margin-bottom:6px">${de ? "Vertrag & Tarif" : "Contract & Tariff"}</div>
      ${kvRow(de ? "Netz" : "Network", contract.network)}
      ${kvRow(de ? "Abrechnung" : "Billing", contract.billing_type)}
      ${kvRow(de ? "Vertragsbeginn" : "Contract Start", contract.contract_start)}
      ${kvRow(de ? "Vertragsende" : "Contract End", contract.contract_end)}
      ${kvRow(de ? "Mindestlaufzeit" : "Min. Term", contract.min_contract_term)}
      ${kvRow(de ? "Kündigungsfrist" : "Notice Period", contract.notice_period)}
      ${kvRow(de ? "Letzte Rechnung" : "Last Invoice", contract.last_invoice_date)}
    </div>

    <div class="ha-glass-card" style="margin-bottom:12px">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px">
        <span class="ha-hero-eyebrow">${de ? "SIM & Zugangsdaten (Live-only)" : "SIM & Credentials (Live-only)"}</span>
        ${cb.secrets
          ? html`<button type="button" class="ha-ui-btn" style="min-height:36px;padding:4px 10px;font-size:0.76rem" @click=${cb.onHideSecrets}>${de ? "Verbergen" : "Hide"}</button>`
          : html`<button type="button" class="ha-ui-btn" style="min-height:36px;padding:4px 10px;font-size:0.76rem" ?disabled=${cb.secretsLoading} @click=${() => cb.onRevealSecrets(contract.entry_id, contract.contract_id)}>${cb.secretsLoading ? "…" : de ? "PIN/PUK anzeigen" : "Reveal PIN/PUK"}</button>`}
      </div>
      ${kvRow(de ? "SIM-Typ" : "SIM Type", contract.sim_type)}
      ${kvRow(de ? "eSIM-Status" : "eSIM Status", contract.esim_status)}
      ${cb.secrets
        ? html`
            ${kvRow(de ? "Kundennummer" : "Customer #", cb.secrets.customer_number)}
            ${kvRow(de ? "SIM-Nummer" : "SIM #", cb.secrets.sim_number)}
            ${kvRow("PIN 1", cb.secrets.pin1)}
            ${kvRow("PUK 1", cb.secrets.puk1)}
            ${kvRow("PIN 2", cb.secrets.pin2)}
            ${kvRow("PUK 2", cb.secrets.puk2)}
          `
        : html`<div style="font-size:0.76rem;color:var(--muted)">${de ? "Sensible Daten werden nie im Offline-Cache gespeichert." : "Sensitive fields are never stored in offline cache."}</div>`}
    </div>
  `;
}

export function renderModernPortalPage(cb: ModernViewCallbacks): TemplateResult {
  const { de } = cb;
  return html`
    <div class="ha-subtabs" role="tablist" style="margin-bottom:10px">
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
      ? html`<div class="ha-glass-card" style="padding:18px;font-size:0.84rem;color:var(--muted)">${de ? "Lade Portal-Seite…" : "Loading portal page…"}</div>`
      : !cb.pageAst || !cb.pageAst.sections.length
        ? html`
            <div class="ha-glass-card" style="padding:18px">
              <div style="font-weight:600;margin-bottom:6px">${de ? "Ansicht nicht automatisch konvertierbar" : "Page could not be auto-converted"}</div>
              <button type="button" class="ha-ui-btn primary" @click=${cb.onSwitchOfficial}>
                ${de ? "Im Official-Portal öffnen" : "Open in Official Portal"}
              </button>
            </div>
          `
        : html`
            ${cb.pageAst.alerts.map((a) => html`<div class="ha-glass-card" style="padding:10px 14px;margin-bottom:10px;font-size:0.82rem;color:var(--warn)">${a}</div>`)}
            ${cb.pageAst.sections.map(
              (sec) => html`
                <div class="ha-glass-card" style="margin-bottom:12px">
                  <div class="ha-hero-eyebrow" style="margin-bottom:6px">${sec.title}</div>
                  ${sec.kv.map((p) => kvRow(p.label, p.value))}
                  ${sec.items.map((item) => html`<p style="margin:6px 0;font-size:0.84rem;line-height:1.45">${item}</p>`)}
                  ${sec.tables.map(
                    (tbl) => html`
                      <div style="overflow-x:auto;margin-top:8px">
                        <table style="width:100%;border-collapse:collapse;font-size:0.8rem">
                          ${tbl.headers.length
                            ? html`<thead><tr>${tbl.headers.map((h) => html`<th style="text-align:left;padding:6px 8px;border-bottom:1px solid var(--ha-ui-glass-border);color:var(--muted)">${h}</th>`)}</tr></thead>`
                            : nothing}
                          <tbody>
                            ${tbl.rows.map((r) => html`<tr>${r.map((c) => html`<td style="padding:6px 8px;border-bottom:1px solid var(--ha-ui-glass-border)">${c}</td>`)}</tr>`)}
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
                  <div class="ha-glass-card" style="padding:12px 14px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                    <span style="font-size:0.8rem;color:var(--muted)">${de ? "Interaktive Formulare sind im Official-Modus verfügbar." : "Interactive forms are available in Official mode."}</span>
                    <button type="button" class="ha-ui-btn" @click=${cb.onSwitchOfficial}>Official</button>
                  </div>
                `
              : nothing}
          `}
  `;
}
