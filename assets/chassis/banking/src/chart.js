'use strict';

const { barChart } = require('./shared')('chart.js');

module.exports = {
  barChart(title, column, rows, format) {
    return barChart(title, column, rows, format, {
      fill: '#0f3d4c',
      label: 28,
      short: 12,
      shortFrom: 'short',
    });
  },
};
