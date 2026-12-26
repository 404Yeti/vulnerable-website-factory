'use strict';

const crypto = require('crypto');
const express = require('express');
const { hashPassword } = require('./db');
const { MAX_ORGS, rateLimit } = require('./limits');

const DUMMY_SALT = crypto.randomBytes(16).toString('hex');

module.exports = function authRoutes({ db, registration, home }) {
  const router = express.Router();
  router.post(['/register', '/login'], rateLimit({ windowMs: 60000, max: 120 }));

  const signIn = (req, res, user) => req.session.regenerate((err) => {
    if (err) return res.status(500).render('error', { title: 'Something went wrong', code: 500 });
    req.session.user = user;
    return res.redirect(home);
  });

  if (registration) {
    router.get('/register', (req, res) => res.render('register', { error: null }));
    router.post('/register', (req, res) => {
      const email = String(req.body.email || '').trim().toLowerCase().slice(0, 120);
      const company = String(req.body.company || '').trim().slice(0, 80);
      const name = String(req.body.name || '').trim().slice(0, 80);
      const password = String(req.body.password || '');
      const rejected = 'We could not create a workspace with those details. Try another email, or sign in.';
      if (!email || !company || password.length < 8 || password.length > 200) {
        return res.status(400).render('register', { error: 'Enter a company, an email and a password of at least 8 characters.' });
      }
      if (db.prepare('SELECT 1 FROM users WHERE email = ?').get(email)) {
        return res.status(400).render('register', { error: rejected });
      }
      if (db.prepare('SELECT COUNT(*) AS n FROM orgs').get().n >= MAX_ORGS) {
        return res.status(503).render('register', { error: 'Sign-ups are paused right now. Please try again later.' });
      }
      // Self-registration always creates a brand-new org owned by the new user.
      const orgId = db.prepare('INSERT INTO orgs (name) VALUES (?)').run(company).lastInsertRowid;
      const { pw_hash, pw_salt } = hashPassword(password);
      const id = db.prepare("INSERT INTO users (org_id, email, name, role, pw_hash, pw_salt) VALUES (?, ?, ?, 'owner', ?, ?)")
        .run(orgId, email, name, pw_hash, pw_salt).lastInsertRowid;
      return signIn(req, res, { id, orgId, email, name, company, role: 'owner' });
    });
  }

  router.get('/login', (req, res) => res.render('login', { error: null }));
  router.post('/login', (req, res) => {
    const email = String(req.body.email || '').trim().toLowerCase();
    const password = String(req.body.password || '').slice(0, 200);
    const row = db.prepare(
      'SELECT u.id, u.org_id, u.email, u.name, u.role, u.pw_hash, u.pw_salt, o.name AS company FROM users u JOIN orgs o ON o.id = u.org_id WHERE u.email = ?'
    ).get(email);
    // Hash even for unknown emails so response time does not reveal which accounts exist.
    const candidate = hashPassword(password, row ? row.pw_salt : DUMMY_SALT).pw_hash;
    const ok = Boolean(row) && crypto.timingSafeEqual(Buffer.from(candidate, 'hex'), Buffer.from(row.pw_hash, 'hex'));
    if (!ok) return res.status(401).render('login', { error: 'Email or password is incorrect.' });
    return signIn(req, res, { id: row.id, orgId: row.org_id, email: row.email, name: row.name, company: row.company, role: row.role });
  });

  router.post('/logout', (req, res) => req.session.destroy(() => res.redirect('/')));
  return router;
};
