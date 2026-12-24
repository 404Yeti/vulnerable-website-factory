'use strict';

const fs = require('fs');
const path = require('path');

// Slot `invoice.read_by_id`: (db, invoiceId, orgId) -> invoice row or undefined.
// Images contain only the variant chosen at build time, copied to invoice-read.js.
// A source checkout holds every variant and picks one with LAB_VARIANT.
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
