'use strict';

module.exports = (db, invoiceId, orgId) =>
  db.prepare('SELECT * FROM invoices WHERE id = ? AND org_id = ?').get(invoiceId, orgId);
