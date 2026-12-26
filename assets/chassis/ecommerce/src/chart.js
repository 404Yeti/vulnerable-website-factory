'use strict';

const { barChart } = require('./shared')('chart.js');

module.exports = {
  barChart(title, column, rows, format) {
    return barChart(title, column, rows, format, {
      fill: '#3d342c',
      label: 18,
      short: 10,
      shortFrom: 'label',
    });
  },
};
