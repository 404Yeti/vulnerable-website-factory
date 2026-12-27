'use strict';

// Cart writes stay scoped to one workspace. Adding an existing line increases the
// stored quantity and does not recheck the combined quantity against stock.
function acceptQuantity(input) {
  const qty = input.qty;
  if (input.variantRequired && !input.variant) return { ok: false, reason: 'variant' };
  if (!Number.isInteger(qty) || qty < 1) return { ok: false, reason: 'quantity' };
  if (input.mode === 'case' && (qty < input.moq || qty % input.caseSize !== 0)) {
    return { ok: false, reason: 'case' };
  }
  if (input.mode === 'license' && !input.available) return { ok: false, reason: 'unavailable' };
  if (qty > input.stock) return { ok: false, reason: 'stock' };
  return { ok: true };
}

function rows(db, orgId) {
  return db.prepare(
    `SELECT carts.id, carts.qty, carts.variant_id, products.id AS product_id, products.slug, products.name,
            products.image, products.price_cents, products.case_size, products.moq, products.stock,
            products.available, variants.label AS variant_label, variants.stock AS variant_stock,
            variants.price_delta_cents
     FROM carts
     JOIN products ON products.id = carts.product_id
     LEFT JOIN variants ON variants.id = carts.variant_id
     WHERE carts.org_id = ?
     ORDER BY carts.id`
  ).all(orgId);
}

function add(db, orgId, productId, variantId, qty) {
  const existing = db.prepare(
    'SELECT id, qty FROM carts WHERE org_id = ? AND product_id = ? AND IFNULL(variant_id, 0) = IFNULL(?, 0)'
  ).get(orgId, productId, variantId);
  if (existing) {
    db.prepare('UPDATE carts SET qty = ? WHERE id = ? AND org_id = ?').run(existing.qty + qty, existing.id, orgId);
    return;
  }
  db.prepare('INSERT INTO carts (org_id, product_id, variant_id, qty) VALUES (?, ?, ?, ?)')
    .run(orgId, productId, variantId, qty);
}

function remove(db, orgId, id) {
  db.prepare('DELETE FROM carts WHERE id = ? AND org_id = ?').run(id, orgId);
}

function clear(db, orgId) {
  db.prepare('DELETE FROM carts WHERE org_id = ?').run(orgId);
}

module.exports = { acceptQuantity, rows, add, remove, clear };
