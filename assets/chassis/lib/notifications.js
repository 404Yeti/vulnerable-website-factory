'use strict';

// Banking notifications are unread activity rows. Healthcare notifications are a
// separate workspace table. Neither inbox reads another workspace.
function bankingInbox(db, orgId) {
  return db.prepare(
    'SELECT id, happened_at, summary, unread FROM activity WHERE org_id = ? ORDER BY id DESC LIMIT 20'
  ).all(orgId);
}

function markBankingRead(db, orgId) {
  db.prepare('UPDATE activity SET unread = 0 WHERE org_id = ?').run(orgId);
}

function notifyHealthcare(db, orgId, body, createdAt) {
  db.prepare(
    'INSERT INTO notifications (org_id, body, created_at, read_at) VALUES (?, ?, ?, ?)'
  ).run(orgId, body, createdAt, '');
}

function healthcareInbox(db, orgId) {
  return db.prepare(
    'SELECT body, created_at, read_at FROM notifications WHERE org_id = ? ORDER BY id DESC'
  ).all(orgId);
}

function markHealthcareRead(db, orgId, readAt) {
  db.prepare(
    "UPDATE notifications SET read_at = ? WHERE org_id = ? AND read_at = ''"
  ).run(readAt, orgId);
}

module.exports = {
  bankingInbox,
  markBankingRead,
  notifyHealthcare,
  healthcareInbox,
  markHealthcareRead,
};
