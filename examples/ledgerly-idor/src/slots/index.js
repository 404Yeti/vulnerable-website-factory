'use strict';

const fs = require('fs');
const path = require('path');

// Resolve the invoice read module for this runtime.
function loadInvoiceRead() {
  const built = path.join(__dirname, 'invoice-read.js');
  if (fs.existsSync(built)) return require(built);
  const name = process.env.LAB_VARIANT || 'vulnerable';
  if (!/^[a-z]+$/.test(name) || !fs.existsSync(path.join(__dirname, `invoice-read.${name}.js`))) {
    throw new Error(`unknown LAB_VARIANT ${JSON.stringify(name)}`);
  }
  return require(`./invoice-read.${name}.js`);
}

module.exports = { invoiceRead: loadInvoiceRead() };
