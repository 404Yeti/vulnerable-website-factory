'use strict';

const fs = require('fs');
const path = require('path');

// Resolve the shipment lookup module for this runtime.
function loadShipmentLookup() {
  const built = path.join(__dirname, 'shipment-lookup.js');
  if (fs.existsSync(built)) return require(built);
  const name = process.env.LAB_VARIANT || 'vulnerable';
  if (!/^[a-z]+$/.test(name) || !fs.existsSync(path.join(__dirname, `shipment-lookup.${name}.js`))) {
    throw new Error(`unknown LAB_VARIANT ${JSON.stringify(name)}`);
  }
  return require(`./shipment-lookup.${name}.js`);
}

module.exports = { shipmentLookup: loadShipmentLookup() };
