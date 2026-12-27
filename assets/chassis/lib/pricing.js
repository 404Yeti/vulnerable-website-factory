'use strict';

// Unit prices. Variant mode adds the selected variant delta. Tier mode uses the
// highest quantity break and ignores variant deltas.
function unitPrice(product, qty, variant, tiers, mode) {
  if (mode === 'tier') {
    let price = product.price_cents;
    (tiers || []).forEach((tier) => {
      if (qty >= tier.min_qty) price = tier.unit_cents;
    });
    return price;
  }
  return product.price_cents + (variant ? variant.price_delta_cents : 0);
}

function lineCents(unitCents, qty) {
  return unitCents * qty;
}

function cartTotal(rows) {
  return rows.reduce((sum, row) => sum + row.line_cents, 0);
}

module.exports = { unitPrice, lineCents, cartTotal };
