'use strict';

// Look up public shipments by tracking number.
module.exports = (db, tracking) =>
  db.prepare(
    `SELECT id, tracking_no, customer, origin, destination, status, eta, manifest_note
       FROM shipments
      WHERE tracking_no = '` + tracking + `' AND embargoed = 0`
  ).all();
