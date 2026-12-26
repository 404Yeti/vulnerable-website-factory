'use strict';

// Shared catalog lookups. Catalog rows are lab-wide reference data, not workspace records.
function productBySlug(db, slug) {
  return db.prepare(
    `SELECT p.*, c.slug AS category_slug, c.name AS category_name
     FROM products p JOIN categories c ON c.id = p.category_id WHERE p.slug = ?`
  ).get(slug);
}

function productById(db, id) {
  return db.prepare('SELECT * FROM products WHERE id = ?').get(id);
}

function variantsFor(db, productId) {
  return db.prepare('SELECT * FROM variants WHERE product_id = ? ORDER BY id').all(productId);
}

function variantById(db, id) {
  return db.prepare('SELECT * FROM variants WHERE id = ?').get(id);
}

function variantByLabel(db, productId, label) {
  return db.prepare('SELECT * FROM variants WHERE product_id = ? AND label = ?').get(productId, label);
}

function tiersFor(db, productId) {
  return db.prepare('SELECT * FROM price_tiers WHERE product_id = ? ORDER BY min_qty').all(productId);
}

module.exports = {
  productBySlug,
  productById,
  variantsFor,
  variantById,
  variantByLabel,
  tiersFor,
};
