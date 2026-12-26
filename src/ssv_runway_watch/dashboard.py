"""Static, accessible, zero-CDN dashboard generator following Modern Web Guidance."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

STYLES_CSS = """\
:root {
  color-scheme: light dark;

  --bg-page-light: #f6f8fb;
  --bg-page-dark: #0d1117;
  --bg-surface-light: #ffffff;
  --bg-surface-dark: #161b22;
  --bg-subtle-light: #eef2f7;
  --bg-subtle-dark: #1f2630;
  --text-primary-light: #111827;
  --text-primary-dark: #e6edf3;
  --text-muted-light: #4b5563;
  --text-muted-dark: #9ca3af;
  --border-light: #cbd5e1;
  --border-dark: #30363d;
  --accent-light: #0369a1;
  --accent-dark: #38bdf8;
  --accent-contrast-light: #ffffff;
  --accent-contrast-dark: #082f49;
  --crit-text-light: #991b1b;
  --crit-text-dark: #fca5a5;
  --crit-bg-light: #fef2f2;
  --crit-bg-dark: #3b1214;
  --crit-border-light: #dc2626;
  --crit-border-dark: #ef4444;
  --warn-text-light: #92400e;
  --warn-text-dark: #fcd34d;
  --warn-bg-light: #fffbeb;
  --warn-bg-dark: #362506;
  --warn-border-light: #d97706;
  --warn-border-dark: #f59e0b;
  --ok-text-light: #166534;
  --ok-text-dark: #86efac;
  --ok-bg-light: #f0fdf4;
  --ok-bg-dark: #0d2b18;
  --ok-border-light: #16a34a;
  --ok-border-dark: #22c55e;
  --info-text-light: #1e40af;
  --info-text-dark: #93c5fd;
  --info-bg-light: #eff6ff;
  --info-bg-dark: #102447;
  --info-border-light: #2563eb;
  --info-border-dark: #60a5fa;

  --bg-page: var(--bg-page-light);
  --bg-surface: var(--bg-surface-light);
  --bg-subtle: var(--bg-subtle-light);
  --text-primary: var(--text-primary-light);
  --text-muted: var(--text-muted-light);
  --border: var(--border-light);
  --accent: var(--accent-light);
  --accent-contrast: var(--accent-contrast-light);
  --crit-text: var(--crit-text-light);
  --crit-bg: var(--crit-bg-light);
  --crit-border: var(--crit-border-light);
  --warn-text: var(--warn-text-light);
  --warn-bg: var(--warn-bg-light);
  --warn-border: var(--warn-border-light);
  --ok-text: var(--ok-text-light);
  --ok-bg: var(--ok-bg-light);
  --ok-border: var(--ok-border-light);
  --info-text: var(--info-text-light);
  --info-bg: var(--info-bg-light);
  --info-border: var(--info-border-light);

  --radius: 0.5rem;
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  --sans: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg-page: var(--bg-page-dark);
    --bg-surface: var(--bg-surface-dark);
    --bg-subtle: var(--bg-subtle-dark);
    --text-primary: var(--text-primary-dark);
    --text-muted: var(--text-muted-dark);
    --border: var(--border-dark);
    --accent: var(--accent-dark);
    --accent-contrast: var(--accent-contrast-dark);
    --crit-text: var(--crit-text-dark);
    --crit-bg: var(--crit-bg-dark);
    --crit-border: var(--crit-border-dark);
    --warn-text: var(--warn-text-dark);
    --warn-bg: var(--warn-bg-dark);
    --warn-border: var(--warn-border-dark);
    --ok-text: var(--ok-text-dark);
    --ok-bg: var(--ok-bg-dark);
    --ok-border: var(--ok-border-dark);
    --info-text: var(--info-text-dark);
    --info-bg: var(--info-bg-dark);
    --info-border: var(--info-border-dark);
  }
}

@supports (color: light-dark(white, black)) {
  :root {
    --bg-page: light-dark(var(--bg-page-light), var(--bg-page-dark));
    --bg-surface: light-dark(var(--bg-surface-light), var(--bg-surface-dark));
    --bg-subtle: light-dark(var(--bg-subtle-light), var(--bg-subtle-dark));
    --text-primary: light-dark(var(--text-primary-light), var(--text-primary-dark));
    --text-muted: light-dark(var(--text-muted-light), var(--text-muted-dark));
    --border: light-dark(var(--border-light), var(--border-dark));
    --accent: light-dark(var(--accent-light), var(--accent-dark));
    --accent-contrast: light-dark(var(--accent-contrast-light), var(--accent-contrast-dark));
    --crit-text: light-dark(var(--crit-text-light), var(--crit-text-dark));
    --crit-bg: light-dark(var(--crit-bg-light), var(--crit-bg-dark));
    --crit-border: light-dark(var(--crit-border-light), var(--crit-border-dark));
    --warn-text: light-dark(var(--warn-text-light), var(--warn-text-dark));
    --warn-bg: light-dark(var(--warn-bg-light), var(--warn-bg-dark));
    --warn-border: light-dark(var(--warn-border-light), var(--warn-border-dark));
    --ok-text: light-dark(var(--ok-text-light), var(--ok-text-dark));
    --ok-bg: light-dark(var(--ok-bg-light), var(--ok-bg-dark));
    --ok-border: light-dark(var(--ok-border-light), var(--ok-border-dark));
    --info-text: light-dark(var(--info-text-light), var(--info-text-dark));
    --info-bg: light-dark(var(--info-bg-light), var(--info-bg-dark));
    --info-border: light-dark(var(--info-border-light), var(--info-border-dark));
  }
}

@media (forced-colors: active) {
  :root {
    --bg-page: Canvas;
    --bg-surface: Canvas;
    --bg-subtle: Canvas;
    --text-primary: CanvasText;
    --text-muted: CanvasText;
    --border: CanvasText;
    --accent: Highlight;
    --accent-contrast: HighlightText;
    --crit-text: CanvasText;
    --crit-bg: Canvas;
    --crit-border: CanvasText;
    --warn-text: CanvasText;
    --warn-bg: Canvas;
    --warn-border: CanvasText;
    --ok-text: CanvasText;
    --ok-bg: Canvas;
    --ok-border: CanvasText;
    --info-text: CanvasText;
    --info-bg: Canvas;
    --info-border: CanvasText;
  }
}

*, *::before, *::after {
  box-sizing: border-box;
}

html {
  font-family: var(--sans);
  background: var(--bg-page);
  color: var(--text-primary);
  accent-color: var(--accent);
  scrollbar-color: var(--border) var(--bg-page);
}

body {
  margin: 0;
  line-height: 1.5;
  min-block-size: 100dvb;
  display: flex;
  flex-direction: column;
}

.visually-hidden {
  position: absolute;
  inline-size: 1px;
  block-size: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

.skip-link:focus {
  position: fixed;
  inset-block-start: 0.75rem;
  inset-inline-start: 0.75rem;
  z-index: 50;
  inline-size: auto;
  block-size: auto;
  clip-path: none;
  padding: 0.5rem 0.875rem;
  background: var(--accent);
  color: var(--accent-contrast);
  border-radius: var(--radius);
  text-decoration: none;
  font-weight: 600;
}

:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.container {
  inline-size: min(100% - 2rem, 80rem);
  margin-inline: auto;
}

.site-header {
  background: var(--bg-surface);
  border-block-end: 1px solid var(--border);
  padding-block: 1rem;
}

.header-row {
  display: flex;
  flex-wrap: wrap;
  align-items: safe center;
  justify-content: space-between;
  gap: 1rem;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.brand-mark {
  flex: none;
  display: grid;
  place-items: center;
  inline-size: 2.25rem;
  block-size: 2.25rem;
  border-radius: var(--radius);
  border: 1px solid var(--accent);
  background: var(--info-bg);
  color: var(--accent);
  font-family: var(--mono);
  font-weight: 700;
  font-size: 0.875rem;
}

.brand h1 {
  margin: 0;
  font-size: 1.25rem;
  line-height: 1.2;
}

.brand p {
  margin: 0.125rem 0 0;
  font-size: 0.875rem;
  color: var(--text-muted);
}

.header-links {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.pill-link {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.375rem 0.75rem;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--bg-surface);
  color: var(--text-primary);
  text-decoration: none;
  font-size: 0.8125rem;
  font-weight: 500;
  min-block-size: 32px;
}

.pill-link:hover {
  border-color: var(--accent);
  color: var(--accent);
}

main {
  flex: 1;
  padding-block: 1.5rem 2.5rem;
}

.meta-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 1.5rem;
  padding: 0.75rem 1rem;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  font-size: 0.8125rem;
  color: var(--text-muted);
  margin-block-end: 1.25rem;
}

.meta-strip strong {
  color: var(--text-primary);
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(13.5rem, 1fr));
  gap: 0.875rem;
  margin-block-end: 1.5rem;
}

.kpi-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.kpi-label {
  font-size: 0.8125rem;
  color: var(--text-muted);
  font-weight: 500;
}

.kpi-value {
  font-size: 1.5rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}

.kpi-sub {
  font-size: 0.75rem;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.tablist {
  display: flex;
  overflow-x: auto;
  border-block-end: 1px solid var(--border);
  gap: 0.25rem;
  margin-block-end: 1.25rem;
  scrollbar-gutter: stable;
}

.tab-btn {
  flex: none;
  position: relative;
  border: 0;
  background: transparent;
  color: var(--text-muted);
  font: inherit;
  font-size: 0.9375rem;
  font-weight: 500;
  padding: 0.6875rem 1rem;
  cursor: pointer;
  min-block-size: 42px;
  white-space: nowrap;
}

.tab-btn:hover {
  color: var(--text-primary);
}

.tab-btn[aria-selected="true"] {
  color: var(--accent);
}

.tab-btn[aria-selected="true"]::after {
  content: "";
  position: absolute;
  inset: auto 0 0;
  border-block-end: 3px solid var(--accent);
}

.panel-inner {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem;
}

.panel-inner h2 {
  margin: 0 0 0.375rem;
  font-size: 1.125rem;
}

.panel-lead {
  margin: 0 0 1rem;
  color: var(--text-muted);
  font-size: 0.875rem;
}

.controls-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: flex-end;
  padding: 0.875rem;
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  margin-block-end: 1rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.8125rem;
}

.field label {
  color: var(--text-muted);
  font-weight: 500;
}

.field input,
.field select {
  font: inherit;
  font-size: 0.875rem;
  padding: 0.375rem 0.625rem;
  border: 1px solid var(--border);
  border-radius: calc(var(--radius) - 2px);
  background: var(--bg-surface);
  color: var(--text-primary);
  min-block-size: 34px;
}

.preset-group {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
}

.btn-preset {
  font: inherit;
  font-size: 0.8125rem;
  padding: 0.375rem 0.625rem;
  border: 1px solid var(--border);
  border-radius: calc(var(--radius) - 2px);
  background: var(--bg-surface);
  color: var(--text-primary);
  cursor: pointer;
  min-block-size: 34px;
}

.btn-preset[aria-pressed="true"] {
  border-color: var(--accent);
  background: var(--info-bg);
  color: var(--accent);
  font-weight: 600;
}

.sim-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 1.5rem;
  font-size: 0.8125rem;
  margin-block-end: 1rem;
  padding: 0.625rem 0.875rem;
  border: 1px solid var(--info-border);
  background: var(--info-bg);
  color: var(--info-text);
  border-radius: calc(var(--radius) - 2px);
}

.sim-summary strong {
  font-variant-numeric: tabular-nums;
}

.table-wrapper {
  overflow: auto;
  max-inline-size: 100%;
  max-block-size: min(560px, 72vh);
  border: 1px solid var(--border);
  border-radius: calc(var(--radius) - 2px);
  container-type: inline-size;
  background: var(--bg-surface);
}

table {
  inline-size: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-size: 0.84rem;
}

caption {
  text-align: start;
  padding: 0.625rem 0.75rem;
  font-weight: 600;
  font-size: 0.875rem;
  color: var(--text-muted);
  background: var(--bg-subtle);
  border-block-end: 1px solid var(--border);
}

thead {
  position: sticky;
  inset-block-start: 0;
  z-index: 2;
  background: var(--bg-subtle);
}

th,
td {
  padding: 0.5625rem 0.75rem;
  border-block-end: 1px solid var(--border);
  text-align: start;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

th[scope="col"]:has(> button) {
  padding: 0;
}

.sort-btn {
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.375rem;
  inline-size: 100%;
  min-block-size: 38px;
  padding: 0.5625rem 0.75rem;
  border: 0;
  background: transparent;
  color: var(--text-primary);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
  text-align: start;
}

.sort-btn:hover {
  color: var(--accent);
}

.sort-icon {
  font-size: 0.75rem;
  color: var(--text-muted);
}

th[aria-sort="ascending"] .sort-icon::after {
  content: "▲";
  color: var(--accent);
}

th[aria-sort="descending"] .sort-icon::after {
  content: "▼";
  color: var(--accent);
}

th:not([aria-sort]) .sort-icon::after {
  content: "↕";
}

tbody tr:hover {
  background: var(--bg-subtle);
}

tbody th[scope="row"] {
  position: sticky;
  inset-inline-start: 0;
  z-index: 1;
  background: var(--bg-surface);
  font-family: var(--mono);
  font-weight: 600;
}

tbody tr:hover th[scope="row"] {
  background: var(--bg-subtle);
}

.mono {
  font-family: var(--mono);
}

.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.125rem 0.5rem;
  border-radius: 999px;
  border: 1px solid var(--border);
  font-size: 0.75rem;
  font-weight: 600;
}

.badge-critical {
  color: var(--crit-text);
  background: var(--crit-bg);
  border-color: var(--crit-border);
}

.badge-warning {
  color: var(--warn-text);
  background: var(--warn-bg);
  border-color: var(--warn-border);
}

.badge-ok {
  color: var(--ok-text);
  background: var(--ok-bg);
  border-color: var(--ok-border);
}

.badge-info {
  color: var(--info-text);
  background: var(--info-bg);
  border-color: var(--info-border);
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr));
  gap: 1rem;
  margin-block-end: 1.25rem;
}

.chart-box {
  border: 1px solid var(--border);
  border-radius: calc(var(--radius) - 2px);
  padding: 1rem;
  background: var(--bg-page);
}

.chart-box h3 {
  margin: 0 0 0.75rem;
  font-size: 0.9375rem;
}

.bar-row {
  display: grid;
  grid-template-columns: 7.5rem 1fr 4.5rem;
  gap: 0.5rem;
  align-items: center;
  margin-block-end: 0.5rem;
  font-size: 0.8125rem;
}

.bar-track {
  block-size: 0.75rem;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--bg-surface);
  overflow: clip;
}

.bar-fill {
  block-size: 100%;
  background: var(--accent);
}

.bar-fill-crit {
  background: var(--crit-border);
}

.bar-fill-warn {
  background: var(--warn-border);
}

.bar-fill-ok {
  background: var(--ok-border);
}

pre.code-block {
  margin: 0.5rem 0 1rem;
  padding: 0.875rem 1rem;
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: calc(var(--radius) - 2px);
  overflow-x: auto;
  font-family: var(--mono);
  font-size: 0.8125rem;
  line-height: 1.5;
}

.kv-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
  gap: 0.75rem;
  margin-block-end: 1.25rem;
}

.kv-item {
  border: 1px solid var(--border);
  border-radius: calc(var(--radius) - 2px);
  padding: 0.75rem;
  background: var(--bg-page);
}

.kv-key {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.kv-val {
  font-family: var(--mono);
  font-size: 0.875rem;
  font-weight: 600;
  word-break: break-all;
}

@container (width < 640px) {
  table, thead, tbody, tr, th, td {
    display: block;
  }

  thead {
    display: none;
  }

  tbody tr {
    margin-block-end: 0.875rem;
    border: 1px solid var(--border);
    border-radius: calc(var(--radius) - 2px);
  }

  tbody th[scope="row"] {
    position: sticky;
    inset-block-start: 0;
    background: var(--bg-subtle);
    border-block-end: 1px solid var(--border);
  }

  td {
    display: flex;
    justify-content: space-between;
    gap: 0.75rem;
    white-space: normal;
  }

  td::before {
    content: attr(data-label) ": ";
    font-weight: 600;
    color: var(--text-muted);
  }
}

.site-footer {
  border-block-start: 1px solid var(--border);
  background: var(--bg-surface);
  padding-block: 1rem;
  font-size: 0.8125rem;
  color: var(--text-muted);
}

.site-footer a {
  color: var(--accent);
}
"""

APP_JS = """\
(function () {
  "use strict";

  const BLOCKS_PER_DAY = 7160;
  const BLOCKS_PER_YEAR = 2613400;
  const BPS_DENOMINATOR = 10000n;
  const ETH_DEDUCTED_DIGITS = 100000n;
  const DEFAULT_EB_ETH = 32n;
  const WEI_PER_ETH = 1e18;
  const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });

  let feedData = null;
  let simulatedNetFeeWei = 3366600000n;

  function statusMeta(status) {
    switch (status) {
      case "liquidatable": return { icon: "⛔", label: "Liquidatable", cls: "badge-critical" };
      case "critical": return { icon: "⚠", label: "Critical (<7d)", cls: "badge-critical" };
      case "warning": return { icon: "▲", label: "Warning (<30d)", cls: "badge-warning" };
      case "elevated": return { icon: "●", label: "Elevated (<90d)", cls: "badge-info" };
      case "zero_burn": return { icon: "∞", label: "Zero burn", cls: "badge-ok" };
      default: return { icon: "✓", label: "Healthy", cls: "badge-ok" };
    }
  }

  function opSeverityMeta(sev) {
    switch (sev) {
      case "critical": return { icon: "⛔", label: "Critical", cls: "badge-critical" };
      case "warning": return { icon: "▲", label: "Warning", cls: "badge-warning" };
      case "info": return { icon: "●", label: "Info", cls: "badge-info" };
      default: return { icon: "✓", label: "OK", cls: "badge-ok" };
    }
  }

  function shortAddr(addr) {
    if (!addr || addr.length < 12) return addr || "-";
    return addr.slice(0, 6) + "…" + addr.slice(-4);
  }

  function ebToVUnits(ebEth, validatorCount) {
    const eb = BigInt(ebEth || 0);
    if (eb <= 0n) return BigInt(validatorCount || 0) * BPS_DENOMINATOR;
    return (eb * BPS_DENOMINATOR - 1n) / DEFAULT_EB_ETH + 1n;
  }

  function simulateEthCluster(cluster, netFeeWei, ltpBlocks, minCollateralWei) {
    const vUnits = ebToVUnits(cluster.effectiveBalanceEth, cluster.validatorCount);
    const opSum = cluster.operatorFeesWei.reduce((acc, f) => acc + BigInt(f), 0n);
    const rate = opSum + netFeeWei;
    const burn = (rate * vUnits) / BPS_DENOMINATOR;
    const ratePacked = rate / ETH_DEDUCTED_DIGITS;
    const dynamicThreshold = ((BigInt(ltpBlocks) * ratePacked * vUnits) / BPS_DENOMINATOR) * ETH_DEDUCTED_DIGITS;
    const threshold = dynamicThreshold > minCollateralWei ? dynamicThreshold : minCollateralWei;
    const bal = BigInt(cluster.assessment.balanceWei);
    if (burn === 0n) return { runwayDays: null, annualEth: 0, liquidatable: false, status: "zero_burn" };
    if (bal < threshold) return { runwayDays: 0, annualEth: Number(burn * BigInt(BLOCKS_PER_YEAR)) / WEI_PER_ETH, liquidatable: true, status: "liquidatable" };
    const blocks = (bal - threshold) / burn;
    const days = Number(blocks) / BLOCKS_PER_DAY;
    let status = "healthy";
    if (days < 7) status = "critical";
    else if (days < 30) status = "warning";
    else if (days < 90) status = "elevated";
    return { runwayDays: days, annualEth: Number(burn * BigInt(BLOCKS_PER_YEAR)) / WEI_PER_ETH, liquidatable: false, status };
  }

  function makeBadge(meta) {
    const span = document.createElement("span");
    span.className = "badge " + meta.cls;
    const icon = document.createElement("span");
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = meta.icon;
    const text = document.createElement("span");
    text.textContent = meta.label;
    span.append(icon, text);
    return span;
  }

  function initTabs() {
    const tabs = Array.from(document.querySelectorAll("[data-tab-target]"));
    const panels = Array.from(document.querySelectorAll("[role='tabpanel']"));

    function selectTab(targetTab, moveFocus) {
      for (const tab of tabs) {
        const active = tab === targetTab;
        tab.setAttribute("aria-selected", active ? "true" : "false");
        tab.tabIndex = active ? 0 : -1;
      }
      for (const panel of panels) {
        const match = panel.id === targetTab.dataset.tabTarget;
        if (match) {
          panel.removeAttribute("hidden");
          panel.tabIndex = 0;
        } else {
          panel.setAttribute("hidden", "until-found");
          panel.removeAttribute("tabindex");
        }
      }
      if (moveFocus) targetTab.focus();
    }

    tabs.forEach((tab, idx) => {
      tab.tabIndex = tab.getAttribute("aria-selected") === "true" ? 0 : -1;
      tab.addEventListener("click", () => selectTab(tab, false));
      tab.addEventListener("keydown", (e) => {
        let next = null;
        if (e.key === "ArrowRight") next = tabs[(idx + 1) % tabs.length];
        else if (e.key === "ArrowLeft") next = tabs[(idx - 1 + tabs.length) % tabs.length];
        else if (e.key === "Home") next = tabs[0];
        else if (e.key === "End") next = tabs[tabs.length - 1];
        if (next) {
          e.preventDefault();
          selectTab(next, true);
        }
      });
    });

    panels.forEach((panel) => {
      panel.addEventListener("beforematch", () => {
        const ownerTab = tabs.find((t) => t.dataset.tabTarget === panel.id);
        if (ownerTab) selectTab(ownerTab, false);
      });
    });
  }

  function initSortableTable(tableId) {
    const table = document.getElementById(tableId);
    const status = document.getElementById("sort-status");
    if (!table) return;

    function sortBy(button) {
      const th = button.closest("th");
      const tbody = table.tBodies[0];
      const direction = th.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
      for (const header of table.tHead.rows[0].cells) header.removeAttribute("aria-sort");
      th.setAttribute("aria-sort", direction);

      const index = th.cellIndex;
      const type = th.dataset.type || "text";
      const factor = direction === "ascending" ? 1 : -1;
      const rows = Array.from(tbody.rows);
      const val = (row) => row.cells[index].dataset.value ?? row.cells[index].textContent.trim();
      rows.sort((a, b) => {
        if (type === "number") {
          const na = Number(val(a));
          const nb = Number(val(b));
          return factor * (na - nb);
        }
        return factor * collator.compare(val(a), val(b));
      });
      for (const row of rows) {
        if (typeof tbody.moveBefore === "function") tbody.moveBefore(row, null);
        else tbody.appendChild(row);
      }
      if (status) status.textContent = "Sorted by " + button.textContent.trim() + ", " + direction + ", " + rows.length + " rows";
    }

    table.addEventListener("command", (e) => {
      if (e.command === "--sort") sortBy(e.source);
    });
    if (!("commandForElement" in HTMLButtonElement.prototype)) {
      for (const btn of table.tHead.querySelectorAll("button[command='--sort']")) {
        btn.addEventListener("click", () => sortBy(btn));
      }
    }
  }

  function renderBars(containerId, items, fillClass) {
    const el = document.getElementById(containerId);
    if (!el) return;
    el.innerHTML = "";
    const maxVal = Math.max(1, ...items.map((x) => x.value));
    for (const item of items) {
      const row = document.createElement("div");
      row.className = "bar-row";
      const label = document.createElement("span");
      label.textContent = item.label;
      const track = document.createElement("div");
      track.className = "bar-track";
      track.setAttribute("role", "img");
      track.setAttribute("aria-label", item.label + ": " + item.display);
      const fill = document.createElement("div");
      fill.className = "bar-fill " + (item.cls || fillClass || "");
      fill.style.inlineSize = Math.min(100, (item.value / maxVal) * 100).toFixed(1) + "%";
      track.appendChild(fill);
      const num = document.createElement("span");
      num.className = "mono";
      num.style.textAlign = "end";
      num.textContent = item.display;
      row.append(label, track, num);
      el.appendChild(row);
    }
  }

  function renderClusters() {
    if (!feedData) return;
    const railFilter = document.getElementById("filter-rail").value;
    const statusFilter = document.getElementById("filter-status").value;
    const search = document.getElementById("filter-search").value.trim().toLowerCase();

    const p = feedData.protocolParams;
    const baseNetFee = BigInt(p.ethNetworkFeeWei);
    const ltpEth = Number(p.ethLiquidationThresholdBlocks);
    const minColEth = BigInt(p.ethMinimumLiquidationCollateralWei);

    let totalAnnualDeltaEth = 0;
    const deltas = [];
    const tbody = document.getElementById("clusters-tbody");
    tbody.innerHTML = "";

    const rows = [];
    for (const c of feedData.clusters) {
      let sim = null;
      if (c.rail === "eth") {
        sim = simulateEthCluster(c, simulatedNetFeeWei, ltpEth, minColEth);
        totalAnnualDeltaEth += sim.annualEth - c.assessment.annualBurnFormatted;
        if (c.assessment.runwayDays !== null && sim.runwayDays !== null) {
          deltas.push(sim.runwayDays - c.assessment.runwayDays);
        }
      }
      if (railFilter !== "all" && c.rail !== railFilter) continue;
      if (statusFilter === "under30" && !["liquidatable", "critical", "warning"].includes(c.assessment.status)) continue;
      if (statusFilter === "under7" && !["liquidatable", "critical"].includes(c.assessment.status)) continue;
      if (statusFilter === "oprisk" && c.operatorRiskAlertCount === 0) continue;
      if (search) {
        const hay = (c.id + " " + c.ownerAddress + " " + c.operators.join(",")).toLowerCase();
        if (!hay.includes(search)) continue;
      }
      rows.push({ c, sim });
    }

    const shown = rows.slice(0, 150);
    for (const { c, sim } of shown) {
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.scope = "row";
      th.dataset.value = String(c.id);
      th.textContent = "#" + c.id;

      const tdRail = document.createElement("td");
      tdRail.dataset.label = "Rail";
      tdRail.dataset.value = c.rail;
      tdRail.appendChild(makeBadge(
        c.rail === "eth"
          ? { icon: "Ξ", label: "ETH v2", cls: "badge-info" }
          : { icon: "S", label: "Legacy SSV", cls: "badge-warning" }
      ));

      const tdStatus = document.createElement("td");
      tdStatus.dataset.label = "Status";
      tdStatus.dataset.value = c.assessment.status;
      tdStatus.appendChild(makeBadge(statusMeta(c.assessment.status)));

      const tdOwner = document.createElement("td");
      tdOwner.dataset.label = "Owner";
      tdOwner.className = "mono";
      tdOwner.dataset.value = c.ownerAddress;
      tdOwner.title = c.ownerAddress;
      tdOwner.textContent = shortAddr(c.ownerAddress);

      const tdEb = document.createElement("td");
      tdEb.dataset.label = "Eff. Balance";
      tdEb.dataset.value = String(c.effectiveBalanceEth);
      tdEb.textContent = c.effectiveBalanceEth.toLocaleString() + " ETH";

      const tdBal = document.createElement("td");
      tdBal.dataset.label = "Balance";
      tdBal.dataset.value = String(c.assessment.balanceFormatted);
      tdBal.textContent = c.assessment.balanceFormatted.toFixed(4) + " " + c.assessment.asset;

      const tdRun = document.createElement("td");
      tdRun.dataset.label = "Runway";
      const rd = c.assessment.runwayDays;
      tdRun.dataset.value = rd === null ? "999999" : String(rd);
      tdRun.textContent = rd === null ? "∞" : rd.toFixed(2) + " d";

      const tdSim = document.createElement("td");
      tdSim.dataset.label = "Sim Runway";
      if (sim && sim.runwayDays !== null && rd !== null) {
        const rawDiff = sim.runwayDays - rd;
        const diff = Math.abs(rawDiff) < 0.005 ? 0 : rawDiff;
        const sign = diff > 0 ? "+" : "";
        tdSim.dataset.value = String(sim.runwayDays);
        tdSim.textContent = sim.runwayDays.toFixed(2) + " d (" + sign + diff.toFixed(2) + ")";
      } else {
        tdSim.dataset.value = "-1";
        tdSim.textContent = c.rail === "ssv" ? "Fixed SSV rail" : "∞";
      }

      const tdOps = document.createElement("td");
      tdOps.dataset.label = "Operators";
      tdOps.className = "mono";
      tdOps.dataset.value = String(c.operatorRiskAlertCount);
      tdOps.textContent = c.operators.join(", ") + (c.operatorRiskAlertCount > 0 ? " (!)" : "");

      tr.append(th, tdRail, tdStatus, tdOwner, tdEb, tdBal, tdRun, tdSim, tdOps);
      tbody.appendChild(tr);
    }

    deltas.sort((a, b) => a - b);
    const rawMedDelta = deltas.length ? deltas[Math.floor(deltas.length / 2)] : 0;
    const medDelta = Math.abs(rawMedDelta) < 0.005 ? 0 : rawMedDelta;
    const cleanAnnualDelta = Math.abs(totalAnnualDeltaEth) < 0.0005 ? 0 : totalAnnualDeltaEth;
    const feeDiffPct = baseNetFee > 0n ? Number((simulatedNetFeeWei - baseNetFee) * 10000n / baseNetFee) / 100 : 0;
    const simBox = document.getElementById("sim-summary");
    simBox.innerHTML =
      "<span>Simulated ethNetworkFee: <strong>" + simulatedNetFeeWei.toString() + " wei</strong> (" + (feeDiffPct >= 0 ? "+" : "") + feeDiffPct.toFixed(2) + "% vs on-chain)</span>" +
      "<span>Median ETH runway delta: <strong>" + (medDelta >= 0 ? "+" : "") + medDelta.toFixed(2) + " d</strong></span>" +
      "<span>Annual ETH cost delta (all ETH clusters): <strong>" + (cleanAnnualDelta >= 0 ? "+" : "") + cleanAnnualDelta.toFixed(3) + " ETH/yr</strong></span>" +
      "<span>Showing <strong>" + shown.length + "</strong> of <strong>" + rows.length + "</strong> matching clusters</span>";
  }

  function renderOperators() {
    if (!feedData) return;
    const onlyFlagged = document.getElementById("op-filter-flagged").checked;
    const search = document.getElementById("op-filter-search").value.trim().toLowerCase();
    const tbody = document.getElementById("operators-tbody");
    tbody.innerHTML = "";
    const filtered = feedData.operators.filter((op) => {
      if (onlyFlagged && op.severity === "ok") return false;
      if (search) {
        const hay = (op.id + " " + op.name + " " + op.elClient + " " + op.clClient + " " + op.riskFlags.join(" ")).toLowerCase();
        if (!hay.includes(search)) return false;
      }
      return true;
    });
    for (const op of filtered.slice(0, 150)) {
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.scope = "row";
      th.dataset.value = String(op.id);
      th.textContent = "#" + op.id;

      const tdName = document.createElement("td");
      tdName.dataset.label = "Operator";
      tdName.dataset.value = op.name;
      tdName.textContent = op.name;

      const tdSev = document.createElement("td");
      tdSev.dataset.label = "Severity";
      tdSev.dataset.value = op.severity;
      tdSev.appendChild(makeBadge(opSeverityMeta(op.severity)));

      const tdVals = document.createElement("td");
      tdVals.dataset.label = "Validators";
      tdVals.dataset.value = String(op.validatorsCount);
      tdVals.textContent = op.validatorsCount.toLocaleString() + " (" + op.capacityPct.toFixed(1) + "%)";

      const td24 = document.createElement("td");
      td24.dataset.label = "Perf 24h";
      td24.dataset.value = String(op.performance24h ?? -1);
      td24.textContent = op.performance24h === null ? "-" : op.performance24h.toFixed(2) + "%";

      const td30 = document.createElement("td");
      td30.dataset.label = "Perf 30d";
      td30.dataset.value = String(op.performance30d ?? -1);
      td30.textContent = op.performance30d === null ? "-" : op.performance30d.toFixed(2) + "%";

      const tdFee = document.createElement("td");
      tdFee.dataset.label = "Fee Decl.";
      tdFee.dataset.value = op.feeDeclaration.state;
      tdFee.textContent = op.feeDeclaration.state === "none"
        ? "None"
        : op.feeDeclaration.state + (op.feeDeclaration.deltaPct !== null ? " (" + (op.feeDeclaration.deltaPct > 0 ? "+" : "") + op.feeDeclaration.deltaPct + "%)" : "");

      const tdClients = document.createElement("td");
      tdClients.dataset.label = "EL / CL";
      tdClients.dataset.value = op.elClient + "/" + op.clClient;
      tdClients.textContent = op.elClient + " / " + op.clClient;

      tr.append(th, tdName, tdSev, tdVals, td24, td30, tdFee, tdClients);
      tbody.appendChild(tr);
    }
  }

  function renderMetaAndCharts() {
    const s = feedData.summary;
    const ns = feedData.networkStats;
    const p = feedData.protocolParams;
    const conc = feedData.concentration;

    document.getElementById("meta-block").textContent = Number(feedData.sources.blockNumber).toLocaleString();
    document.getElementById("meta-time").textContent = feedData.generatedAt;
    document.getElementById("meta-version").textContent = p.version;
    document.getElementById("meta-verify").textContent = s.crossChecksPassed + " exact";

    document.getElementById("kpi-active").textContent = ns.totalActiveClusters.toLocaleString();
    document.getElementById("kpi-active-sub").textContent = ns.ethClusters + " ETH v2 · " + ns.ssvClusters + " legacy SSV";
    document.getElementById("kpi-crit").textContent = String(s.clustersCriticalUnder7d);
    document.getElementById("kpi-crit-sub").textContent = s.clustersLiquidatable + " liquidatable · " + s.ssvUnder7d + " legacy SSV";
    document.getElementById("kpi-warn").textContent = String(s.clustersWarningUnder30d);
    document.getElementById("kpi-warn-sub").textContent = s.atRiskEffectiveBalanceEth30d.toLocaleString() + " ETH EB exposed";
    document.getElementById("kpi-ops").textContent = String(s.operatorsWithFlags);
    document.getElementById("kpi-ops-sub").textContent = s.operatorsPerfBelow98 + " <98% 30d · " + s.operatorsDeclaredFee + " fee decl · " + s.operatorsNearCapacity + " >=90% cap";
    document.getElementById("kpi-dip62").textContent = s.dip62AnnualEthSavedAllClusters.toFixed(2) + " ETH/yr";
    document.getElementById("kpi-dip62-sub").textContent = "Median +" + s.dip62MedianRunwayGainDays.toFixed(2) + " d runway under DIP-62";

    const buckets = { liq: 0, d7: 0, d30: 0, d90: 0, ok: 0 };
    for (const c of feedData.clusters) {
      const st = c.assessment.status;
      if (st === "liquidatable") buckets.liq++;
      else if (st === "critical") buckets.d7++;
      else if (st === "warning") buckets.d30++;
      else if (st === "elevated") buckets.d90++;
      else buckets.ok++;
    }
    renderBars("chart-runway-buckets", [
      { label: "Liquidatable", value: buckets.liq, display: String(buckets.liq), cls: "bar-fill-crit" },
      { label: "< 7 days", value: buckets.d7, display: String(buckets.d7), cls: "bar-fill-crit" },
      { label: "7 to 30 days", value: buckets.d30, display: String(buckets.d30), cls: "bar-fill-warn" },
      { label: "30 to 90 days", value: buckets.d90, display: String(buckets.d90) },
      { label: "90+ / zero burn", value: buckets.ok, display: String(buckets.ok), cls: "bar-fill-ok" },
    ]);

    renderBars("chart-el-clients", Object.entries(conc.elClients).slice(0, 8).map(([k, v]) => ({ label: k, value: v, display: v.toFixed(1) + "%" })));
    renderBars("chart-cl-clients", Object.entries(conc.clClients).slice(0, 8).map(([k, v]) => ({ label: k, value: v, display: v.toFixed(1) + "%" })));

    document.getElementById("conc-hhi").textContent = String(conc.hhi);
    document.getElementById("conc-eff").textContent = String(conc.effectiveOperatorCount);
    document.getElementById("conc-top5").textContent = conc.top5SharePct + "%";
    document.getElementById("conc-top10").textContent = conc.top10SharePct + "%";

    const paramKv = document.getElementById("params-kv");
    paramKv.innerHTML = "";
    const entries = [
      ["SSVNetworkViews", p.contract],
      ["ethNetworkFee", p.ethNetworkFeeWei + " wei / blk / 32 ETH"],
      ["DIP-62 proposed fee", s.dip62ProposedEthNetworkFeeWei + " wei / blk / 32 ETH"],
      ["ssvNetworkFee (fixed)", p.ssvNetworkFeeWei + " wei / blk / val"],
      ["ETH LTP / MLC", p.ethLiquidationThresholdBlocks + " blks / " + p.ethMinimumLiquidationCollateralWei + " wei"],
      ["SSV LTP / MLC", p.ssvLiquidationThresholdBlocks + " blks / " + p.ssvMinimumLiquidationCollateralWei + " wei"],
      ["Operator fee cap (ETH)", p.maximumOperatorEthFeeWei + " wei"],
      ["Fee increase limit", p.operatorFeeIncreaseLimitBps + " bps"],
      ["Validators / operator", String(p.validatorsPerOperatorLimit)],
      ["Network validators", String(p.networkValidatorsCount)],
      ["Total staked SSV", (Number(BigInt(p.totalStakedSsvWei)) / 1e18).toLocaleString(undefined, { maximumFractionDigits: 0 }) + " SSV"],
      ["Staking ETH pool", (Number(BigInt(p.stakingEthPoolBalanceWei)) / 1e18).toFixed(2) + " ETH"],
    ];
    for (const [k, v] of entries) {
      const box = document.createElement("div");
      box.className = "kv-item";
      box.innerHTML = "<div class='kv-key'></div><div class='kv-val'></div>";
      box.children[0].textContent = k;
      box.children[1].textContent = v;
      paramKv.appendChild(box);
    }

    const ccBody = document.getElementById("crosscheck-tbody");
    ccBody.innerHTML = "";
    for (const cc of feedData.onChainCrossChecks) {
      const tr = document.createElement("tr");
      if (cc.error) {
        const thErr = document.createElement("th");
        thErr.scope = "row";
        thErr.textContent = "#" + cc.clusterDbId;
        const tdErr = document.createElement("td");
        tdErr.colSpan = 4;
        tdErr.textContent = "RPC error: " + cc.error;
        tr.append(thErr, tdErr);
      } else {
        const th = document.createElement("th");
        th.scope = "row";
        th.textContent = "#" + cc.clusterDbId;
        const td1 = document.createElement("td");
        td1.dataset.label = "Rail";
        td1.textContent = cc.rail.toUpperCase();
        const td2 = document.createElement("td");
        td2.dataset.label = "Computed burn";
        td2.className = "mono";
        td2.textContent = cc.computedBurnRateWei;
        const td3 = document.createElement("td");
        td3.dataset.label = "On-chain burn";
        td3.className = "mono";
        td3.textContent = cc.onChainBurnRateWei;
        const td4 = document.createElement("td");
        td4.dataset.label = "Exact match";
        td4.appendChild(makeBadge(cc.burnRateExactMatch
          ? { icon: "✓", label: "Exact 0-wei diff", cls: "badge-ok" }
          : { icon: "⚠", label: "Drift", cls: "badge-warning" }));
        tr.append(th, td1, td2, td3, td4);
      }
      ccBody.appendChild(tr);
    }

    const simInput = document.getElementById("sim-fee-input");
    simulatedNetFeeWei = BigInt(p.ethNetworkFeeWei);
    simInput.value = p.ethNetworkFeeWei;
  }

  function wireControls() {
    const simInput = document.getElementById("sim-fee-input");
    const presetBtns = Array.from(document.querySelectorAll("[data-fee-preset]"));

    function setFee(valStr) {
      const clean = (valStr || "").replace(/[^0-9]/g, "");
      if (!clean) return;
      simulatedNetFeeWei = BigInt(clean);
      simInput.value = clean;
      for (const b of presetBtns) b.setAttribute("aria-pressed", b.dataset.feePreset === clean ? "true" : "false");
      renderClusters();
    }

    for (const btn of presetBtns) {
      btn.addEventListener("click", () => setFee(btn.dataset.feePreset));
    }
    simInput.addEventListener("input", () => {
      if (/^\\d+$/.test(simInput.value.trim())) setFee(simInput.value.trim());
    });
    document.getElementById("filter-rail").addEventListener("change", renderClusters);
    document.getElementById("filter-status").addEventListener("change", renderClusters);
    document.getElementById("filter-search").addEventListener("input", renderClusters);
    document.getElementById("op-filter-flagged").addEventListener("change", renderOperators);
    document.getElementById("op-filter-search").addEventListener("input", renderOperators);
  }

  function hydrate(data) {
    feedData = data;
    renderMetaAndCharts();
    renderClusters();
    renderOperators();
  }

  async function boot() {
    initTabs();
    initSortableTable("clusters-table");
    initSortableTable("operators-table");
    wireControls();

    const embeddedEl = document.getElementById("embedded-feed");
    if (embeddedEl && embeddedEl.textContent.trim()) {
      try {
        hydrate(JSON.parse(embeddedEl.textContent));
      } catch (_err) {
        // Ignore embedded parse issues and try fetch below.
      }
    }
    if (location.protocol === "http:" || location.protocol === "https:") {
      try {
        const res = await fetch("./feed.json", { cache: "no-store" });
        if (res.ok) hydrate(await res.json());
      } catch (_err) {
        // Keep embedded snapshot if offline.
      }
    }
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
"""


def render_dashboard_html(feed: dict[str, Any]) -> str:
    """Render index.html with an embedded snapshot fallback safe for script inclusion."""
    safe_json = json.dumps(feed, separators=(",", ":")).replace("</", "<\\/")
    cur_fee = feed["protocolParams"]["ethNetworkFeeWei"]
    dip62_fee = feed["summary"]["dip62ProposedEthNetworkFeeWei"]
    stress_fee = str((int(cur_fee) * 110) // 100)

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230369a1'/%3E%3Ctext x='16' y='21' font-family='monospace' font-size='13' font-weight='700' text-anchor='middle' fill='white'%3ESSV%3C/text%3E%3C/svg%3E">
  <title>ssv-runway-watch · SSV Network Dual-Rail Runway &amp; Operator Risk Monitor</title>
  <link rel="stylesheet" href="./styles.css">
</head>
<body>
  <a href="#main-heading" class="skip-link visually-hidden">Skip to main content</a>
  <div id="sort-status" role="status" class="visually-hidden"></div>

  <header class="site-header">
    <div class="container header-row">
      <div class="brand">
        <div class="brand-mark" aria-hidden="true">SSV</div>
        <div>
          <h1 id="main-heading" tabindex="-1">ssv-runway-watch</h1>
          <p>Open-source dual-rail (ETH v2 &amp; legacy SSV) cluster runway monitor, DIP-62 fee simulator, CLI, and Prometheus exporter</p>
        </div>
      </div>
      <nav aria-label="External links" class="header-links">
        <a class="pill-link" href="./feed.json">feed.json</a>
        <a class="pill-link" href="./metrics.prom">metrics.prom</a>
        <a class="pill-link" href="https://github.com/baijl9924/ssv-runway-watch">GitHub (MIT)</a>
      </nav>
    </div>
  </header>

  <main class="container">
    <div class="meta-strip" aria-label="Snapshot metadata">
      <span>Mainnet block: <strong id="meta-block">-</strong></span>
      <span>Generated (UTC): <strong id="meta-time">-</strong></span>
      <span>Contract version: <strong id="meta-version">-</strong></span>
      <span>SSVNetworkViews burn check: <strong id="meta-verify">-</strong></span>
    </div>

    <section aria-label="Key metrics" class="kpi-grid">
      <div class="kpi-card">
        <span class="kpi-label">Active clusters</span>
        <span class="kpi-value" id="kpi-active">-</span>
        <span class="kpi-sub" id="kpi-active-sub">Loading…</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Critical (&lt; 7d / liquidatable)</span>
        <span class="kpi-value" id="kpi-crit">-</span>
        <span class="kpi-sub" id="kpi-crit-sub">Loading…</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Warning (&lt; 30d runway)</span>
        <span class="kpi-value" id="kpi-warn">-</span>
        <span class="kpi-sub" id="kpi-warn-sub">Loading…</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Flagged active operators</span>
        <span class="kpi-value" id="kpi-ops">-</span>
        <span class="kpi-sub" id="kpi-ops-sub">Loading…</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">DIP-62 annual savings</span>
        <span class="kpi-value" id="kpi-dip62">-</span>
        <span class="kpi-sub" id="kpi-dip62-sub">Loading…</span>
      </div>
    </section>

    <div role="tablist" aria-label="Dashboard sections" class="tablist">
      <button type="button" role="tab" class="tab-btn" id="tab-clusters" aria-selected="true" data-tab-target="panel-clusters">Cluster Runway &amp; DIP-62</button>
      <button type="button" role="tab" class="tab-btn" id="tab-operators" aria-selected="false" data-tab-target="panel-operators">Operator Risk</button>
      <button type="button" role="tab" class="tab-btn" id="tab-gov" aria-selected="false" data-tab-target="panel-gov">On-Chain Cross-Check</button>
      <button type="button" role="tab" class="tab-btn" id="tab-clients" aria-selected="false" data-tab-target="panel-clients">Diversity &amp; Concentration</button>
      <button type="button" role="tab" class="tab-btn" id="tab-cli" aria-selected="false" data-tab-target="panel-cli">CLI &amp; Prometheus</button>
    </div>

    <section role="tabpanel" id="panel-clusters" aria-labelledby="tab-clusters">
      <div class="panel-inner">
        <h2>Cluster Liquidation Runway &amp; DIP-62 Simulator</h2>
        <p class="panel-lead">Exact Solidity ClusterLib integer math across ETH v2 effective-balance clusters and legacy SSV clusters. Test ethNetworkFee changes below without leaving the browser.</p>

        <div class="controls-bar">
          <div class="field">
            <label for="sim-fee-input">Simulated ethNetworkFee (wei / block / 32 ETH)</label>
            <input id="sim-fee-input" type="text" inputmode="numeric" value="{cur_fee}">
          </div>
          <div class="preset-group" role="group" aria-label="Fee presets">
            <button type="button" class="btn-preset" data-fee-preset="{cur_fee}" aria-pressed="true">Current on-chain</button>
            <button type="button" class="btn-preset" data-fee-preset="{dip62_fee}" aria-pressed="false">DIP-62 ({dip62_fee})</button>
            <button type="button" class="btn-preset" data-fee-preset="{stress_fee}" aria-pressed="false">+10% Stress</button>
          </div>
          <div class="field">
            <label for="filter-rail">Rail</label>
            <select id="filter-rail">
              <option value="all">All rails</option>
              <option value="eth">ETH v2 only</option>
              <option value="ssv">Legacy SSV only</option>
            </select>
          </div>
          <div class="field">
            <label for="filter-status">Risk window</label>
            <select id="filter-status">
              <option value="under30">Under 30 days</option>
              <option value="under7">Under 7 days / liquidatable</option>
              <option value="oprisk">With flagged operator</option>
              <option value="all">All active clusters</option>
            </select>
          </div>
          <div class="field">
            <label for="filter-search">Search ID / owner / op</label>
            <input id="filter-search" type="search" placeholder="2853 or 0x...">
          </div>
        </div>

        <div class="sim-summary" id="sim-summary" aria-live="polite">Loading simulation…</div>

        <div class="chart-box" style="margin-block-end: 1rem;">
          <h3>Active cluster runway distribution</h3>
          <div id="chart-runway-buckets"></div>
        </div>

        <div tabindex="0" role="region" aria-labelledby="clusters-caption" class="table-wrapper">
          <table id="clusters-table">
            <caption id="clusters-caption">Active SSV clusters sorted by liquidation runway (showing up to 150 matching rows)</caption>
            <thead>
              <tr>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="clusters-table" command="--sort" aria-description="Sortable">Cluster <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="text"><button type="button" class="sort-btn" commandfor="clusters-table" command="--sort" aria-description="Sortable">Rail <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="text"><button type="button" class="sort-btn" commandfor="clusters-table" command="--sort" aria-description="Sortable">Status <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="text">Owner</th>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="clusters-table" command="--sort" aria-description="Sortable">Eff. Balance <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="clusters-table" command="--sort" aria-description="Sortable">Balance <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number" aria-sort="ascending"><button type="button" class="sort-btn" commandfor="clusters-table" command="--sort" aria-description="Sortable">Runway <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="clusters-table" command="--sort" aria-description="Sortable">Sim Runway <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="clusters-table" command="--sort" aria-description="Sortable">Operators <span class="sort-icon" aria-hidden="true"></span></button></th>
              </tr>
            </thead>
            <tbody id="clusters-tbody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <section role="tabpanel" id="panel-operators" aria-labelledby="tab-operators" hidden="until-found">
      <div class="panel-inner">
        <h2>Operator Fee Declarations, Performance &amp; Capacity Audit</h2>
        <p class="panel-lead">Flags active operators below the Verified Operator Program 98% 30-day threshold, pending or expired on-chain fee declarations, and operators approaching the validators-per-operator cap.</p>
        <div class="controls-bar">
          <div class="field" style="flex-direction: row; align-items: center; gap: 0.5rem;">
            <input id="op-filter-flagged" type="checkbox" checked>
            <label for="op-filter-flagged">Show flagged operators only</label>
          </div>
          <div class="field">
            <label for="op-filter-search">Filter operator / client / flag</label>
            <input id="op-filter-search" type="search" placeholder="Lido, Besu, capacity">
          </div>
        </div>
        <div tabindex="0" role="region" aria-labelledby="operators-caption" class="table-wrapper">
          <table id="operators-table">
            <caption id="operators-caption">Active SSV operators and risk signals</caption>
            <thead>
              <tr>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="operators-table" command="--sort" aria-description="Sortable">ID <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="text"><button type="button" class="sort-btn" commandfor="operators-table" command="--sort" aria-description="Sortable">Operator <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="text"><button type="button" class="sort-btn" commandfor="operators-table" command="--sort" aria-description="Sortable">Severity <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="operators-table" command="--sort" aria-description="Sortable">Validators <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="operators-table" command="--sort" aria-description="Sortable">Perf 24h <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="number"><button type="button" class="sort-btn" commandfor="operators-table" command="--sort" aria-description="Sortable">Perf 30d <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="text"><button type="button" class="sort-btn" commandfor="operators-table" command="--sort" aria-description="Sortable">Fee Decl. <span class="sort-icon" aria-hidden="true"></span></button></th>
                <th scope="col" data-type="text">EL / CL</th>
              </tr>
            </thead>
            <tbody id="operators-tbody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <section role="tabpanel" id="panel-gov" aria-labelledby="tab-gov" hidden="until-found">
      <div class="panel-inner">
        <h2>Live Mainnet Parameters &amp; SSVNetworkViews Cross-Check</h2>
        <p class="panel-lead">Protocol parameters are read directly from Mainnet SSVNetworkViews via pure-Python Keccak-256 ABI calls with zero third-party dependencies, then cross-checked against computed burn rates.</p>
        <div class="kv-grid" id="params-kv"></div>
        <div tabindex="0" role="region" aria-labelledby="cc-caption" class="table-wrapper">
          <table>
            <caption id="cc-caption">Sampled on-chain burn rate verification (SSVNetworkViews.getBurnRate / getBurnRateSSV)</caption>
            <thead>
              <tr>
                <th scope="col">Cluster</th>
                <th scope="col">Rail</th>
                <th scope="col">Computed burn (wei/blk)</th>
                <th scope="col">On-chain burn (wei/blk)</th>
                <th scope="col">Verification</th>
              </tr>
            </thead>
            <tbody id="crosscheck-tbody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <section role="tabpanel" id="panel-clients" aria-labelledby="tab-clients" hidden="until-found">
      <div class="panel-inner">
        <h2>Client Diversity &amp; Operator Concentration</h2>
        <p class="panel-lead">Weighted by active validator seats reported across mainnet operators.</p>
        <div class="kv-grid">
          <div class="kv-item"><div class="kv-key">HHI (0 to 10,000)</div><div class="kv-val" id="conc-hhi">-</div></div>
          <div class="kv-item"><div class="kv-key">Effective operator count (10,000 / HHI)</div><div class="kv-val" id="conc-eff">-</div></div>
          <div class="kv-item"><div class="kv-key">Top-5 operator share</div><div class="kv-val" id="conc-top5">-</div></div>
          <div class="kv-item"><div class="kv-key">Top-10 operator share</div><div class="kv-val" id="conc-top10">-</div></div>
        </div>
        <div class="chart-grid">
          <div class="chart-box">
            <h3>Execution-layer clients</h3>
            <div id="chart-el-clients"></div>
          </div>
          <div class="chart-box">
            <h3>Consensus-layer clients</h3>
            <div id="chart-cl-clients"></div>
          </div>
        </div>
      </div>
    </section>

    <section role="tabpanel" id="panel-cli" aria-labelledby="tab-cli" hidden="until-found">
      <div class="panel-inner">
        <h2>Self-Host CLI, CI Gates &amp; Prometheus Integration</h2>
        <p class="panel-lead">Zero runtime pip dependencies (Python 3.11+ stdlib only). Exit codes: 0 healthy, 1 warning below threshold, 2 critical or liquidatable.</p>
        <h3>Install &amp; snapshot</h3>
        <pre class="code-block">pip install git+https://github.com/baijl9924/ssv-runway-watch.git
ssv-runway-watch snapshot --out docs/feed.json --prom-out docs/metrics.prom</pre>
        <h3>CI runway gate with DIP-62 simulation</h3>
        <pre class="code-block">ssv-runway-watch check --feed docs/feed.json --cluster 2853 --min-days 30 --simulate-eth-network-fee 3111900000</pre>
        <h3>Scan at-risk clusters &amp; trigger webhook</h3>
        <pre class="code-block">ssv-runway-watch scan-risk --feed docs/feed.json --max-days 7 --rail all --webhook https://hooks.example.org/ssv</pre>
        <h3>Serve Prometheus /metrics</h3>
        <pre class="code-block">ssv-runway-watch serve-metrics --feed docs/feed.json --port 9108</pre>
        <p class="panel-lead">Hourly GitHub Actions publish live snapshots at <code>./feed.json</code> and <code>./metrics.prom</code>.</p>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container">
      <span>MIT licensed open-source public good · Verified against Ethereum Mainnet SSVNetworkViews (<code>0xafE830B6Ee262ba11cce5F32fDCd760FFE6a66e4</code>) and SSV API v4. Complementary headless CLI/exporter tooling alongside MonitorSSV.</span>
    </div>
  </footer>

  <script type="application/json" id="embedded-feed">{safe_json}</script>
  <script src="./app.js" defer></script>
</body>
</html>
"""


def write_site_bundle(feed: dict[str, Any], out_dir: str | Path) -> dict[str, Path]:
    """Write index.html, styles.css, and app.js into out_dir."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    html_path = target / "index.html"
    css_path = target / "styles.css"
    js_path = target / "app.js"
    html_path.write_text(render_dashboard_html(feed), encoding="utf-8")
    css_path.write_text(STYLES_CSS, encoding="utf-8")
    js_path.write_text(APP_JS, encoding="utf-8")
    return {"html": html_path, "css": css_path, "js": js_path}
