'use strict';

// Specification-driven routes. Business rules stay in the chassis libraries.
const shared = require('./shared');
const query = shared('query.js');
const catalog = shared('catalog.js');
const pricing = shared('pricing.js');
const inventory = shared('inventory.js');
const cart = shared('cart.js');
const checkout = shared('checkout.js');
const activity = shared('activity.js');
const notifications = shared('notifications.js');
const schedule = shared('schedule.js');
const lifecycle = shared('lifecycle.js');
const documents = shared('documents.js');
const { barChart } = shared('chart.js');

function has(spec, id) {
  return spec.modules.includes(id);
}

function serves(spec, method, path) {
  if (!Array.isArray(spec.routes)) return true;
  return spec.routes.some((route) => route.method === method && route.path === path);
}

function copyOf(spec, key, fallback) {
  const copy = (spec.workflow && spec.workflow.copy) || {};
  return copy[key] || fallback;
}

function machineOf(spec) {
  return (spec.workflow && spec.workflow.lifecycle_machine) || 'job';
}

function initialOf(spec) {
  if (spec.workflow && spec.workflow.lifecycle_initial) return spec.workflow.lifecycle_initial;
  return machineOf(spec) === 'rental' ? 'requested' : 'queued';
}

function parseId(raw) {
  const id = Number.parseInt(raw, 10);
  return Number.isInteger(id) && String(id) === String(raw) ? id : null;
}

function nowStamp() {
  return new Date().toISOString().slice(0, 16).replace('T', ' ');
}

function noticeOf(req) {
  return String(req.query.notice || '').slice(0, 160);
}

function tableExists(db, name) {
  return Boolean(db.prepare("SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?").get(name));
}

module.exports = function composeRuntime(spec) {
  const pricingMode = ((spec.config.pricing || {}).mode) || 'variant';
  const stockMode = ((spec.config.inventory || {}).mode) || 'product';
  const pageSize = ((spec.config.listing || {}).page_size) || 8;
  const active = spec.activeReservation || ['reserved'];

  return {
    brand: {
      product: spec.identity.product,
      tagline: spec.identity.tagline || '',
      theme: spec.branding.theme,
      layout: spec.branding.layout || '',
      mark: spec.branding.mark || '',
      family: spec.branding.family || '',
      variant: spec.branding.variant || '',
      navStyle: spec.branding.nav_style || '',
      footer: spec.identity.tagline || '',
    },
    cookieName: spec.identity.cookie || 'app.sid',
    home: spec.identity.home,
    nav: spec.navigation,
    schema: schemaFor(spec),
    seed({ db }) {
      seedDataset(db, spec.dataset || {});
    },
    routes(router, { db, requireAuth, money, notFound }) {
      function workspace(req) {
        const orgId = req.session.user.orgId;
        if (has(spec, 'settings')) ensureProfile(db, req);
        if (serves(spec, 'GET', '/documents')) ensureDocuments(db, orgId, (spec.dataset || {}).documents || []);
        return orgId;
      }

      function record(orgId, kind, summary) {
        const stamp = nowStamp();
        if (has(spec, 'activity')) activity.recordHealthcare(db, orgId, kind, summary, stamp);
        if (has(spec, 'notifications')) notifications.notifyHealthcare(db, orgId, summary, stamp);
      }

      router.get('/', (req, res) => {
        if (!has(spec, 'catalog') || !tableExists(db, 'products')) return res.render('landing');
        const featured = db.prepare(
          `SELECT p.slug, p.name, p.summary, p.price_cents, p.image, c.name AS category_name
           FROM products p JOIN categories c ON c.id = p.category_id
           ORDER BY p.name LIMIT 6`
        ).all();
        const categories = db.prepare('SELECT slug, name, blurb FROM categories ORDER BY name').all();
        return res.render('landing', { featured, categories });
      });

      if (has(spec, 'auth') && serves(spec, 'GET', '/dashboard')) {
        router.get('/dashboard', requireAuth, (req, res) => {
          const orgId = workspace(req);
          res.render('dashboard', dashboardModel(db, spec, orgId, money));
        });
      }

      if (has(spec, 'catalog') && serves(spec, 'GET', '/catalog')) {
        router.get('/catalog', requireAuth, (req, res) => {
          workspace(req);
          res.render('catalog', catalogModel(db, req, pageSize, stockMode, pricingMode, money));
        });
      }
      if (has(spec, 'catalog') && serves(spec, 'GET', '/catalog/:slug')) {
        router.get('/catalog/:slug', requireAuth, (req, res) => {
          workspace(req);
          const product = catalog.productBySlug(db, String(req.params.slug || ''));
          if (!product) return notFound(res);
          const tiers = pricingMode === 'tier' ? catalog.tiersFor(db, product.id) : [];
          res.render('item', {
            product,
            stock: inventory.available(product, null, stockMode),
            price: money(pricing.unitPrice(product, 1, null, tiers, pricingMode)),
            tiers,
            notice: noticeOf(req),
          });
        });
      }

      if (has(spec, 'inventory') && serves(spec, 'GET', '/inventory')) {
        router.get('/inventory', requireAuth, (req, res) => {
          workspace(req);
          const rows = db.prepare(
            'SELECT p.name, p.slug, p.stock, c.name AS category_name FROM products p JOIN categories c ON c.id = p.category_id ORDER BY p.name'
          ).all();
          res.render('inventory', { rows });
        });
      }

      if (has(spec, 'cart') && serves(spec, 'GET', '/cart')) {
        router.get('/cart', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const rows = cartRows(db, orgId, pricingMode);
          res.render('cart', { rows, total: money(pricing.cartTotal(rows)), notice: noticeOf(req) });
        });
      }
      if (has(spec, 'cart') && serves(spec, 'POST', '/cart')) {
        router.post('/cart', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const product = catalog.productById(db, parseId(req.body.product_id));
          const qty = Number.parseInt(req.body.qty, 10);
          if (!product) return notFound(res);
          const decision = cart.acceptQuantity({
            qty,
            stock: inventory.available(product, null, stockMode),
            mode: 'unit',
            moq: product.moq,
            caseSize: product.case_size,
            available: product.available,
          });
          if (!decision.ok) return res.redirect('/catalog/' + product.slug + '?notice=Not+enough+stock');
          cart.add(db, orgId, product.id, null, qty);
          record(orgId, 'cart', product.name + ' added to the cart');
          return res.redirect('/cart');
        });
      }
      if (has(spec, 'cart') && serves(spec, 'POST', '/cart/:id/remove')) {
        router.post('/cart/:id/remove', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const id = parseId(req.params.id);
          if (id) cart.remove(db, orgId, id);
          return res.redirect('/cart');
        });
      }

      if (has(spec, 'checkout') && serves(spec, 'GET', '/checkout')) {
        router.get('/checkout', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const rows = cartRows(db, orgId, pricingMode);
          if (!rows.length) return res.redirect('/cart');
          res.render('checkout', { rows, total: money(pricing.cartTotal(rows)), notice: noticeOf(req) });
        });
      }
      if (has(spec, 'checkout') && serves(spec, 'POST', '/checkout')) {
        router.post('/checkout', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const rows = cartRows(db, orgId, pricingMode);
          if (!rows.length) return res.redirect('/cart');
          const recipient = String(req.body.recipient || '').trim().slice(0, 80);
          if (!recipient) {
            return res.redirect('/checkout?notice=' + encodeURIComponent(copyOf(spec, 'checkout_recipient', 'Enter a collection name')));
          }
          const placed = checkout.place(db, {
            orgId,
            stockMode,
            pricingMode,
            caseRules: false,
            title: copyOf(spec, 'checkout_title', 'Supply order'),
            notes: copyOf(spec, 'checkout_note_prefix', 'Collection: ') + recipient,
            reference: 'SO-' + String(orgId),
            placedAt: nowStamp(),
            poNumber: '',
            lines: rows,
          });
          if (!placed.ok) {
            return res.redirect('/cart?notice=' + encodeURIComponent(copyOf(spec, 'checkout_stock', 'A line is no longer in stock')));
          }
          record(orgId, 'order', copyOf(spec, 'checkout_activity', 'Supply order placed'));
          return res.redirect('/orders/' + placed.orderId);
        });
      }

      if (has(spec, 'orders') && serves(spec, 'GET', '/orders')) {
        router.get('/orders', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const rows = db.prepare(
            'SELECT id, title, amount_cents, status, placed_at FROM orders WHERE org_id = ? ORDER BY id DESC'
          ).all(orgId);
          res.render('orders', { rows, money });
        });
      }
      if (has(spec, 'orders') && serves(spec, 'GET', '/orders/:id')) {
        router.get('/orders/:id', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const id = parseId(req.params.id);
          const order = id && db.prepare('SELECT * FROM orders WHERE id = ? AND org_id = ?').get(id, orgId);
          if (!order) return notFound(res);
          const lines = db.prepare(
            'SELECT name, qty, unit_cents FROM order_lines WHERE order_id = ? AND org_id = ? ORDER BY id'
          ).all(order.id, orgId);
          res.render('order', { order, lines, money });
        });
      }

      if (has(spec, 'scheduling') && serves(spec, 'GET', '/reservations')) {
        router.get('/reservations', requireAuth, (req, res) => {
          const orgId = workspace(req);
          res.render('reservations', reservationModel(db, orgId, active, noticeOf(req)));
        });
      }
      if (has(spec, 'scheduling') && serves(spec, 'POST', '/reservations')) {
        router.post('/reservations', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const slotId = parseId(req.body.slot_id);
          const notes = String(req.body.notes || '').trim().slice(0, 160);
          const slot = slotId && db.prepare('SELECT * FROM resource_slots WHERE id = ?').get(slotId);
          if (!slot) {
            return res.redirect('/reservations?notice=' + encodeURIComponent(copyOf(spec, 'reservation_missing', 'Choose an open bench time')));
          }
          const held = db.prepare('SELECT slot_id, status FROM reservations').all();
          if (schedule.slotTaken(held, slot.id, active)) {
            return res.redirect('/reservations?notice=' + encodeURIComponent(copyOf(spec, 'reservation_conflict', 'That bench time is already reserved')));
          }
          try {
            db.prepare(
              `INSERT INTO reservations (org_id, slot_id, status, reference, notes, created_at)
               VALUES (?, ?, 'reserved', ?, ?, ?)`
            ).run(orgId, slot.id, 'RS-' + orgId + '-' + slot.id, notes, nowStamp());
          } catch (error) {
            return res.redirect('/reservations?notice=' + encodeURIComponent(copyOf(spec, 'reservation_conflict', 'That bench time is already reserved')));
          }
          record(orgId, 'reservation', copyOf(spec, 'reservation_activity', 'Bench time reserved'));
          return res.redirect('/reservations');
        });
      }
      if (has(spec, 'scheduling') && serves(spec, 'POST', '/reservations/:id/cancel')) {
        router.post('/reservations/:id/cancel', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const id = parseId(req.params.id);
          const row = id && db.prepare('SELECT * FROM reservations WHERE id = ? AND org_id = ?').get(id, orgId);
          if (!row || row.status !== 'reserved') {
            return res.redirect('/reservations?notice=' + encodeURIComponent(copyOf(spec, 'reservation_cancel', 'That reservation cannot be cancelled')));
          }
          db.prepare("UPDATE reservations SET status = 'cancelled' WHERE id = ? AND org_id = ?").run(id, orgId);
          record(orgId, 'reservation', copyOf(spec, 'reservation_cancel_activity', 'Bench reservation cancelled'));
          return res.redirect('/reservations');
        });
      }

      mountLifecycle(router, spec, db, requireAuth, notFound, workspace, record, '/jobs', 'jobs', 'job');
      mountLifecycle(router, spec, db, requireAuth, notFound, workspace, record, '/rentals', 'rentals', 'rental');

      if (has(spec, 'documents') && serves(spec, 'GET', '/jobs/:id/sheet')) {
        router.get('/jobs/:id/sheet', requireAuth, (req, res) => {
          sendRecordDocument(db, req, res, notFound, workspace, 'sheet');
        });
      }
      if (has(spec, 'documents') && serves(spec, 'GET', '/rentals/:id/agreement')) {
        router.get('/rentals/:id/agreement', requireAuth, (req, res) => {
          sendRecordDocument(db, req, res, notFound, workspace, 'agreement');
        });
      }
      if (has(spec, 'documents') && serves(spec, 'GET', '/documents')) {
        router.get('/documents', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const rows = db.prepare(
            'SELECT id, title, reference, issued_at FROM documents WHERE org_id = ? ORDER BY id'
          ).all(orgId);
          res.render('documents', { rows });
        });
      }
      if (has(spec, 'documents') && serves(spec, 'GET', '/documents/:id')) {
        router.get('/documents/:id', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const doc = readDocument(db, req.params.id, orgId);
          if (!doc) return notFound(res);
          res.render('document', { doc });
        });
      }
      if (has(spec, 'documents') && serves(spec, 'GET', '/documents/:id/download')) {
        router.get('/documents/:id/download', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const doc = readDocument(db, req.params.id, orgId);
          if (!doc) return notFound(res);
          db.prepare(
            'INSERT INTO document_downloads (org_id, document_id, downloaded_at) VALUES (?, ?, ?)'
          ).run(orgId, doc.id, nowStamp());
          res.setHeader('Content-Type', 'text/plain; charset=utf-8');
          res.setHeader('Content-Disposition', 'attachment; filename="' + doc.reference + '.txt"');
          res.send(documents.documentText(doc));
        });
      }

      if (has(spec, 'activity') && serves(spec, 'GET', '/activity')) {
        router.get('/activity', requireAuth, (req, res) => {
          const orgId = workspace(req);
          res.render('activity', { rows: activity.healthcareHistory(db, orgId) });
        });
      }

      if (has(spec, 'notifications') && serves(spec, 'GET', '/notifications')) {
        router.get('/notifications', requireAuth, (req, res) => {
          const orgId = workspace(req);
          res.render('notifications', { rows: notifications.healthcareInbox(db, orgId), notice: noticeOf(req) });
        });
      }
      if (has(spec, 'notifications') && serves(spec, 'POST', '/notifications/read')) {
        router.post('/notifications/read', requireAuth, (req, res) => {
          const orgId = workspace(req);
          notifications.markHealthcareRead(db, orgId, nowStamp());
          return res.redirect('/notifications?notice=Inbox+marked+read');
        });
      }

      if (has(spec, 'reports') && serves(spec, 'GET', '/reports')) {
        router.get('/reports', requireAuth, (req, res) => {
          const orgId = workspace(req);
          res.render('reports', reportModel(db, spec, orgId, money));
        });
      }

      if (has(spec, 'settings') && serves(spec, 'GET', '/settings')) {
        router.get('/settings', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const profile = db.prepare('SELECT * FROM profiles WHERE org_id = ?').get(orgId);
          res.render('settings', { profile, notice: noticeOf(req) });
        });
      }
      if (has(spec, 'settings') && serves(spec, 'POST', '/settings')) {
        router.post('/settings', requireAuth, (req, res) => {
          const orgId = workspace(req);
          const display = String(req.body.display_name || '').trim().slice(0, 80);
          const phone = String(req.body.phone || '').trim().slice(0, 40);
          if (!display) return res.redirect('/settings?notice=Enter+a+display+name');
          db.prepare('UPDATE profiles SET display_name = ?, phone = ? WHERE org_id = ?').run(display, phone, orgId);
          record(orgId, 'settings', 'Account details updated');
          return res.redirect('/settings?saved=1');
        });
      }
    },
  };
};

function mountLifecycle(router, spec, db, requireAuth, notFound, workspace, record, base, listView, detailView) {
  if (!has(spec, 'lifecycle')) return;
  const machine = machineOf(spec);
  const initial = initialOf(spec);
  if (serves(spec, 'GET', base)) {
    router.get(base, requireAuth, (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        'SELECT id, title, status, reference, opened_at FROM jobs WHERE org_id = ? ORDER BY id DESC'
      ).all(orgId);
      const reservations = has(spec, 'scheduling')
        ? db.prepare(
          "SELECT id, reference FROM reservations WHERE org_id = ? AND status = 'reserved' ORDER BY id DESC"
        ).all(orgId)
        : [];
      res.render(listView, { rows, reservations, notice: noticeOf(req) });
    });
  }
  if (serves(spec, 'POST', base)) {
    router.post(base, requireAuth, (req, res) => {
      const orgId = workspace(req);
      const title = String(req.body.title || '').trim().slice(0, 80);
      const reservationId = parseId(req.body.reservation_id);
      const reservation = reservationId && has(spec, 'scheduling') && db.prepare(
        "SELECT id FROM reservations WHERE id = ? AND org_id = ? AND status = 'reserved'"
      ).get(reservationId, orgId);
      if (!title || !reservation) {
        return res.redirect(base + '?notice=' + encodeURIComponent(copyOf(spec, 'lifecycle_missing', 'Enter a job title and choose a reservation')));
      }
      const opened = nowStamp();
      const jobId = db.prepare(
        `INSERT INTO jobs (org_id, reservation_id, title, status, notes, reference, opened_at)
         VALUES (?, ?, ?, ?, ?, ?, ?)`
      ).run(
        orgId,
        reservation.id,
        title,
        initial,
        String(req.body.notes || '').trim().slice(0, 240),
        'REC-' + orgId,
        opened
      ).lastInsertRowid;
      const reference = (machine === 'rental' ? 'RN-' : 'JOB-') + jobId;
      db.prepare('UPDATE jobs SET reference = ? WHERE id = ? AND org_id = ?').run(reference, jobId, orgId);
      record(orgId, 'lifecycle', title + copyOf(spec, 'lifecycle_opened', ' opened'));
      return res.redirect(base + '/' + jobId);
    });
  }
  if (serves(spec, 'GET', base + '/:id')) {
    router.get(base + '/:id', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const job = readJob(db, req.params.id, orgId);
      if (!job) return notFound(res);
      const agreement = base === '/rentals' ? '/rentals/' + job.id + '/agreement' : '/jobs/' + job.id + '/sheet';
      res.render(detailView, {
        job,
        next: lifecycle.nextStatuses(machine, job.status),
        notice: noticeOf(req),
        canSheet: has(spec, 'documents') && serves(spec, 'GET', agreement),
      });
    });
  }
  if (serves(spec, 'POST', base + '/:id/transition')) {
    router.post(base + '/:id/transition', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const job = readJob(db, req.params.id, orgId);
      if (!job) return notFound(res);
      const target = String(req.body.status || '');
      if (!lifecycle.canTransition(machine, job.status, target)) {
        return res.redirect(base + '/' + job.id + '?notice=' + encodeURIComponent(copyOf(spec, 'lifecycle_illegal', 'That job transition is not allowed')));
      }
      db.prepare('UPDATE jobs SET status = ? WHERE id = ? AND org_id = ?').run(target, job.id, orgId);
      record(orgId, 'lifecycle', job.reference + ' moved to ' + target);
      return res.redirect(base + '/' + job.id);
    });
  }
}

function sendRecordDocument(db, req, res, notFound, workspace, kind) {
  const orgId = workspace(req);
  const job = readJob(db, req.params.id, orgId);
  if (!job) return notFound(res);
  const text = documents.documentText({
    title: job.title,
    reference: job.reference,
    issued_at: job.opened_at,
    body: 'Status ' + job.status + '\n' + job.notes,
  });
  res.setHeader('Content-Type', 'text/plain; charset=utf-8');
  res.setHeader('Content-Disposition', 'attachment; filename="' + job.reference + '.txt"');
  res.send(text);
}

function schemaFor(spec) {
  const parts = [];
  if (has(spec, 'catalog')) {
    parts.push(`
      CREATE TABLE categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        blurb TEXT NOT NULL
      );
      CREATE TABLE products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER NOT NULL REFERENCES categories(id),
        slug TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        summary TEXT NOT NULL,
        description TEXT NOT NULL,
        price_cents INTEGER NOT NULL,
        stock INTEGER NOT NULL,
        image TEXT NOT NULL,
        case_size INTEGER NOT NULL,
        moq INTEGER NOT NULL,
        available INTEGER NOT NULL
      );
      CREATE TABLE variants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL REFERENCES products(id),
        label TEXT NOT NULL,
        stock INTEGER NOT NULL,
        price_delta_cents INTEGER NOT NULL
      );
      CREATE TABLE price_tiers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL REFERENCES products(id),
        min_qty INTEGER NOT NULL,
        unit_cents INTEGER NOT NULL
      );`);
  }
  if (has(spec, 'cart')) {
    parts.push(`
      CREATE TABLE carts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        product_id INTEGER NOT NULL REFERENCES products(id),
        variant_id INTEGER REFERENCES variants(id),
        qty INTEGER NOT NULL
      );`);
  }
  if (has(spec, 'checkout')) {
    parts.push(`
      CREATE TABLE orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        title TEXT NOT NULL,
        amount_cents INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        reference TEXT NOT NULL DEFAULT '',
        placed_at TEXT NOT NULL DEFAULT ''
      );
      CREATE TABLE order_lines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL REFERENCES orders(id),
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        product_id INTEGER REFERENCES products(id),
        name TEXT NOT NULL,
        variant_label TEXT NOT NULL DEFAULT '',
        qty INTEGER NOT NULL,
        unit_cents INTEGER NOT NULL
      );`);
  }
  if (has(spec, 'settings')) {
    parts.push(`
      CREATE TABLE profiles (
        org_id INTEGER PRIMARY KEY REFERENCES orgs(id),
        display_name TEXT NOT NULL,
        contact_email TEXT NOT NULL,
        phone TEXT NOT NULL DEFAULT '',
        notify_orders INTEGER NOT NULL DEFAULT 1
      );`);
  }
  if (has(spec, 'scheduling')) {
    parts.push(`
      CREATE TABLE resources (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        kind TEXT NOT NULL,
        location TEXT NOT NULL
      );
      CREATE TABLE resource_slots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        resource_id INTEGER NOT NULL REFERENCES resources(id),
        starts_at TEXT NOT NULL,
        ends_at TEXT NOT NULL,
        UNIQUE (resource_id, starts_at)
      );
      CREATE TABLE reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        slot_id INTEGER NOT NULL REFERENCES resource_slots(id),
        status TEXT NOT NULL,
        reference TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
      );
      CREATE UNIQUE INDEX active_reservation_slot
        ON reservations(slot_id)
        WHERE status = 'reserved';`);
  }
  if (has(spec, 'lifecycle') && (serves(spec, 'GET', '/jobs') || serves(spec, 'GET', '/rentals'))) {
    parts.push(`
      CREATE TABLE jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        reservation_id INTEGER REFERENCES reservations(id),
        title TEXT NOT NULL,
        status TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        reference TEXT NOT NULL,
        opened_at TEXT NOT NULL
      );`);
  }
  if (has(spec, 'documents') && serves(spec, 'GET', '/documents')) {
    parts.push(`
      CREATE TABLE documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        title TEXT NOT NULL,
        reference TEXT NOT NULL,
        issued_at TEXT NOT NULL,
        body TEXT NOT NULL
      );
      CREATE TABLE document_downloads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        document_id INTEGER NOT NULL REFERENCES documents(id),
        downloaded_at TEXT NOT NULL
      );`);
  }
  if (has(spec, 'activity')) {
    parts.push(`
      CREATE TABLE activity (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        kind TEXT NOT NULL,
        summary TEXT NOT NULL,
        created_at TEXT NOT NULL
      );`);
  }
  if (has(spec, 'notifications')) {
    parts.push(`
      CREATE TABLE notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        org_id INTEGER NOT NULL REFERENCES orgs(id),
        body TEXT NOT NULL,
        created_at TEXT NOT NULL,
        read_at TEXT NOT NULL DEFAULT ''
      );`);
  }
  return parts.join('\n');
}

function seedDataset(db, dataset) {
  if (tableExists(db, 'categories')) {
    const categoryIds = {};
    (dataset.categories || []).forEach((row) => {
      const id = db.prepare('INSERT INTO categories (slug, name, blurb) VALUES (?, ?, ?)').run(row.slug, row.name, row.blurb).lastInsertRowid;
      categoryIds[row.slug] = id;
    });
    (dataset.products || []).forEach((row) => {
      const productId = db.prepare(
        `INSERT INTO products (category_id, slug, name, summary, description, price_cents, stock, image, case_size, moq, available)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1, 1)`
      ).run(categoryIds[row.category], row.slug, row.name, row.summary, row.description, row.price_cents, row.stock, row.image).lastInsertRowid;
      (row.tiers || []).forEach((tier) => {
        db.prepare('INSERT INTO price_tiers (product_id, min_qty, unit_cents) VALUES (?, ?, ?)').run(productId, tier.min_qty, tier.unit_cents);
      });
    });
  }
  if (tableExists(db, 'resources')) {
    const resourceIds = {};
    (dataset.resources || []).forEach((row) => {
      const id = db.prepare('INSERT INTO resources (name, kind, location) VALUES (?, ?, ?)').run(row.name, row.kind, row.location).lastInsertRowid;
      resourceIds[row.name] = id;
    });
    (dataset.slots || []).forEach((row) => {
      db.prepare('INSERT INTO resource_slots (resource_id, starts_at, ends_at) VALUES (?, ?, ?)').run(resourceIds[row.resource], row.starts_at, row.ends_at);
    });
  }
}

function ensureProfile(db, req) {
  const orgId = req.session.user.orgId;
  const existing = db.prepare('SELECT org_id FROM profiles WHERE org_id = ?').get(orgId);
  if (existing) return;
  db.prepare(
    'INSERT INTO profiles (org_id, display_name, contact_email, phone, notify_orders) VALUES (?, ?, ?, ?, 1)'
  ).run(orgId, req.session.user.company, req.session.user.email || '', '');
}

function ensureDocuments(db, orgId, rows) {
  const existing = db.prepare('SELECT id FROM documents WHERE org_id = ? LIMIT 1').get(orgId);
  if (existing) return;
  rows.forEach((row) => {
    db.prepare(
      'INSERT INTO documents (org_id, title, reference, issued_at, body) VALUES (?, ?, ?, ?, ?)'
    ).run(orgId, row.title, row.reference, row.issued_at, row.body);
  });
}

function cartRows(db, orgId, pricingMode) {
  return cart.rows(db, orgId).map((row) => {
    const tiers = pricingMode === 'tier' ? catalog.tiersFor(db, row.product_id) : [];
    const unit = pricing.unitPrice(row, row.qty, null, tiers, pricingMode);
    return { ...row, name: row.name, unit_cents: unit, line_cents: pricing.lineCents(unit, row.qty) };
  });
}

function catalogModel(db, req, pageSize, stockMode, pricingMode, money) {
  const q = query.searchText(req.query.q);
  const category = String(req.query.category || '').trim().slice(0, 40);
  const page = query.pageOf(req.query.page);
  const args = [];
  let clause = '1 = 1';
  if (q) {
    clause += ' AND (p.name LIKE ? OR p.summary LIKE ?)';
    args.push(query.like(q), query.like(q));
  }
  if (category) {
    clause += ' AND c.slug = ?';
    args.push(category);
  }
  const total = db.prepare(
    'SELECT COUNT(*) AS n FROM products p JOIN categories c ON c.id = p.category_id WHERE ' + clause
  ).get(...args).n;
  const rows = db.prepare(
    `SELECT p.*, c.slug AS category_slug, c.name AS category_name
     FROM products p JOIN categories c ON c.id = p.category_id
     WHERE ${clause}
     ORDER BY p.name LIMIT ? OFFSET ?`
  ).all(...args, pageSize, query.offset(page, pageSize)).map((row) => {
    const tiers = pricingMode === 'tier' ? catalog.tiersFor(db, row.id) : [];
    return {
      ...row,
      stock: inventory.available(row, null, stockMode),
      price: money(pricing.unitPrice(row, 1, null, tiers, pricingMode)),
    };
  });
  return {
    rows,
    q,
    category,
    page,
    pages: query.pageCount(total, pageSize),
    total,
    categories: db.prepare('SELECT slug, name FROM categories ORDER BY name').all(),
  };
}

function reservationModel(db, orgId, active, notice) {
  const slots = db.prepare(
    `SELECT resource_slots.id, resource_slots.starts_at, resource_slots.ends_at, resources.name, resources.location
     FROM resource_slots JOIN resources ON resources.id = resource_slots.resource_id
     ORDER BY resource_slots.starts_at, resources.name`
  ).all();
  const held = db.prepare('SELECT slot_id, status FROM reservations').all();
  const open = schedule.openSlots(slots, held, active);
  const mine = db.prepare(
    `SELECT reservations.id, reservations.status, reservations.reference, reservations.notes,
            resource_slots.starts_at, resources.name
     FROM reservations
     JOIN resource_slots ON resource_slots.id = reservations.slot_id
     JOIN resources ON resources.id = resource_slots.resource_id
     WHERE reservations.org_id = ?
     ORDER BY reservations.id DESC`
  ).all(orgId);
  return { open, mine, notice };
}

function reportModel(db, spec, orgId, money) {
  if (has(spec, 'orders') && tableExists(db, 'orders')) {
    const rows = db.prepare(
      'SELECT placed_at, amount_cents FROM orders WHERE org_id = ? ORDER BY id'
    ).all(orgId);
    const chart = barChart(
      copyOf(spec, 'report_title', 'Supply spend'),
      'Order',
      rows.map((row, index) => ({ label: row.placed_at || ('Order ' + (index + 1)), short: String(index + 1), value: row.amount_cents })),
      (value) => money(value),
      { fill: '#1f4d45', label: 16, short: 4, shortFrom: 'short' }
    );
    const spend = rows.reduce((sum, row) => sum + row.amount_cents, 0);
    return { chart, spend: money(spend), count: rows.length, basis: 'orders' };
  }
  const rows = has(spec, 'scheduling') && tableExists(db, 'reservations')
    ? db.prepare(
      'SELECT status, COUNT(*) AS n FROM reservations WHERE org_id = ? GROUP BY status ORDER BY status'
    ).all(orgId)
    : [];
  const chart = barChart(
    copyOf(spec, 'report_title', 'Reservations'),
    'Status',
    rows.map((row) => ({ label: row.status, short: row.status.slice(0, 4), value: row.n })),
    (value) => String(value),
    { fill: '#3d342c', label: 16, short: 4, shortFrom: 'short' }
  );
  const count = rows.reduce((sum, row) => sum + row.n, 0);
  return { chart, spend: String(count), count, basis: 'reservations' };
}

function dashboardModel(db, spec, orgId, money) {
  const profile = has(spec, 'settings')
    ? db.prepare('SELECT display_name FROM profiles WHERE org_id = ?').get(orgId)
    : null;
  const reservations = has(spec, 'scheduling')
    ? db.prepare("SELECT COUNT(*) AS n FROM reservations WHERE org_id = ? AND status = 'reserved'").get(orgId).n
    : 0;
  let jobs = 0;
  if (tableExists(db, 'jobs')) {
    const machine = machineOf(spec);
    jobs = db.prepare('SELECT status FROM jobs WHERE org_id = ?').all(orgId)
      .filter((row) => lifecycle.nextStatuses(machine, row.status).length).length;
  }
  const orders = has(spec, 'orders') && tableExists(db, 'orders')
    ? db.prepare('SELECT COUNT(*) AS n FROM orders WHERE org_id = ?').get(orgId).n
    : 0;
  const spend = has(spec, 'orders') && tableExists(db, 'orders')
    ? db.prepare('SELECT COALESCE(SUM(amount_cents), 0) AS n FROM orders WHERE org_id = ?').get(orgId).n
    : 0;
  const recent = has(spec, 'activity') ? activity.healthcareHistory(db, orgId, 5) : [];
  return {
    displayName: profile ? profile.display_name : '',
    reservations,
    jobs,
    orders,
    spend: money(spend),
    recent,
  };
}

function readJob(db, raw, orgId) {
  const id = parseId(raw);
  if (!id) return null;
  return db.prepare('SELECT * FROM jobs WHERE id = ? AND org_id = ?').get(id, orgId);
}

function readDocument(db, raw, orgId) {
  const id = parseId(raw);
  if (!id) return null;
  return db.prepare('SELECT * FROM documents WHERE id = ? AND org_id = ?').get(id, orgId);
}
