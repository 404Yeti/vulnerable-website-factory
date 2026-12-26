'use strict';

// Build a bar-chart model from labelled application values. Heights are SVG units,
// not CSS, so the page stays inside style-src 'self'.
function barChart(title, column, rows, format) {
  const values = rows.map((row) => Math.max(0, Number(row.value) || 0));
  const peak = Math.max(1, ...values);
  const count = Math.max(rows.length, 1);
  const width = Math.max(18, Math.min(48, Math.floor(560 / count) - 8));
  const step = Math.floor(580 / count);
  return {
    title,
    column,
    fill: '#3d342c',
    bars: rows.map((row, index) => {
      const value = Math.max(0, Number(row.value) || 0);
      const label = String(row.label);
      return {
        label: label.slice(0, 18),
        short: label.slice(0, 10),
        value,
        display: format(value),
        height: Math.max(value > 0 ? 4 : 0, Math.round((value / peak) * 140)),
        x: 36 + index * step,
        width,
      };
    }),
  };
}

module.exports = { barChart };
