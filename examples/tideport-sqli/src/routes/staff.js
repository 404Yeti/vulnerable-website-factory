'use strict';

const crypto = require('crypto');
const express = require('express');
const { db, hashPassword } = require('../db');
const { rateLimit } = require('../limits');

const DUMMY_SALT = crypto.randomBytes(16).toString('hex');

const router = express.Router();

function requireStaff(req, res, next) {
  if (!req.session.user) return res.redirect('/staff/login');
  return next();
}

router.get('/staff/login', (req, res) => {
  if (req.session.user) return res.redirect('/staff');
  return res.render('login', { error: null });
});

router.post('/staff/login', rateLimit({ windowMs: 60000, max: 60 }), (req, res) => {
  const email = String(req.body.email || '').trim().toLowerCase();
  const password = String(req.body.password || '');
  const row = db.prepare('SELECT id, email, role, pw_hash, pw_salt FROM users WHERE email = ?').get(email);
  // Hash even for unknown emails so response time does not reveal which accounts exist.
  const candidate = hashPassword(password, row ? row.pw_salt : DUMMY_SALT).pw_hash;
  const ok = Boolean(row) && crypto.timingSafeEqual(Buffer.from(candidate, 'hex'), Buffer.from(row.pw_hash, 'hex'));
  if (!ok) return res.status(401).render('login', { error: 'Email or password is incorrect.' });
  return req.session.regenerate(() => {
    req.session.user = { id: row.id, email: row.email, role: row.role };
    res.redirect('/staff');
  });
});

router.get('/staff', requireStaff, (req, res) => {
  // The ops desk only ever sees non-embargoed shipments; restricted consignments are withheld
  // from staff and released through a separate clearance process.
  const shipments = db.prepare(
    `SELECT id, tracking_no, customer, origin, destination, status, eta
       FROM shipments
      WHERE embargoed = 0
      ORDER BY id DESC`
  ).all();
  res.render('staff', { shipments });
});

router.post('/staff/logout', (req, res) => req.session.destroy(() => res.redirect('/')));

module.exports = router;
