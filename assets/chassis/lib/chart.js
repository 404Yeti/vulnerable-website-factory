'use strict';

// Build a bar-chart model from labelled application values. Heights are SVG units,
// not CSS, so the page stays inside style-src 'self'. Family callers pass fill and
// label lengths so each product keeps its current chart text.
function barChart(title, column, rows, format, options) {
  const settings = options || {};
  const fill = settings.fill || '#0f3d4c';
  const labelLimit = settings.label || 18;
  const shortLimit = settings.short;
  const values = rows.map((row) => Math.max(0, Number(row.value) || 0));
  const peak = Math.max(1, ...values);
  const count = Math.max(rows.length, 1);
  const width = Math.max(18, Math.min(48, Math.floor(560 / count) - 8));
  const step = Math.floor(580 / count);
  return {
    title,
    column,
    fill,
    bars: rows.map((row, index) => {
      const value = Math.max(0, Number(row.value) || 0);
      const label = String(row.label);
      const bar = { label: label.slice(0, labelLimit) };
      if (shortLimit) {
        const shortSource = settings.shortFrom === 'label' ? label : String(row.short || row.label);
        bar.short = shortSource.slice(0, shortLimit);
      }
      bar.value = value;
      bar.display = format(value);
      bar.height = Math.max(value > 0 ? 4 : 0, Math.round((value / peak) * 140));
      bar.x = 36 + index * step;
      bar.width = width;
      return bar;
    }),
  };
}

module.exports = { barChart };
