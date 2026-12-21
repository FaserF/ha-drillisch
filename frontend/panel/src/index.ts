import { html, svg, nothing } from "lit";
import { customElement, state } from "lit/decorators.js";
import repoMeta from "virtual:ha-repo-meta";
import { HaPanelBase, type HaRepoMeta, type HaPanelTabDef } from "@faserf/ha-ui";

interface DrillischPortalEntry {
  entry_id: string;
  title: string;
  brand: string;
  portal_url: string;
}

interface DrillischPortalInfo {
  entries: DrillischPortalEntry[];
}

@customElement("drillisch-panel")
export class DrillischPanel extends HaPanelBase {
  static styles = [...HaPanelBase.baseStyles];

  @state() private _portalEntries: DrillischPortalEntry[] = [];
  @state() private _selectedPortalEntryId = "";
  @state() private _portalLoading = false;
  @state() private _portalError = "";
  @state() private _iframeKey = 0;

  protected get repoMeta(): HaRepoMeta {
    return repoMeta;
  }

  protected get panelIcon() {
    return svg`<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18h2"/></svg>`;
  }

  willUpdate(changed: Map<string, unknown>): void {
    super.willUpdate(changed);
    if (changed.has("hass") && this.hass && !this._portalEntries.length && !this._portalLoading && !this._portalError) {
      void this._loadPortalInfo();
    }
  }

  private async _loadPortalInfo(): Promise<void> {
    if (!this.hass?.callWS) return;
    this._portalLoading = true;
    this._portalError = "";
    try {
      const res = await this.hass.callWS<DrillischPortalInfo>({ type: "drillisch/portal_info" });
      this._portalEntries = res?.entries ?? [];
      if (!this._portalEntries.some((e) => e.entry_id === this._selectedPortalEntryId)) {
        this._selectedPortalEntryId = this._portalEntries[0]?.entry_id ?? "";
      }
    } catch (err) {
      this._portalError = err instanceof Error ? err.message : String(err);
    } finally {
      this._portalLoading = false;
    }
  }

  protected getDomainTabs(): HaPanelTabDef[] {
    return [];
  }

  protected renderHomeSection() {
    const de = this.isGerman;
    const active =
      this._portalEntries.find((e) => e.entry_id === this._selectedPortalEntryId) ??
      this._portalEntries[0];

    if (this._portalLoading && !active) {
      return html`
        <div class="ha-glass-card" style="padding:20px;margin-bottom:14px">
          <div style="font-size:0.88rem;color:var(--muted)">
            ${de ? "Servicewelt-Portal wird geladen…" : "Loading Servicewelt portal…"}
          </div>
        </div>
      `;
    }

    if (this._portalError) {
      return html`
        <div class="ha-glass-card" style="padding:16px;margin-bottom:14px">
          <div class="ha-cfg-err-banner" role="alert">${this._portalError}</div>
          <button type="button" class="ha-ui-btn" @click=${() => void this._loadPortalInfo()}>
            ${de ? "Erneut versuchen" : "Retry"}
          </button>
        </div>
      `;
    }

    if (!active) {
      return html`
        <div class="ha-glass-card" style="padding:16px;margin-bottom:14px">
          <div style="font-size:0.9rem;font-weight:600">
            ${de ? "Kein Servicewelt-Portal verfügbar" : "No Servicewelt portal available"}
          </div>
          <div style="font-size:0.8rem;color:var(--muted);margin-top:4px">
            ${de
              ? "Aktiviere das Portal-Panel in den Einstellungen, um die Servicewelt direkt hier anzuzeigen."
              : "Enable the portal panel in Settings to embed Servicewelt directly here."}
          </div>
        </div>
      `;
    }

    return html`
      <div class="ha-glass-card" style="padding:0;overflow:hidden;margin-bottom:14px">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding:10px 14px;border-bottom:1px solid var(--ha-ui-glass-border)">
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;min-width:0">
            <span class="ha-hero-eyebrow" style="margin:0">${active.brand || "Servicewelt"}</span>
            ${this._portalEntries.length > 1
              ? html`
                  <select
                    class="ha-cfg-select"
                    style="width:auto;min-height:36px;padding:4px 10px"
                    .value=${active.entry_id}
                    @change=${(e: Event) => {
                      this._selectedPortalEntryId = (e.target as HTMLSelectElement).value;
                      this._iframeKey += 1;
                    }}
                  >
                    ${this._portalEntries.map((entry) => html`<option value=${entry.entry_id}>${entry.title}</option>`)}
                  </select>
                `
              : nothing}
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <button
              type="button"
              class="ha-ui-btn"
              style="min-height:36px;padding:4px 10px;font-size:0.78rem"
              @click=${() => {
                this._iframeKey += 1;
              }}
            >
              ${de ? "Neu laden" : "Reload"}
            </button>
            <a
              class="ha-ui-btn"
              style="min-height:36px;padding:4px 10px;font-size:0.78rem"
              href=${active.portal_url}
              target="_blank"
              rel="noopener noreferrer"
            >
              ${de ? "Öffnen ↗" : "Open ↗"}
            </a>
          </div>
        </div>
        <iframe
          data-iframe-key=${this._iframeKey}
          src=${`${active.portal_url}${active.portal_url.includes("?") ? "&" : "?"}_r=${this._iframeKey}`}
          title=${active.title || "Drillisch Servicewelt"}
          style="display:block;width:100%;height:70dvh;min-height:460px;border:0;background:var(--surface)"
          sandbox="allow-same-origin allow-scripts allow-forms allow-popups"
        ></iframe>
      </div>
    `;
  }
}
