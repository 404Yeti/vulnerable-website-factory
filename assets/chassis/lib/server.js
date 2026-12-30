'use strict';

// Usage: node lib/server.js /lab/src/app.js
// The app module supplies brand, schema, seed, routes and views; this runtime owns the flag,
// sessions, sign-up/sign-in, security headers, static assets, health check and error pages.
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const express = require('express');
const session = require('express-session');
const { openDatabase, hashPassword, createOrg, createUser } = require('./db');
const { BoundedStore } = require('./session-store');
const limits = require('./limits');
const { loadSlots } = require('./slots');

const CHASSIS = path.resolve(__dirname, '..');
const KIT = path.join(CHASSIS, 'kit');
const THEMES = new Set(fs.readdirSync(path.join(KIT, 'themes')).map((f) => f.replace(/\.css$/, '')));
const FLAG_SHAPE = /^FLAG\{[A-Za-z0-9_-]{24,}\}$/;

// Browsers say where a request came from: Sec-Fetch-Site on secure origins, Origin on POSTs.
// Clients that send neither are not browsers and cannot be used to forge a user's request.
function fromElsewhere(req) {
  if (['GET', 'HEAD', 'OPTIONS'].includes(req.method)) return false;
  const site = req.get('sec-fetch-site');
  if (site) return site !== 'same-origin' && site !== 'none';
  const origin = req.get('origin');
  if (!origin) return false;
  try { return new URL(origin).host !== req.get('host'); } catch { return true; } // includes "null"
}

function money(cents, currency = 'USD') {
  return (cents / 100).toLocaleString('en-US', { style: 'currency', currency });
}

function requireAuth(req, res, next) {
  if (!req.session.user) return res.redirect('/login');
  return next();
}

function takeFlag() {
  // The flag exists only in the runtime environment: never in the image, source, or logs.
  // Without LAB_FLAG a random one is minted, so there is never a guessable default.
  let flag = process.env.LAB_FLAG;
  if (!flag) {
    flag = `FLAG{${crypto.randomBytes(24).toString('base64url')}}`;
    console.warn('LAB_FLAG not set; minted a random flag for this run.');
  } else if (!FLAG_SHAPE.test(flag)) {
    console.error('LAB_FLAG must match FLAG{[A-Za-z0-9_-]{24,}}; refusing to start.');
    process.exit(1);
  }
  delete process.env.LAB_FLAG;
  console.log(`flag sha256 prefix: ${crypto.createHash('sha256').update(flag).digest('hex').slice(0, 12)}`);
  return flag;
}

function createApp(lab, labDir) {
  const brand = {
    product: 'Workspace', tagline: '', theme: 'saas', footer: '', ...lab.brand,
  };
  if (!THEMES.has(brand.theme)) throw new Error(`unknown theme ${JSON.stringify(brand.theme)} (have: ${[...THEMES].join(', ')})`);
  brand.mark = brand.mark || brand.product.charAt(0).toUpperCase();
  brand.year = new Date().getFullYear();
  brand.family = brand.family || '';
  brand.layout = brand.layout || '';
  brand.density = brand.density || '';
  brand.navStyle = brand.navStyle || '';
  brand.typography = brand.typography || '';
  brand.personality = brand.personality || '';
  const familyCss = brand.family && fs.existsSync(path.join(KIT, 'families', `${brand.family}.css`))
    ? `/kit/families/${brand.family}.css` : '';
  const nav = Array.isArray(lab.nav) ? lab.nav : [];
  const home = lab.home || '/dashboard';
  const registration = lab.registration !== false;
  const publicDir = path.join(labDir, '..', 'public');
  const hasLabStyles = fs.existsSync(path.join(publicDir, 'styles.css'));

  const db = openDatabase(lab.schema);
  let flag = takeFlag();
  if (typeof lab.seed === 'function') lab.seed({ db, flag, createOrg, createUser, hashPassword });
  flag = null;

  const slots = loadSlots(path.join(labDir, 'slots'));
  const app = express();
  app.disable('x-powered-by');
  if (process.env.TRUST_PROXY === '1') app.set('trust proxy', 1);
  app.set('view engine', 'ejs');
  app.set('views', [path.join(labDir, 'views'), path.join(CHASSIS, 'views')]);
  app.locals.brand = brand;
  app.locals.nav = nav;
  app.locals.home = home;
  app.locals.registration = registration;
  app.locals.hasLabStyles = hasLabStyles;
  app.locals.familyCss = familyCss;
  app.locals.currentPath = '';
  app.locals.money = money;

  app.use((req, res, next) => {
    res.setHeader('Content-Security-Policy',
      "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'; " +
      "object-src 'none'; base-uri 'none'; form-action 'self'");
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('Referrer-Policy', 'same-origin');
    res.locals.user = null;
    next();
  });
  // A request from another origin may not change state, on any route, sign-in and sign-out included.
  app.use((req, res, next) => (fromElsewhere(req)
    ? res.status(403).render('error', { title: 'Request from another site refused', code: 403 })
    : next()));
  app.use(express.urlencoded({ extended: false, limit: '16kb' }));
  app.use(express.json({ limit: '16kb' }));
  if (fs.existsSync(publicDir)) app.use(express.static(publicDir, { index: false }));
  app.use('/kit', express.static(KIT, { index: false }));
  app.get('/favicon.svg', (req, res) => res.sendFile(path.join(KIT, 'favicon.svg')));
  app.get('/vendor/htmx.min.js', (req, res) => res.sendFile(require.resolve('htmx.org/dist/htmx.min.js')));
  app.use(session({
    name: lab.cookieName || 'app.sid',
    secret: crypto.randomBytes(32).toString('hex'),
    resave: false,
    saveUninitialized: false,
    store: new BoundedStore(),
    cookie: { httpOnly: true, sameSite: 'lax', secure: process.env.COOKIE_SECURE === '1', maxAge: 8 * 60 * 60 * 1000 },
  }));
  app.use((req, res, next) => {
    res.locals.user = req.session.user || null;
    res.locals.currentPath = req.path;
    next();
  });

  app.get('/healthz', (req, res) => res.type('text').send('ok'));
  app.use(require('./auth')({ db, registration, home }));

  const router = express.Router();
  const notFound = (res, title = 'Page not found') => res.status(404).render('error', { title, code: 404 });
  if (typeof lab.routes === 'function') {
    lab.routes(router, { db, slots, requireAuth, rateLimit: limits.rateLimit, limits, money, notFound, createOrg, createUser });
  }
  if (!router.stack.some((layer) => layer.route && layer.route.path === '/')) {
    router.get('/', (req, res) => res.render('landing'));
  }
  app.use(router);

  app.use((req, res) => notFound(res));
  // Generic error page: never echo the stack, the error message, or any environment value.
  app.use((err, req, res, next) => { // eslint-disable-line no-unused-vars
    const status = err && err.status >= 400 && err.status < 500 ? err.status : 500;
    if (status === 500) console.error('request failed:', err && err.name);
    const title = status === 413 ? 'That request was too large' : status === 500 ? 'Something went wrong' : 'Request not accepted';
    res.status(status).render('error', { title, code: status });
  });
  return { app, db };
}

if (require.main === module) {
  const appFile = path.resolve(process.argv[2] || process.env.LAB_APP || '/lab/src/app.js');
  const lab = require(appFile);
  const { app } = createApp(lab, path.dirname(appFile));
  const port = Number(process.env.APP_PORT || 3000);
  app.listen(port, '0.0.0.0', () => console.log(`${(lab.brand && lab.brand.product) || 'app'} listening on :${port}`));
}

module.exports = { createApp, money, requireAuth };
