'use strict';

const { Store } = require('express-session');

// Bounded in-memory store: expired sessions are dropped and the oldest are evicted at the cap,
// so a shared instance cannot be exhausted by session churn.
class BoundedStore extends Store {
  constructor({ max = 20000, ttlMs = 8 * 60 * 60 * 1000 } = {}) {
    super();
    this.max = max;
    this.ttlMs = ttlMs;
    this.sessions = new Map();
  }

  get(sid, cb) {
    const entry = this.sessions.get(sid);
    if (!entry || entry.expires < Date.now()) {
      this.sessions.delete(sid);
      return cb(null, null);
    }
    return cb(null, JSON.parse(entry.data));
  }

  set(sid, session, cb) {
    this.sessions.delete(sid);
    if (this.sessions.size >= this.max) this.sessions.delete(this.sessions.keys().next().value);
    this.sessions.set(sid, { data: JSON.stringify(session), expires: Date.now() + this.ttlMs });
    cb && cb(null);
  }

  destroy(sid, cb) {
    this.sessions.delete(sid);
    cb && cb(null);
  }

  touch(sid, session, cb) {
    const entry = this.sessions.get(sid);
    if (entry) entry.expires = Date.now() + this.ttlMs;
    cb && cb(null);
  }
}

module.exports = { BoundedStore };
