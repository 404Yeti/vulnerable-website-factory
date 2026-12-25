'use strict';

const express = require('express');
const { db } = require('../db');
const { rateLimit } = require('../limits');
const { shipmentLookup } = require('../slots');

const router = express.Router();

router.get('/', (req, res) => res.render('landing'));

router.get('/track', rateLimit({ windowMs: 60000, max: 120 }), (req, res) => {
  const query = String(req.query.q || '').trim().slice(0, 200);
  if (!query) return res.redirect('/');
  const view = req.get('HX-Request') ? 'results-panel' : 'results';
  let results = [];
  let failed = false;
  try {
    results = shipmentLookup(db, query);
  } catch (err) {
    // Never surface the database error text or statement; show a neutral message.
    failed = true;
  }
  return res.render(view, { query, results, failed });
});

module.exports = router;
