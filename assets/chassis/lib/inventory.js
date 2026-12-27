'use strict';

// Available quantity for one catalog row. License stock is the availability flag.
// Variant mode uses the selected variant when one is present.
function available(product, variant, mode) {
  if (!product) return 0;
  if (mode === 'license') return product.available ? 1 : 0;
  if (mode === 'variant' && variant) return variant.stock;
  return product.stock;
}

function decrement(db, line, mode) {
  if (mode === 'license') return;
  if (mode === 'variant' && line.variant_id) {
    db.prepare('UPDATE variants SET stock = stock - ? WHERE id = ?').run(line.qty, line.variant_id);
    db.prepare('UPDATE products SET stock = stock - ? WHERE id = ?').run(line.qty, line.product_id);
    return;
  }
  if (mode === 'product') {
    db.prepare('UPDATE products SET stock = stock - ? WHERE id = ?').run(line.qty, line.product_id);
  }
}

module.exports = { available, decrement };
