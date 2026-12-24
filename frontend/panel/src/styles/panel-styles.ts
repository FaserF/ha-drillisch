import { css } from "lit";

export const drillischPanelStyles = css`
  .dr-mode-bar {
    margin-block-end: 12px;
  }

  .dr-mode-label {
    font-size: 0.8rem;
    font-weight: 600;
  }

  .dr-card {
    margin-block-end: 12px;
  }

  .dr-card-pad {
    padding: 18px;
    margin-block-end: 14px;
  }

  .dr-card-title {
    font-weight: 600;
    margin-block-end: 6px;
  }

  .dr-card-eyebrow {
    margin-block-end: 6px;
  }

  .dr-card-eyebrow-zero {
    margin: 0;
  }

  .dr-muted-copy {
    font-size: 0.82rem;
    color: var(--faserf-text-muted, var(--muted));
    margin-block-end: 12px;
  }

  .dr-muted-note {
    font-size: 0.76rem;
    color: var(--faserf-text-muted, var(--muted));
  }

  .dr-actions-row {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .dr-actions-tight {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .dr-snapshot {
    padding: 8px 12px;
    margin-block-end: 10px;
    border-color: color-mix(in srgb, var(--warn) 45%, transparent);
  }

  .dr-snapshot-text {
    font-size: 0.78rem;
    color: var(--warn);
  }

  .dr-row-between {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-block-end: 8px;
  }

  .dr-row-center {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    margin-block-end: 8px;
  }

  .dr-data-left {
    font-size: 1rem;
    font-variant-numeric: tabular-nums;
  }

  .dr-progress-track {
    height: 12px;
    border-radius: 999px;
    background: var(--faserf-surface-2, var(--surface-2));
    overflow: hidden;
    border: 1px solid var(--ha-ui-glass-border);
  }

  .dr-progress-fill {
    display: block;
    width: 100%;
    height: 100%;
    appearance: none;
    border: 0;
    background: transparent;
  }

  .dr-progress-fill::-webkit-progress-bar {
    background: transparent;
  }

  .dr-progress-fill::-webkit-progress-value {
    background: var(--faserf-accent, var(--accent));
    border-radius: 999px;
  }

  .dr-progress-fill.is-warn::-webkit-progress-value {
    background: var(--warn);
  }

  .dr-progress-fill.is-neg::-webkit-progress-value {
    background: var(--neg);
  }

  .dr-progress-fill::-moz-progress-bar {
    background: var(--faserf-accent, var(--accent));
    border-radius: 999px;
  }

  .dr-progress-fill.is-warn::-moz-progress-bar {
    background: var(--warn);
  }

  .dr-progress-fill.is-neg::-moz-progress-bar {
    background: var(--neg);
  }

  .dr-progress-meta {
    display: flex;
    justify-content: space-between;
    font-size: 0.76rem;
    color: var(--faserf-text-muted, var(--muted));
    margin-block-start: 6px;
    font-variant-numeric: tabular-nums;
  }

  .dr-kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
    grid-auto-rows: 1fr;
    gap: 10px;
    margin-block-end: 12px;
  }

  .dr-kpi-card {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 12px 14px;
  }

  .dr-kpi-val {
    font-size: 1.15rem;
    font-variant-numeric: tabular-nums;
  }

  .dr-kpi-val.is-warn {
    color: var(--warn);
  }

  .dr-kv-row {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    padding: 7px 0;
    border-block-end: 1px solid var(--ha-ui-glass-border);
    font-size: 0.84rem;
    font-variant-numeric: tabular-nums;
  }

  .dr-kv-label {
    color: var(--faserf-text-muted, var(--muted));
  }

  .dr-kv-value {
    text-align: end;
  }

  .dr-btn-sm {
    min-height: 36px;
    padding: 4px 10px;
    font-size: 0.78rem;
  }

  .dr-subtabs {
    margin-block-end: 10px;
  }

  .dr-alert-card {
    padding: 10px 14px;
    margin-block-end: 10px;
    font-size: 0.82rem;
    color: var(--warn);
  }

  .dr-loading-card {
    padding: 18px;
    font-size: 0.84rem;
    color: var(--faserf-text-muted, var(--muted));
  }

  .dr-item-copy {
    margin: 6px 0;
    font-size: 0.84rem;
    line-height: 1.45;
  }

  .dr-table-wrap {
    overflow-x: auto;
    margin-block-start: 8px;
  }

  .dr-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.8rem;
    font-variant-numeric: tabular-nums;
  }

  .dr-table th {
    text-align: start;
    padding: 6px 8px;
    border-block-end: 1px solid var(--ha-ui-glass-border);
    color: var(--faserf-text-muted, var(--muted));
  }

  .dr-table td {
    padding: 6px 8px;
    border-block-end: 1px solid var(--ha-ui-glass-border);
  }

  .dr-forms-note {
    padding: 12px 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .dr-forms-copy {
    font-size: 0.8rem;
    color: var(--faserf-text-muted, var(--muted));
  }

  .dr-portal-card {
    padding: 16px;
  }

  .dr-portal-empty {
    font-size: 0.9rem;
    font-weight: 600;
  }

  .dr-iframe-shell {
    padding: 0;
    overflow: hidden;
    margin-block-end: 14px;
  }

  .dr-iframe-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    padding: 10px 14px;
    border-block-end: 1px solid var(--ha-ui-glass-border);
  }

  .dr-iframe-meta {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .dr-entry-select {
    width: auto;
    min-height: 36px;
    padding: 4px 10px;
  }

  .dr-iframe {
    display: block;
    width: 100%;
    height: 70dvh;
    min-height: 460px;
    border: 0;
    background: var(--faserf-surface, var(--surface));
  }

  svg text {
    fill: currentColor;
  }
`;
