'use strict';

const express = require('express');
const { db } = require('../db');
const { MAX_INVOICES_PER_ORG } = require('../limits');
const { invoiceRead } = require('../slots');

const router = express.Router();

function requireAuth(req, res, next) {
  if (!req.session.user) return res.redirect('/login');
  return next();
}

function money(cents) {
  return (cents / 100).toLocaleString('en-US', { style: 'currency', currency: 'USD' });
}

router.get('/dashboard', requireAuth, (req, res) => {
  const invoices = db.prepare('SELECT * FROM invoices WHERE org_id = ? ORDER BY id DESC')
    .all(req.session.user.orgId);
  const total = invoices.reduce((sum, i) => sum + i.amount_cents, 0);
  res.render('dashboard', { invoices, total: money(total), money });
});

router.post('/invoices', requireAuth, (req, res) => {
  const payee = String(req.body.payee || '').trim().slice(0, 80);
  const amount = Math.round(Number(req.body.amount) * 100);
  if (!payee || !Number.isFinite(amount) || amount <= 0 || amount > 100000000) {
    return res.status(400).redirect('/dashboard');
  }
  const count = db.prepare('SELECT COUNT(*) AS n FROM invoices WHERE org_id = ?').get(req.session.user.orgId).n;
  if (count >= MAX_INVOICES_PER_ORG) return res.status(429).redirect('/dashboard');
  const memo = String(req.body.memo || '').trim().slice(0, 280);
  db.prepare('INSERT INTO invoices (org_id, payee, amount_cents, status, memo) VALUES (?, ?, ?, ?, ?)')
    .run(req.session.user.orgId, payee, amount, 'draft', memo);
  return res.redirect('/dashboard');
});

const NEXT_STATUS = { draft: 'sent', sent: 'paid' };

router.post('/invoices/:id/status', requireAuth, (req, res) => {
  const id = Number.parseInt(req.params.id, 10);
  const invoice = Number.isInteger(id)
    ? db.prepare('SELECT * FROM invoices WHERE id = ? AND org_id = ?').get(id, req.session.user.orgId)
    : undefined;
  if (!invoice) return res.status(404).render('error', { title: 'Invoice not found', code: 404 });
  const next = NEXT_STATUS[invoice.status];
  if (next) {
    db.prepare('UPDATE invoices SET status = ? WHERE id = ? AND org_id = ?').run(next, id, req.session.user.orgId);
  }
  return res.redirect('/dashboard');
});

router.get('/invoices/:id', requireAuth, (req, res) => {
  const id = Number.parseInt(req.params.id, 10);
  const invoice = Number.isInteger(id) ? invoiceRead(db, id, req.session.user.orgId) : undefined;
  if (!invoice) return res.status(404).render('error', { title: 'Invoice not found', code: 404 });
  const view = req.get('HX-Request') ? 'invoice-panel' : 'invoice';
  return res.render(view, { invoice, money });
});

module.exports = router;
