'use strict';

module.exports = (db, invoiceId) =>
  db.prepare('SELECT * FROM invoices WHERE id = ?').get(invoiceId);
