'use strict';

const crypto = require('crypto');
const express = require('express');
const { db, hashPassword } = require('../db');
const { MAX_ORGS, rateLimit } = require('../limits');

const DUMMY_SALT = crypto.randomBytes(16).toString('hex');

const router = express.Router();
router.post(['/register', '/login'], rateLimit({ windowMs: 60000, max: 120 }));

router.get('/register', (req, res) => res.render('register', { error: null }));

router.post('/register', (req, res) => {
  const email = String(req.body.email || '').trim().toLowerCase();
  const company = String(req.body.company || '').trim();
  const password = String(req.body.password || '');
  if (!email || !company || password.length < 8) {
    return res.status(400).render('register', { error: 'Enter a company, an email and a password of at least 8 characters.' });
  }
  if (db.prepare('SELECT 1 FROM users WHERE email = ?').get(email)) {
    return res.status(400).render('register', { error: 'We could not create a workspace with those details. Try another email, or sign in.' });
  }
  if (db.prepare('SELECT COUNT(*) AS n FROM orgs').get().n >= MAX_ORGS) {
    return res.status(503).render('register', { error: 'Sign-ups are paused right now. Please try again later.' });
  }
  // Self-registration always creates a brand-new org owned by the new user.
  const org = db.prepare('INSERT INTO orgs (name) VALUES (?)').run(company);
  const { pw_hash, pw_salt } = hashPassword(password);
  const user = db.prepare('INSERT INTO users (org_id, email, pw_hash, pw_salt) VALUES (?, ?, ?, ?)')
    .run(org.lastInsertRowid, email, pw_hash, pw_salt);
  req.session.regenerate(() => {
    req.session.user = { id: user.lastInsertRowid, orgId: org.lastInsertRowid, email, company };
    res.redirect('/dashboard');
  });
});

router.get('/login', (req, res) => res.render('login', { error: null }));

router.post('/login', (req, res) => {
  const email = String(req.body.email || '').trim().toLowerCase();
  const password = String(req.body.password || '');
  const row = db.prepare(
    'SELECT u.id, u.org_id, u.email, u.pw_hash, u.pw_salt, o.name AS company FROM users u JOIN orgs o ON o.id = u.org_id WHERE u.email = ?'
  ).get(email);
  // Hash even for unknown emails so response time does not reveal which accounts exist.
  const candidate = hashPassword(password, row ? row.pw_salt : DUMMY_SALT).pw_hash;
  const ok = Boolean(row) && crypto.timingSafeEqual(Buffer.from(candidate, 'hex'), Buffer.from(row.pw_hash, 'hex'));
  if (!ok) return res.status(401).render('login', { error: 'Email or password is incorrect.' });
  req.session.regenerate(() => {
    req.session.user = { id: row.id, orgId: row.org_id, email: row.email, company: row.company };
    res.redirect('/dashboard');
  });
});

router.post('/logout', (req, res) => req.session.destroy(() => res.redirect('/')));

module.exports = router;
