'use strict';

// Activity rows belong to one workspace. Banking and healthcare keep their own columns.
function recordBanking(db, orgId, actor, summary, happenedAt) {
  db.prepare(
    'INSERT INTO activity (org_id, happened_at, actor, summary, unread) VALUES (?, ?, ?, ?, 1)'
  ).run(orgId, happenedAt, actor, summary);
}

function recordHealthcare(db, orgId, kind, summary, createdAt) {
  db.prepare(
    'INSERT INTO activity (org_id, kind, summary, created_at) VALUES (?, ?, ?, ?)'
  ).run(orgId, kind, summary, createdAt);
}

function bankingHistory(db, orgId, like, limit, offset) {
  if (like) {
    return db.prepare(
      'SELECT happened_at, actor, summary FROM activity WHERE org_id = ? AND summary LIKE ? ORDER BY id DESC LIMIT ? OFFSET ?'
    ).all(orgId, like, limit, offset);
  }
  return db.prepare(
    'SELECT happened_at, actor, summary FROM activity WHERE org_id = ? ORDER BY id DESC LIMIT ? OFFSET ?'
  ).all(orgId, limit, offset);
}

function bankingCount(db, orgId, like) {
  if (like) {
    return db.prepare('SELECT COUNT(*) AS n FROM activity WHERE org_id = ? AND summary LIKE ?').get(orgId, like).n;
  }
  return db.prepare('SELECT COUNT(*) AS n FROM activity WHERE org_id = ?').get(orgId).n;
}

function healthcareHistory(db, orgId, limit) {
  const sql = 'SELECT kind, summary, created_at FROM activity WHERE org_id = ? ORDER BY id DESC';
  if (limit) return db.prepare(sql + ' LIMIT ?').all(orgId, limit);
  return db.prepare(sql).all(orgId);
}

function unreadBanking(db, orgId) {
  return db.prepare('SELECT COUNT(*) AS n FROM activity WHERE org_id = ? AND unread = 1').get(orgId).n;
}

module.exports = {
  recordBanking,
  recordHealthcare,
  bankingHistory,
  bankingCount,
  healthcareHistory,
  unreadBanking,
};
