'use strict';

const crypto = require('crypto');
const path = require('path');
const express = require('express');
const session = require('express-session');
const { bootstrap } = require('./db');
const { BoundedStore } = require('./session-store');
const publicRoutes = require('./routes/public');
const staffRoutes = require('./routes/staff');

const PORT = Number(process.env.APP_PORT || 3000);
const COOKIE_SECURE = process.env.COOKIE_SECURE === '1';
const TRUST_PROXY = process.env.TRUST_PROXY === '1';

const FLAG_SHAPE = /^FLAG\{[A-Za-z0-9_-]{24,}\}$/;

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

// Optional ops-desk password. Must be reasonably long if supplied; otherwise the account is
// seeded with a random password that is thrown away, so sign-in is closed.
let staffPassword = process.env.LAB_STAFF_PASSWORD || null;
if (staffPassword !== null && staffPassword.length < 12) {
  console.error('LAB_STAFF_PASSWORD must be at least 12 characters; refusing to start.');
  process.exit(1);
}

console.log(`flag sha256 prefix: ${crypto.createHash('sha256').update(flag).digest('hex').slice(0, 12)}`);
bootstrap(flag, staffPassword);
flag = null;
staffPassword = null;
delete process.env.LAB_FLAG;
delete process.env.LAB_STAFF_PASSWORD;

const app = express();
app.disable('x-powered-by');
if (TRUST_PROXY) app.set('trust proxy', 1);
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));

app.use((req, res, next) => {
  res.setHeader('Content-Security-Policy',
    "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'");
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('Referrer-Policy', 'same-origin');
  res.locals.user = null;
  next();
});
app.use(express.urlencoded({ extended: false, limit: '16kb' }));
app.use(express.static(path.join(__dirname, '..', 'public'), { index: false }));
app.get('/vendor/htmx.min.js', (req, res) =>
  res.sendFile(require.resolve('htmx.org/dist/htmx.min.js')));
app.use(session({
  name: 'tideport.sid',
  secret: crypto.randomBytes(32).toString('hex'),
  resave: false,
  saveUninitialized: false,
  store: new BoundedStore(),
  cookie: { httpOnly: true, sameSite: 'lax', secure: COOKIE_SECURE, maxAge: 8 * 60 * 60 * 1000 },
}));

app.use((req, res, next) => {
  res.locals.user = req.session.user || null;
  next();
});

app.get('/healthz', (req, res) => res.type('text').send('ok'));
app.use(publicRoutes);
app.use(staffRoutes);

app.use((req, res) => res.status(404).render('error', { title: 'Page not found', code: 404 }));
// Generic error page: never echo the stack, the error message, or any environment value.
app.use((err, req, res, next) => { // eslint-disable-line no-unused-vars
  const status = err && err.status >= 400 && err.status < 500 ? err.status : 500;
  if (status === 500) console.error('request failed:', err && err.name);
  const title = status === 413 ? 'That request was too large' : status === 500 ? 'Something went wrong' : 'Request not accepted';
  res.status(status).render('error', { title, code: status });
});

app.listen(PORT, '0.0.0.0', () => console.log(`Tideport listening on :${PORT}`));

module.exports = { app };
