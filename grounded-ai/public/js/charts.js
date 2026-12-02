// Small dependency-free SVG charts.

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/** Grouped vertical bars. series: [{ name, color, values: number[] }], one value per group. */
export function groupedBars({ groups, series, max = 1, format = (v) => v.toFixed(2), height = 220 }) {
  const width = 640;
  const pad = { l: 36, r: 10, t: 14, b: 34 };
  const innerW = width - pad.l - pad.r;
  const innerH = height - pad.t - pad.b;
  const groupW = innerW / groups.length;
  const barW = Math.min(34, (groupW * 0.72) / series.length);
  const top = max || 1;
  let svg = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Bar chart">`;
  for (let i = 0; i <= 4; i++) {
    const y = pad.t + innerH - (innerH * i) / 4;
    svg += `<line class="axis" x1="${pad.l}" x2="${width - pad.r}" y1="${y}" y2="${y}" stroke-dasharray="${i ? "2 4" : ""}"/>`;
    svg += `<text x="${pad.l - 6}" y="${y + 4}" text-anchor="end">${esc(format((top * i) / 4))}</text>`;
  }
  groups.forEach((g, gi) => {
    const x0 = pad.l + gi * groupW + (groupW - barW * series.length) / 2;
    series.forEach((s, si) => {
      const v = s.values[gi];
      const has = typeof v === "number" && !Number.isNaN(v);
      const h = has ? Math.max(1, (innerH * Math.min(v, top)) / top) : 0;
      const x = x0 + si * barW;
      const y = pad.t + innerH - h;
      svg += `<rect x="${x + 2}" y="${y}" width="${barW - 4}" height="${h}" rx="4" fill="${s.color}" opacity="0.9">
        <title>${esc(s.name)} · ${esc(g)}: ${has ? esc(format(v)) : "–"}</title></rect>`;
      if (has) svg += `<text x="${x + barW / 2}" y="${y - 4}" text-anchor="middle" style="font-size:9.5px">${esc(format(v))}</text>`;
    });
    svg += `<text x="${pad.l + gi * groupW + groupW / 2}" y="${height - 12}" text-anchor="middle">${esc(g)}</text>`;
  });
  return svg + "</svg>";
}

/** A circular gauge (0..1) with a centre label. */
export function ring(value, { color = "url(#g)", size = 86, label = "" } = {}) {
  const r = 36;
  const c = 2 * Math.PI * r;
  const v = Math.max(0, Math.min(1, value || 0));
  return `<svg viewBox="0 0 ${size} ${size}" aria-hidden="true">
    <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#38e1ff"/><stop offset=".6" stop-color="#8b5cf6"/><stop offset="1" stop-color="#f472b6"/></linearGradient></defs>
    <circle cx="43" cy="43" r="${r}" fill="none" stroke="rgba(255,255,255,.07)" stroke-width="7"/>
    <circle cx="43" cy="43" r="${r}" fill="none" stroke="${color}" stroke-width="7" stroke-linecap="round"
      stroke-dasharray="${c}" stroke-dashoffset="${c * (1 - v)}" transform="rotate(-90 43 43)"
      style="transition: stroke-dashoffset 1s cubic-bezier(.2,.8,.2,1)"/>
    <text x="43" y="48" text-anchor="middle" fill="#e9ecff" style="font: 600 15px 'JetBrains Mono', monospace">${esc(label)}</text>
  </svg>`;
}
