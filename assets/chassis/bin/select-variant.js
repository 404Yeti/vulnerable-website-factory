#!/usr/bin/env node
'use strict';

// Build-time: keep one variant per slot under a neutral <slot>.js name and delete the rest, so
// the other variant never reaches an image layer. A slot without the requested variant keeps its
// secure twin. Usage: select-variant.js <slot-dir> <variant>
const fs = require('fs');
const path = require('path');

const [dir, variant] = process.argv.slice(2);
if (!dir || !variant || !/^[a-z][a-z0-9_]*$/.test(variant)) {
  console.error('usage: select-variant.js <slot-dir> <variant>');
  process.exit(2);
}
if (!fs.existsSync(dir)) process.exit(0);

const SLOT_FILE = /^([a-z0-9][a-z0-9-]*)\.([a-z][a-z0-9_]*)\.js$/;
const slots = new Map();
for (const file of fs.readdirSync(dir)) {
  const m = SLOT_FILE.exec(file);
  if (m) {
    if (!slots.has(m[1])) slots.set(m[1], new Set());
    slots.get(m[1]).add(m[2]);
  }
}
let chosen = 0;
for (const [name, variants] of slots) {
  const pick = variants.has(variant) ? variant : 'secure';
  if (!variants.has(pick)) {
    console.error(`slot ${name}: no ${variant} or secure variant`);
    process.exit(1);
  }
  fs.renameSync(path.join(dir, `${name}.${pick}.js`), path.join(dir, `${name}.js`));
  for (const v of variants) {
    if (v !== pick) fs.rmSync(path.join(dir, `${name}.${v}.js`), { force: true });
  }
  if (pick === variant) chosen += 1;
}
if (variant !== 'secure' && slots.size && !chosen) {
  console.error(`no slot has a ${variant} variant`);
  process.exit(1);
}
console.log(`slots: ${[...slots.keys()].join(', ') || 'none'} (${variant})`);
