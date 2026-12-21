import { html, svg, nothing } from "lit";
import { customElement, state } from "lit/decorators.js";
import repoMeta from "virtual:ha-repo-meta";
import {
  HaPanelBase,
  createStandaloneHass,
  type HaPanelTabDef,
  type HaRepoMeta,
} from "@faserf/ha-ui";
import {
  renderModernDashboard,
  renderModernPortalPage,
  type DrillischContractPublic,
  type DrillischContractSecrets,
  type PortalAstPage,
} from "./views/modern-view";

type UiMode = "modern" | "official";
const UI_MODE_STORAGE_KEY = "drillisch-ui-mode";
const CACHE_KEY = "drillisch-contracts-cache";

interface DrillischPortalEntry {
  entry_id: string;
  title: string;
  brand: string;
  default_ui_mode?: string;
  portal_url: string;
}

interface DrillischPortalInfo {
  default_ui_mode?: string;
  pages?: Array<{ path: string; label: string }>;
  entries: DrillischPortalEntry[];
}

@customElement("drillisch-panel")
export class DrillischPanel extends HaPanelBase {
  static styles = [...HaPanelBase.baseStyles];

  @state() private _uiMode: UiMode = "modern";
  @state() private _portalEntries: DrillischPortalEntry[] = [];
  @state() private _portalPages: Array<{ path: string; label: string }> = [];
  @state() private _selectedPortalEntryId = "";
  @state() private _portalLoading = false;
  @state() private _portalError = "";
  @state() private _iframeKey = 0;

  @state() private _contracts: DrillischContractPublic[] = [];
  @state() private _contractsLoading = false;
  @state() private _refreshing = false;
  @state() private _offlineAt?: string;
  @state() private _secrets: DrillischContractSecrets | null = null;
  @state() private _secretsLoading = false;

  @state() private _activePagePath = "/start";
  @state() private _pageAst: PortalAstPage | null = null;
  @state() private _pageLoading = false;

  protected get repoMeta(): HaRepoMeta {
    return repoMeta;
  }

  protected get panelIcon() {
    return svg`<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18h2"/></svg>`;
  }

  connectedCallback(): void {
    super.connectedCallback();
    try {
      const stored = globalThis.localStorage?.getItem(UI_MODE_STORAGE_KEY);
      if (stored === "modern" || stored === "official") this._uiMode = stored;
      const rawCache = globalThis.localStorage?.getItem(CACHE_KEY);
      if (rawCache) {
        const parsed = JSON.parse(rawCache) as { at?: string; contracts?: DrillischContractPublic[] };
        if (Array.isArray(parsed.contracts) && parsed.contracts.length) {
          this._contracts = parsed.contracts;
          this._offlineAt = parsed.at;
        }
      }
    } catch {
      // ignore storage restrictions
    }
    if (!this.hass && typeof window !== "undefined" && window.location.pathname.includes("drillisch-pwa")) {
      this.standalone = true;
      const bridge = createStandaloneHass({
        rpcUrl: "/drillisch-pwa/api/rpc",
        sessionUrl: "/drillisch-pwa/api/session",
      });
      this.hass = bridge as unknown as typeof this.hass;
      void bridge.loadSession();
    }
  }

  willUpdate(changed: Map<string, unknown>): void {
    super.willUpdate(changed);
    if (changed.has("hass") && this.hass && !this._portalEntries.length && !this._portalLoading && !this._portalError) {
      void this._loadAll();
    }
  }

  private _setUiMode(mode: UiMode, reasonToast?: string): void {
    this._uiMode = mode;
    try {
      globalThis.localStorage?.setItem(UI_MODE_STORAGE_KEY, mode);
    } catch {
      // ignore
    }
    if (reasonToast) this.showToast(reasonToast);
  }

  private async _loadAll(): Promise<void> {
    if (!this.hass?.callWS) return;
    this._portalLoading = true;
    this._contractsLoading = true;
    this._portalError = "";
    try {
      const [info, cRes] = await Promise.all([
        this.hass.callWS<DrillischPortalInfo>({ type: "drillisch/portal_info" }),
        this.hass.callWS<{ contracts: DrillischContractPublic[] }>({ type: "drillisch/contracts" }),
      ]);
      this._portalEntries = info?.entries ?? [];
      this._portalPages = info?.pages ?? [];
      if (!this._selectedPortalEntryId || !this._portalEntries.some((e) => e.entry_id === this._selectedPortalEntryId)) {
        this._selectedPortalEntryId = this._portalEntries[0]?.entry_id ?? "";
      }
      if (!globalThis.localStorage?.getItem(UI_MODE_STORAGE_KEY) && (info?.default_ui_mode === "official" || info?.default_ui_mode === "modern")) {
        this._uiMode = info.default_ui_mode;
      }
      const list = cRes?.contracts ?? [];
      this._contracts = list;
      this._offlineAt = undefined;
      try {
        globalThis.localStorage?.setItem(
          CACHE_KEY,
          JSON.stringify({ at: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }), contracts: list }),
        );
      } catch {
        // ignore quota
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      this._portalError = msg;
      if (this._uiMode === "modern" && !this._contracts.length) {
        this._setUiMode(
          "official",
          this.isGerman
            ? "Modern-Ansicht fehlgeschlagen – automatisch auf Official gewechselt."
            : "Modern view failed – automatically switched to Official.",
        );
      }
    } finally {
      this._portalLoading = false;
      this._contractsLoading = false;
    }
  }

  private async _refreshData(): Promise<void> {
    if (!this.hass?.callWS) return;
    this._refreshing = true;
    try {
      await this.hass.callWS({ type: "drillisch/refresh" });
      await this._loadAll();
      this.showToast(this.isGerman ? "Aktualisiert." : "Refreshed.");
    } catch (err) {
      this.showToast(err instanceof Error ? err.message : String(err));
    } finally {
      this._refreshing = false;
    }
  }

  private async _revealSecrets(entryId: string, contractId: string): Promise<void> {
    if (!this.hass?.callWS) return;
    this._secretsLoading = true;
    try {
      this._secrets = await this.hass.callWS<DrillischContractSecrets>({
        type: "drillisch/contract_secrets",
        entry_id: entryId,
        contract_id: contractId,
      });
    } catch (err) {
      this.showToast(err instanceof Error ? err.message : String(err));
    } finally {
      this._secretsLoading = false;
    }
  }

  private async _loadPortalPage(path: string): Promise<void> {
    const entryId = this._selectedPortalEntryId || this._portalEntries[0]?.entry_id;
    if (!this.hass?.callWS || !entryId) return;
    this._activePagePath = path;
    this._pageLoading = true;
    try {
      const ast = await this.hass.callWS<PortalAstPage>({
        type: "drillisch/portal_page",
        entry_id: entryId,
        path,
      });
      this._pageAst = ast;
      if (!ast.sections?.length) {
        this._setUiMode(
          "official",
          this.isGerman
            ? "Seite nicht automatisch darstellbar – auf Official gewechselt."
            : "Page could not be auto-rendered – switched to Official.",
        );
      }
    } catch {
      this._pageAst = null;
      this._setUiMode(
        "official",
        this.isGerman
          ? "Modern-Seite fehlgeschlagen – automatisch auf Official gewechselt."
          : "Modern page failed – automatically switched to Official.",
      );
    } finally {
      this._pageLoading = false;
    }
  }

  protected getDomainTabs(): HaPanelTabDef[] {
    return [
      {
        id: "portal",
        label: this.isGerman ? "Portal" : "Portal",
        icon: svg`<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18"/></svg>`,
        render: () => {
          if (this._uiMode === "official") return this._renderOfficialIframe();
          if (!this._pageAst && !this._pageLoading) void this._loadPortalPage(this._activePagePath);
          return html`${this._renderModeSwitch()}${renderModernPortalPage(this._modernCallbacks())}`;
        },
      },
    ];
  }

  private _renderModeSwitch() {
    return html`
      <div class="ha-cfg-appearance-bar" style="margin-bottom:12px">
        <span style="font-size:0.8rem;font-weight:600">${this.isGerman ? "Design" : "View Mode"}</span>
        <div class="ha-cfg-pills">
          <button
            type="button"
            class="ha-cfg-pill-opt ${this._uiMode === "modern" ? "active" : ""}"
            @click=${() => this._setUiMode("modern")}
          >
            Modern
          </button>
          <button
            type="button"
            class="ha-cfg-pill-opt ${this._uiMode === "official" ? "active" : ""}"
            @click=${() => this._setUiMode("official")}
          >
            Official
          </button>
        </div>
      </div>
    `;
  }

  private _modernCallbacks() {
    return {
      de: this.isGerman,
      offlineAt: this._offlineAt,
      refreshing: this._refreshing,
      secrets: this._secrets,
      secretsLoading: this._secretsLoading,
      portalPages: this._portalPages.length
        ? this._portalPages
        : [{ path: "/start", label: this.isGerman ? "Startseite" : "Home" }],
      activePagePath: this._activePagePath,
      pageAst: this._pageAst,
      pageLoading: this._pageLoading,
      onRefresh: () => void this._refreshData(),
      onRevealSecrets: (eid: string, cid: string) => void this._revealSecrets(eid, cid),
      onHideSecrets: () => {
        this._secrets = null;
      },
      onSelectPage: (path: string) => void this._loadPortalPage(path),
      onSwitchOfficial: () => this._setUiMode("official"),
    };
  }

  private _renderOfficialIframe() {
    const de = this.isGerman;
    const active =
      this._portalEntries.find((e) => e.entry_id === this._selectedPortalEntryId) ??
      this._portalEntries[0];

    if (!active) {
      return html`
        ${this._renderModeSwitch()}
        <div class="ha-glass-card" style="padding:16px">
          <div style="font-size:0.9rem;font-weight:600">
            ${de ? "Kein Servicewelt-Portal verfügbar" : "No Servicewelt portal available"}
          </div>
        </div>
      `;
    }

    return html`
      ${this._renderModeSwitch()}
      <div class="ha-glass-card" style="padding:0;overflow:hidden;margin-bottom:14px">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding:10px 14px;border-bottom:1px solid var(--ha-ui-glass-border)">
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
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
          <div style="display:flex;gap:6px">
            <button type="button" class="ha-ui-btn" style="min-height:36px;padding:4px 10px;font-size:0.78rem" @click=${() => (this._iframeKey += 1)}>
              ${de ? "Neu laden" : "Reload"}
            </button>
            <a class="ha-ui-btn" style="min-height:36px;padding:4px 10px;font-size:0.78rem" href=${active.portal_url} target="_blank" rel="noopener noreferrer">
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

  protected renderHomeSection() {
    if (this._uiMode === "official") return this._renderOfficialIframe();
    const activeContract =
      this._contracts.find((c) => c.entry_id === this._selectedPortalEntryId) ??
      this._contracts[0];
    return html`${this._renderModeSwitch()}${renderModernDashboard(activeContract, this._modernCallbacks())}`;
  }
}
