'use strict';

const crypto = require('crypto');
const Database = require('better-sqlite3');

// In-memory only: a restart is a full reset (single-container lab, no persistence).
const db = new Database(':memory:');
db.pragma('journal_mode = WAL');

db.exec(`
  CREATE TABLE shipments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    tracking_no  TEXT NOT NULL UNIQUE,
    customer     TEXT NOT NULL,
    origin       TEXT NOT NULL,
    destination  TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'in_transit',
    eta          TEXT NOT NULL,
    embargoed    INTEGER NOT NULL DEFAULT 0,
    manifest_note TEXT NOT NULL DEFAULT ''
  );
  CREATE TABLE users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    email    TEXT NOT NULL UNIQUE,
    role     TEXT NOT NULL DEFAULT 'ops',
    pw_hash  TEXT NOT NULL,
    pw_salt  TEXT NOT NULL
  );
`);

function hashPassword(password, salt) {
  const useSalt = salt || crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(password, useSalt, 32).toString('hex');
  return { pw_hash: hash, pw_salt: useSalt };
}

// Tideport's public tracking catalogue plus the internal staff account. Public shipments carry a
// short handling note; the one restricted record is marked embargoed and is excluded from every
// customer-facing and staff-facing listing. Synthetic data only.
function bootstrap(clearanceCode, staffPassword) {
  const insert = db.prepare(
    `INSERT INTO shipments (id, tracking_no, customer, origin, destination, status, eta, embargoed, manifest_note)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`
  );
  insert.run(4120, 'TPT-4C9A2F', 'Harbor & Vale Imports', 'Rotterdam, NL', 'Newark, US', 'in_transit', '2026-01-09', 0, 'Reefer unit, keep at 4°C.');
  insert.run(4121, 'TPT-7B13DE', 'Northwind Retail Group', 'Shenzhen, CN', 'Long Beach, US', 'customs_hold', '2026-01-12', 0, 'Awaiting duty payment.');
  insert.run(4122, 'TPT-9F52AA', 'Cedar Peak Outfitters', 'Ho Chi Minh City, VN', 'Tacoma, US', 'in_transit', '2026-01-15', 0, 'Two pallets, stackable.');
  insert.run(4123, 'TPT-1A88C7', 'Meridian Pharma Supply', 'Basel, CH', 'Boston, US', 'delivered', '2025-12-21', 0, 'Signed for at dock 7.');
  insert.run(4124, 'TPT-66D0B4', 'Atlas Auto Parts', 'Nagoya, JP', 'Savannah, US', 'in_transit', '2026-01-18', 0, 'Fragile — windscreen glass.');
  insert.run(4125, 'TPT-2E4F19', 'Brightleaf Foods', 'Valparaíso, CL', 'Houston, US', 'in_transit', '2026-01-20', 0, 'Perishable, priority lane.');

  // Restricted government consignment. Never listed; released only under clearance control.
  insert.run(
    4126, 'TPT-0000X9', 'Allied Defense Logistics Command', 'Djibouti City, DJ', 'Norfolk, US',
    'held', '2026-02-02', 1,
    `RESTRICTED CONSIGNMENT — do not disclose carrier or routing. Clearance release code: ${clearanceCode}`
  );

  // New public tracking numbers are assigned past the reserved internal range.
  db.prepare("UPDATE sqlite_sequence SET seq = 5200 WHERE name = 'shipments'").run();

  // The ops desk account. Without a configured password it gets a random one that is discarded,
  // so nobody can sign in. Staff listings are scoped to non-embargoed shipments either way.
  const password = staffPassword || crypto.randomBytes(24).toString('base64url');
  const { pw_hash, pw_salt } = hashPassword(password);
  db.prepare('INSERT INTO users (email, role, pw_hash, pw_salt) VALUES (?, ?, ?, ?)')
    .run('ops@tideport.example', 'ops', pw_hash, pw_salt);
}

module.exports = { db, hashPassword, bootstrap };
