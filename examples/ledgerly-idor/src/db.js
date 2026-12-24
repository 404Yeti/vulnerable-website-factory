'use strict';

const crypto = require('crypto');
const Database = require('better-sqlite3');

// In-memory only: a restart is a full reset (single-container lab, no persistence).
const db = new Database(':memory:');
db.pragma('journal_mode = WAL');

db.exec(`
  CREATE TABLE orgs (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL,
    internal INTEGER NOT NULL DEFAULT 0
  );
  CREATE TABLE users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id   INTEGER NOT NULL REFERENCES orgs(id),
    email    TEXT NOT NULL UNIQUE,
    pw_hash  TEXT NOT NULL,
    pw_salt  TEXT NOT NULL
  );
  CREATE TABLE invoices (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id    INTEGER NOT NULL REFERENCES orgs(id),
    payee     TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    status    TEXT NOT NULL DEFAULT 'draft',
    memo      TEXT NOT NULL DEFAULT ''
  );
`);

function hashPassword(password, salt) {
  const useSalt = salt || crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(password, useSalt, 32).toString('hex');
  return { pw_hash: hash, pw_salt: useSalt };
}

// Ledgerly's own finance workspace. It has no user accounts.
function bootstrap(treasuryCode) {
  const org = db.prepare('INSERT INTO orgs (name, internal) VALUES (?, 1)').run('Ledgerly Internal');
  const orgId = org.lastInsertRowid;

  const insert = db.prepare('INSERT INTO invoices (id, org_id, payee, amount_cents, status, memo) VALUES (?, ?, ?, ?, ?, ?)');
  insert.run(990, orgId, 'Atlas Office Park', 418000, 'paid', 'Q4 lease, suite 300');
  insert.run(991, orgId, 'Brightwire Telecom', 21940, 'paid', 'Fibre circuit, December');
  insert.run(1000, orgId, 'Ledgerly Payroll Trust', 1875000, 'approved',
    `Year-end bonus run. Treasury confirmation code: ${treasuryCode}`);

  // Customer invoice numbers continue from the internal ledger's reserved range.
  db.prepare("UPDATE sqlite_sequence SET seq = 1041 WHERE name = 'invoices'").run();
}

module.exports = { db, hashPassword, bootstrap };
