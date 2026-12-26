'use strict';

const catalog = require('./catalog');
const pricing = require('./pricing');
const inventory = require('./inventory');
const cart = require('./cart');

// Simulated checkout writes the order, lines, stock or licenses, and the cart clear
// in one transaction. A failed stock or case check leaves the workspace unchanged.
function place(db, input) {
  const lines = input.lines || [];
  if (!lines.length) return { ok: false, reason: 'empty' };
  return inTransaction(db, () => writeOrder(db, input, lines));
}

function writeOrder(db, input, lines) {
  const priced = [];
  let amount = 0;
  for (const line of lines) {
    const product = catalog.productById(db, line.product_id);
    const variant = line.variant_id ? catalog.variantById(db, line.variant_id) : null;
    if (!product) return { ok: false, reason: 'stock' };
    if (input.caseRules && (line.qty < product.moq || line.qty % product.case_size !== 0)) {
      return { ok: false, reason: 'case' };
    }
    if (line.qty > inventory.available(product, variant, input.stockMode)) {
      return { ok: false, reason: 'stock' };
    }
    const tiers = input.pricingMode === 'tier' ? catalog.tiersFor(db, product.id) : [];
    const unit = pricing.unitPrice(product, line.qty, variant, tiers, input.pricingMode);
    amount += pricing.lineCents(unit, line.qty);
    priced.push({
      product_id: line.product_id,
      variant_id: line.variant_id || null,
      name: line.name,
      variant_label: line.variant_label || '',
      qty: line.qty,
      unit_cents: unit,
    });
  }

  const orderId = db.prepare(
    `INSERT INTO orders (org_id, title, amount_cents, status, notes, reference, placed_at)
     VALUES (?, ?, ?, 'placed', ?, ?, ?)`
  ).run(
    input.orgId,
    input.title,
    amount,
    input.notes,
    input.reference,
    input.placedAt
  ).lastInsertRowid;

  const insertLine = db.prepare(
    `INSERT INTO order_lines (order_id, org_id, product_id, name, variant_label, qty, unit_cents)
     VALUES (?, ?, ?, ?, ?, ?, ?)`
  );
  priced.forEach((line) => {
    insertLine.run(orderId, input.orgId, line.product_id, line.name, line.variant_label, line.qty, line.unit_cents);
    inventory.decrement(db, line, input.stockMode);
    if (input.stockMode === 'license') {
      db.prepare(
        `INSERT INTO licenses (org_id, order_id, product_id, title, license_key, issued_at)
         VALUES (?, ?, ?, ?, ?, ?)`
      ).run(
        input.orgId,
        orderId,
        line.product_id,
        line.name,
        'FOLIO-' + input.orgId + '-' + line.product_id + '-' + orderId,
        input.placedAt
      );
    }
  });

  if (input.poNumber) {
    db.prepare(
      `INSERT INTO purchase_orders (org_id, order_id, po_number, status, submitted_at)
       VALUES (?, ?, ?, 'submitted', ?)`
    ).run(input.orgId, orderId, input.poNumber, input.placedAt);
  }
  cart.clear(db, input.orgId);
  return { ok: true, orderId: Number(orderId), amount };
}

function inTransaction(db, fn) {
  if (typeof db.transaction === 'function') return db.transaction(fn)();
  db.exec('BEGIN');
  try {
    const result = fn();
    if (!result || result.ok === false) {
      db.exec('ROLLBACK');
      return result;
    }
    db.exec('COMMIT');
    return result;
  } catch (error) {
    try { db.exec('ROLLBACK'); } catch (rollbackError) { /* the original error is the one to raise */ }
    throw error;
  }
}

module.exports = { place };
