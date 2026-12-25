'use strict';

// Look up public shipments by tracking number. Parameterised; the embargo filter is part of the
// prepared statement and cannot be altered by the input.
module.exports = (db, tracking) =>
  db.prepare(
    `SELECT id, tracking_no, customer, origin, destination, status, eta, manifest_note
       FROM shipments
      WHERE tracking_no = ? AND embargoed = 0`
  ).all(tracking);
