'use strict';

const fs = require('fs');
const path = require('path');

const SLOT_FILE = /^([a-z0-9][a-z0-9-]*)\.([a-z][a-z0-9_]*)\.js$/;
const BUILT_FILE = /^([a-z0-9][a-z0-9-]*)\.js$/;

function camel(name) {
  return name.replace(/-([a-z0-9])/g, (_, c) => c.toUpperCase());
}

// Every module in the slot directory, keyed by camelCased slot name. A built image holds one
// neutral <slot>.js per slot; a source checkout picks <slot>.<LAB_VARIANT>.js (secure if absent).
function loadSlots(dir) {
  const out = {};
  if (!fs.existsSync(dir)) return out;
  const variant = process.env.LAB_VARIANT || 'vulnerable';
  if (!/^[a-z][a-z0-9_]*$/.test(variant)) throw new Error(`unknown LAB_VARIANT ${JSON.stringify(variant)}`);
  const names = new Set();
  for (const file of fs.readdirSync(dir)) {
    const m = SLOT_FILE.exec(file) || BUILT_FILE.exec(file);
    if (m) names.add(m[1]);
  }
  for (const name of names) {
    const candidates = [`${name}.js`, `${name}.${variant}.js`, `${name}.secure.js`];
    const file = candidates.find((f) => fs.existsSync(path.join(dir, f)));
    if (file) out[camel(name)] = require(path.join(dir, file));
  }
  return out;
}

module.exports = { loadSlots, camel };
