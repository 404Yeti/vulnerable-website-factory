'use strict';

// Shared-instance guard: one person must not be able to lock others out of the tracking search
// or the staff sign-in.
function rateLimit({ windowMs, max }) {
  const hits = new Map();
  return (req, res, next) => {
    const now = Date.now();
    const key = req.ip;
    const entry = hits.get(key);
    if (!entry || now - entry.start > windowMs) {
      hits.set(key, { start: now, count: 1 });
      if (hits.size > 10000) hits.clear();
      return next();
    }
    entry.count += 1;
    if (entry.count > max) {
      res.setHeader('Retry-After', Math.ceil(windowMs / 1000));
      return res.status(429).type('text').send('Too many requests. Try again shortly.');
    }
    return next();
  };
}

module.exports = { rateLimit };
