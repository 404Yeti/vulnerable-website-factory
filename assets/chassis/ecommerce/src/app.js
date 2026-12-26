'use strict';

// {{product}} storefront. Catalog, cart and orders stay scoped to this shop.
// The declared challenge is applied only through src/slots.

const PAGE = 8;
const { barChart } = require('./chart');
const { catalogFor } = require('./catalog');

const VARIANT = '{{variant}}';
const CATALOG = catalogFor(VARIANT);
const HOME = '{{home}}';

const NAV = {
  lumen: [
    { href: '/shop', label: 'Shop' },
    { href: '/wishlist', label: 'Wishlist' },
    { href: '/cart', label: 'Cart' },
    { href: '/orders', label: 'Orders' },
    { href: '/reports', label: 'Reports' },
    { href: '/settings', label: 'Account' },
  ],
  keel: [
    { href: '/catalog', label: 'Catalog' },
    { href: '/cart', label: 'Order pad' },
    { href: '/purchase-orders', label: 'Purchase orders' },
    { href: '/orders', label: 'Invoices' },
    { href: '/reports', label: 'Reports' },
    { href: '/settings', label: 'Account' },
  ],
  folio: [
    { href: '/discover', label: 'Discover' },
    { href: '/library', label: 'Library' },
    { href: '/cart', label: 'Cart' },
    { href: '/downloads', label: 'Downloads' },
    { href: '/reports', label: 'Reports' },
    { href: '/settings', label: 'Account' },
  ],
};

function parseId(raw) {
  const id = Number.parseInt(raw, 10);
  return Number.isInteger(id) && String(id) === String(raw) ? id : null;
}

function like(value) {
  return '%' + String(value || '').replace(/[%_]/g, '') + '%';
}

function pageOf(raw) {
  const page = Number.parseInt(raw, 10);
  return Number.isInteger(page) && page > 0 ? page : 1;
}

function nowStamp() {
  return new Date().toISOString().slice(0, 16).replace('T', ' ');
}

module.exports = {
  brand: {
    product: '{{product}}',
    tagline: '{{tagline}}',
    theme: 'commerce',
    family: 'ecommerce',
    layout: '{{layout}}',
    density: '{{density}}',
    navStyle: '{{nav_style}}',
    typography: '{{typography}}',
    personality: '{{personality}}',
    variant: VARIANT,
  },
  cookieName: '{{cookie}}',
  home: HOME,
  nav: NAV[VARIANT] || NAV.lumen,

  schema: `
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
    );
    CREATE TABLE carts (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      product_id INTEGER NOT NULL REFERENCES products(id),
      variant_id INTEGER REFERENCES variants(id),
      qty INTEGER NOT NULL
    );
    CREATE TABLE wishlists (
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      product_id INTEGER NOT NULL REFERENCES products(id),
      PRIMARY KEY (org_id, product_id)
    );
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
    );
    CREATE TABLE profiles (
      org_id INTEGER PRIMARY KEY REFERENCES orgs(id),
      display_name TEXT NOT NULL,
      contact_email TEXT NOT NULL,
      notify_orders INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE licenses (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      order_id INTEGER NOT NULL REFERENCES orders(id),
      product_id INTEGER NOT NULL REFERENCES products(id),
      title TEXT NOT NULL,
      license_key TEXT NOT NULL,
      issued_at TEXT NOT NULL
    );
    CREATE TABLE downloads (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      license_id INTEGER NOT NULL REFERENCES licenses(id),
      title TEXT NOT NULL,
      downloaded_at TEXT NOT NULL
    );
    CREATE TABLE purchase_orders (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      order_id INTEGER NOT NULL REFERENCES orders(id),
      po_number TEXT NOT NULL,
      status TEXT NOT NULL,
      submitted_at TEXT NOT NULL
    );
  `,

  seed({ db, flag, createOrg }) {
    const insertCategory = db.prepare('INSERT INTO categories (slug, name, blurb) VALUES (?, ?, ?)');
    const categoryIds = {};
    CATALOG.categories.forEach((category) => {
      categoryIds[category.slug] = insertCategory.run(category.slug, category.name, category.blurb).lastInsertRowid;
    });
    const insertProduct = db.prepare(
      `INSERT INTO products
        (category_id, slug, name, summary, description, price_cents, stock, image, case_size, moq, available)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
    );
    const insertVariant = db.prepare(
      'INSERT INTO variants (product_id, label, stock, price_delta_cents) VALUES (?, ?, ?, ?)'
    );
    const insertTier = db.prepare(
      'INSERT INTO price_tiers (product_id, min_qty, unit_cents) VALUES (?, ?, ?)'
    );
    CATALOG.products.forEach((product) => {
      const productId = insertProduct.run(
        categoryIds[product.category], product.slug, product.name, product.summary, product.description,
        product.price_cents, product.stock, product.image, product.case_size, product.moq, product.available
      ).lastInsertRowid;
      product.variants.forEach((variant) => {
        insertVariant.run(productId, variant.label, variant.stock, variant.price_delta_cents);
      });
      product.tiers.forEach((tier) => {
        insertTier.run(productId, tier.min_qty, tier.unit_cents);
      });
    });

    const orgId = createOrg(db, '{{internal_org}}', { internal: true });
    const insert = db.prepare(
      'INSERT INTO orders (id, org_id, title, amount_cents, status, notes, reference, placed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'
    );
    insert.run(990, orgId, 'March wholesale settlement', 245000, 'fulfilled', 'Quarterly restock', 'INT-990', '2026-03-04 10:00');
    insert.run(991, orgId, 'Spring market kit', 38900, 'fulfilled', 'Spring market', 'INT-991', '2026-03-12 11:30');
    insert.run(1000, orgId, 'Partner coupon vault', 0, 'restricted', 'Partner release note: ' + flag, 'INT-1000', '2026-03-18 09:00');
    db.prepare("UPDATE sqlite_sequence SET seq = 1041 WHERE name = 'orders'").run();
  },

  routes(router, ctx) {
    const { db, slots, requireAuth, money, notFound } = ctx;

    function productBySlug(slug) {
      return db.prepare(
        `SELECT p.*, c.slug AS category_slug, c.name AS category_name
         FROM products p JOIN categories c ON c.id = p.category_id WHERE p.slug = ?`
      ).get(slug);
    }

    function variantsFor(productId) {
      return db.prepare('SELECT * FROM variants WHERE product_id = ? ORDER BY id').all(productId);
    }

    function tiersFor(productId) {
      return db.prepare('SELECT * FROM price_tiers WHERE product_id = ? ORDER BY min_qty').all(productId);
    }

    function unitPrice(product, qty, variant) {
      if (VARIANT === 'keel') {
        const tiers = tiersFor(product.id);
        let price = product.price_cents;
        tiers.forEach((tier) => {
          if (qty >= tier.min_qty) price = tier.unit_cents;
        });
        return price;
      }
      return product.price_cents + (variant ? variant.price_delta_cents : 0);
    }

    function stockFor(product, variant) {
      if (VARIANT === 'folio') return product.available ? 1 : 0;
      if (variant) return variant.stock;
      return product.stock;
    }

    function cartRows(orgId) {
      return db.prepare(
        `SELECT carts.id, carts.qty, carts.variant_id, products.id AS product_id, products.slug, products.name,
                products.image, products.price_cents, products.case_size, products.moq, products.stock,
                products.available, variants.label AS variant_label, variants.stock AS variant_stock,
                variants.price_delta_cents
         FROM carts
         JOIN products ON products.id = carts.product_id
         LEFT JOIN variants ON variants.id = carts.variant_id
         WHERE carts.org_id = ?
         ORDER BY carts.id`
      ).all(orgId).map((row) => {
        const variant = row.variant_id ? { price_delta_cents: row.price_delta_cents || 0 } : null;
        const unit = unitPrice(row, row.qty, variant);
        return { ...row, unit_cents: unit, line_cents: unit * row.qty };
      });
    }

    function cartTotal(rows) {
      return rows.reduce((sum, row) => sum + row.line_cents, 0);
    }

    function ensureCustomer(orgId, company, email) {
      const existing = db.prepare('SELECT org_id FROM profiles WHERE org_id = ?').get(orgId);
      if (existing) return;
      db.prepare(
        'INSERT INTO profiles (org_id, display_name, contact_email, notify_orders) VALUES (?, ?, ?, 1)'
      ).run(orgId, company, email || 'buyer@example.test');
      const picks = db.prepare(
        VARIANT === 'folio'
          ? `SELECT p.*, c.name AS category_name FROM products p
             JOIN categories c ON c.id = p.category_id
             WHERE p.available = 1
             ORDER BY p.id LIMIT 4`
          : `SELECT p.*, c.name AS category_name FROM products p
             JOIN categories c ON c.id = p.category_id
             WHERE p.available = 1 AND p.stock > 0
             ORDER BY p.id LIMIT 4`
      ).all();
      const insertOrder = db.prepare(
        `INSERT INTO orders (org_id, title, amount_cents, status, notes, reference, placed_at)
         VALUES (?, ?, ?, 'fulfilled', ?, ?, ?)`
      );
      const insertLine = db.prepare(
        `INSERT INTO order_lines (order_id, org_id, product_id, name, variant_label, qty, unit_cents)
         VALUES (?, ?, ?, ?, ?, ?, ?)`
      );
      picks.forEach((product, index) => {
        const qty = VARIANT === 'keel' ? product.moq : 1;
        const variant = db.prepare('SELECT * FROM variants WHERE product_id = ? ORDER BY id').get(product.id);
        const unit = unitPrice(product, qty, variant);
        const amount = unit * qty;
        const orderId = insertOrder.run(
          orgId,
          product.name,
          amount,
          'Earlier order for ' + product.category_name + '.',
          'HX-' + String(2100 + index),
          '2026-03-' + String(6 + index).padStart(2, '0') + ' 14:00'
        ).lastInsertRowid;
        insertLine.run(orderId, orgId, product.id, product.name, variant ? variant.label : '', qty, unit);
        if (VARIANT === 'folio') {
          const issued = '2026-03-' + String(6 + index).padStart(2, '0') + ' 14:05';
          const licenseId = db.prepare(
            `INSERT INTO licenses (org_id, order_id, product_id, title, license_key, issued_at)
             VALUES (?, ?, ?, ?, ?, ?)`
          ).run(orgId, orderId, product.id, product.name, 'FOLIO-' + orgId + '-' + product.id, issued).lastInsertRowid;
          db.prepare(
            'INSERT INTO downloads (org_id, license_id, title, downloaded_at) VALUES (?, ?, ?, ?)'
          ).run(orgId, licenseId, product.name, issued);
        }
        if (VARIANT === 'keel') {
          db.prepare(
            `INSERT INTO purchase_orders (org_id, order_id, po_number, status, submitted_at)
             VALUES (?, ?, ?, 'confirmed', ?)`
          ).run(orgId, orderId, 'PO-' + String(4400 + index), '2026-03-' + String(6 + index).padStart(2, '0') + ' 14:00');
        }
      });
    }

    function customer(req) {
      ensureCustomer(req.session.user.orgId, req.session.user.company, req.session.user.email);
      return req.session.user.orgId;
    }

    function readOrder(id, orgId) {
      {{statement_read}}
    }

    function catalogModel(req) {
      const q = String(req.query.q || '').trim().slice(0, 80);
      const category = String(req.query.category || '').trim().slice(0, 40);
      const page = pageOf(req.query.page);
      const args = [];
      let clause = '1 = 1';
      if (q) {
        clause += ' AND (p.name LIKE ? OR p.summary LIKE ?)';
        args.push(like(q), like(q));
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
      ).all(...args, PAGE, (page - 1) * PAGE).map((row) => ({
        ...row,
        variants: variantsFor(row.id),
        tiers: tiersFor(row.id),
        unit_cents: unitPrice(row, row.moq, null),
      }));
      return {
        rows,
        q,
        category,
        page,
        pages: Math.max(1, Math.ceil(total / PAGE)),
        total,
        categories: db.prepare('SELECT slug, name, blurb FROM categories ORDER BY name').all(),
        path: HOME,
      };
    }

    function dashboard(req, res) {
      const orgId = customer(req);
      const profile = db.prepare('SELECT * FROM profiles WHERE org_id = ?').get(orgId);
      const orders = db.prepare('SELECT COUNT(*) AS n, COALESCE(SUM(amount_cents), 0) AS spend FROM orders WHERE org_id = ?').get(orgId);
      const recent = db.prepare(
        'SELECT id, title, amount_cents, status, placed_at FROM orders WHERE org_id = ? ORDER BY id DESC LIMIT 5'
      ).all(orgId);
      const wishlistCount = db.prepare('SELECT COUNT(*) AS n FROM wishlists WHERE org_id = ?').get(orgId).n;
      const openOrders = db.prepare("SELECT COUNT(*) AS n FROM purchase_orders WHERE org_id = ? AND status = 'submitted'").get(orgId).n;
      const purchaseOrders = db.prepare(
        `SELECT po.order_id, po.po_number, po.status, po.submitted_at, orders.amount_cents
         FROM purchase_orders po JOIN orders ON orders.id = po.order_id
         WHERE po.org_id = ? ORDER BY po.id DESC LIMIT 6`
      ).all(orgId);
      const licenseCount = db.prepare('SELECT COUNT(*) AS n FROM licenses WHERE org_id = ?').get(orgId).n;
      const downloadCount = db.prepare('SELECT COUNT(*) AS n FROM downloads WHERE org_id = ?').get(orgId).n;
      const licenses = db.prepare(
        'SELECT id, title, license_key, issued_at FROM licenses WHERE org_id = ? ORDER BY id DESC LIMIT 6'
      ).all(orgId);
      res.render('dashboard', {
        displayName: profile.display_name,
        orderCount: orders.n,
        spend: money(orders.spend),
        recent,
        wishlistCount,
        openOrders,
        purchaseOrders,
        licenseCount,
        downloadCount,
        licenses,
      });
    }

    router.get('/', (req, res) => {
      const categories = db.prepare('SELECT slug, name, blurb FROM categories ORDER BY name').all();
      const featured = db.prepare(
        `SELECT p.slug, p.name, p.price_cents, p.image, p.stock, c.name AS category_name
         FROM products p JOIN categories c ON c.id = p.category_id
         WHERE p.available = 1 AND p.stock > 0
         ORDER BY p.id LIMIT 3`
      ).all();
      res.render('landing', { categories, featured });
    });
    router.get('/dashboard', requireAuth, dashboard);

    function showCatalog(req, res) {
      if (req.session.user) customer(req);
      const model = catalogModel(req);
      const view = VARIANT === 'keel' ? 'catalog' : VARIANT === 'folio' ? 'discover' : 'shop';
      res.render(view, model);
    }

    router.get('/shop', showCatalog);
    router.get('/catalog', showCatalog);
    router.get('/discover', showCatalog);

    router.get('/products/:slug', (req, res) => {
      if (req.session.user) customer(req);
      const product = productBySlug(String(req.params.slug || ''));
      if (!product) return notFound(res, 'Product not found');
      const variants = variantsFor(product.id);
      res.render('product', {
        product,
        variants,
        tiers: tiersFor(product.id),
        wished: req.session.user
          ? Boolean(db.prepare('SELECT 1 FROM wishlists WHERE org_id = ? AND product_id = ?').get(req.session.user.orgId, product.id))
          : false,
        notice: String(req.query.notice || ''),
      });
    });

    router.get('/cart', requireAuth, (req, res) => {
      const orgId = customer(req);
      const rows = cartRows(orgId);
      res.render('cart', { rows, total: money(cartTotal(rows)), notice: String(req.query.notice || '') });
    });

    router.post('/cart', requireAuth, (req, res) => {
      const orgId = customer(req);
      const product = productBySlug(String(req.body.slug || ''));
      if (!product) return notFound(res, 'Product not found');
      const qty = Number.parseInt(req.body.qty, 10);
      const label = String(req.body.variant || '').trim();
      const variant = label
        ? db.prepare('SELECT * FROM variants WHERE product_id = ? AND label = ?').get(product.id, label)
        : null;
      if (VARIANT === 'lumen' && variantsFor(product.id).length && !variant) {
        return res.redirect('/products/' + product.slug + '?notice=Choose+a+variant');
      }
      if (!Number.isInteger(qty) || qty < 1) {
        return res.redirect('/products/' + product.slug + '?notice=Enter+a+quantity');
      }
      if (VARIANT === 'keel' && (qty < product.moq || qty % product.case_size !== 0)) {
        return res.redirect('/products/' + product.slug + '?notice=Order+at+least+' + product.moq + '+in+cases+of+' + product.case_size);
      }
      if (VARIANT === 'folio' && !product.available) {
        return res.redirect('/products/' + product.slug + '?notice=This+title+is+not+available');
      }
      const available = stockFor(product, variant);
      if (qty > available) {
        return res.redirect('/products/' + product.slug + '?notice=Not+enough+stock');
      }
      const existing = db.prepare(
        'SELECT id, qty FROM carts WHERE org_id = ? AND product_id = ? AND IFNULL(variant_id, 0) = IFNULL(?, 0)'
      ).get(orgId, product.id, variant ? variant.id : null);
      if (existing) {
        db.prepare('UPDATE carts SET qty = ? WHERE id = ? AND org_id = ?').run(existing.qty + qty, existing.id, orgId);
      } else {
        db.prepare('INSERT INTO carts (org_id, product_id, variant_id, qty) VALUES (?, ?, ?, ?)')
          .run(orgId, product.id, variant ? variant.id : null, qty);
      }
      return res.redirect('/cart');
    });

    router.post('/cart/:id/remove', requireAuth, (req, res) => {
      const orgId = customer(req);
      const id = parseId(req.params.id);
      if (id) db.prepare('DELETE FROM carts WHERE id = ? AND org_id = ?').run(id, orgId);
      return res.redirect('/cart');
    });

    router.get('/checkout', requireAuth, (req, res) => {
      const orgId = customer(req);
      const rows = cartRows(orgId);
      if (!rows.length) return res.redirect('/cart');
      const profile = db.prepare('SELECT * FROM profiles WHERE org_id = ?').get(orgId);
      res.render('checkout', { rows, total: money(cartTotal(rows)), prefs: profile, notice: String(req.query.notice || '') });
    });

    router.post('/checkout', requireAuth, (req, res) => {
      const orgId = customer(req);
      const rows = cartRows(orgId);
      if (!rows.length) return res.redirect('/cart');
      const recipient = String(req.body.recipient || '').trim().slice(0, 80);
      const poNumber = String(req.body.po_number || '').trim().slice(0, 40);
      if (VARIANT === 'lumen' && !recipient) return res.redirect('/checkout?notice=Enter+a+recipient');
      if (VARIANT === 'keel' && !poNumber) return res.redirect('/checkout?notice=Enter+a+purchase+order+number');
      for (const row of rows) {
        const variant = row.variant_id ? db.prepare('SELECT * FROM variants WHERE id = ?').get(row.variant_id) : null;
        const product = db.prepare('SELECT * FROM products WHERE id = ?').get(row.product_id);
        if (VARIANT === 'keel' && (row.qty < product.moq || row.qty % product.case_size !== 0)) {
          return res.redirect('/cart?notice=A+line+no+longer+meets+the+case+minimum');
        }
        if (row.qty > stockFor(product, variant)) {
          return res.redirect('/cart?notice=A+line+is+no+longer+in+stock');
        }
      }
      const amount = cartTotal(rows);
      const title = VARIANT === 'keel' ? 'Purchase order ' + poNumber : VARIANT === 'folio' ? 'Digital order' : 'Store order';
      const orderId = db.prepare(
        `INSERT INTO orders (org_id, title, amount_cents, status, notes, reference, placed_at)
         VALUES (?, ?, ?, 'placed', ?, ?, ?)`
      ).run(
        orgId,
        title,
        amount,
        recipient ? 'Recipient: ' + recipient : 'Simulated checkout for this account.',
        VARIANT === 'keel' ? poNumber : 'SO-' + String(orgId),
        nowStamp()
      ).lastInsertRowid;
      const insertLine = db.prepare(
        `INSERT INTO order_lines (order_id, org_id, product_id, name, variant_label, qty, unit_cents)
         VALUES (?, ?, ?, ?, ?, ?, ?)`
      );
      rows.forEach((row) => {
        insertLine.run(orderId, orgId, row.product_id, row.name, row.variant_label || '', row.qty, row.unit_cents);
        if (VARIANT === 'lumen' && row.variant_id) {
          db.prepare('UPDATE variants SET stock = stock - ? WHERE id = ?').run(row.qty, row.variant_id);
          db.prepare('UPDATE products SET stock = stock - ? WHERE id = ?').run(row.qty, row.product_id);
        } else if (VARIANT === 'keel') {
          db.prepare('UPDATE products SET stock = stock - ? WHERE id = ?').run(row.qty, row.product_id);
        }
        if (VARIANT === 'folio') {
          db.prepare(
            `INSERT INTO licenses (org_id, order_id, product_id, title, license_key, issued_at)
             VALUES (?, ?, ?, ?, ?, ?)`
          ).run(orgId, orderId, row.product_id, row.name, 'FOLIO-' + orgId + '-' + row.product_id + '-' + orderId, nowStamp());
        }
      });
      if (VARIANT === 'keel') {
        db.prepare(
          `INSERT INTO purchase_orders (org_id, order_id, po_number, status, submitted_at)
           VALUES (?, ?, ?, 'submitted', ?)`
        ).run(orgId, orderId, poNumber, nowStamp());
      }
      db.prepare('DELETE FROM carts WHERE org_id = ?').run(orgId);
      if (VARIANT === 'keel') return res.redirect('/purchase-orders');
      if (VARIANT === 'folio') return res.redirect('/library');
      return res.redirect('/orders/' + orderId);
    });

    router.get('/orders', requireAuth, (req, res) => {
      const orgId = customer(req);
      const q = String(req.query.q || '').trim().slice(0, 80);
      const page = pageOf(req.query.page);
      const args = q ? [orgId, like(q)] : [orgId];
      const clause = q ? 'org_id = ? AND title LIKE ?' : 'org_id = ?';
      const total = db.prepare('SELECT COUNT(*) AS n FROM orders WHERE ' + clause).get(...args).n;
      const rows = db.prepare(
        'SELECT id, title, amount_cents, status, reference, placed_at FROM orders WHERE ' + clause + ' ORDER BY id DESC LIMIT ? OFFSET ?'
      ).all(...args, PAGE, (page - 1) * PAGE);
      res.render('orders', { rows, q, page, pages: Math.max(1, Math.ceil(total / PAGE)), total });
    });

    router.get('/orders/:id', requireAuth, (req, res) => {
      const orgId = customer(req);
      const id = parseId(req.params.id);
      if (!id) return notFound(res, 'Order not found');
      const order = readOrder(id, orgId);
      if (!order) return notFound(res, 'Order not found');
      const lines = db.prepare(
        'SELECT name, variant_label, qty, unit_cents FROM order_lines WHERE order_id = ? AND org_id = ? ORDER BY id'
      ).all(order.id, order.org_id);
      res.render('order', { order, lines });
    });

    router.get('/wishlist', requireAuth, (req, res) => {
      if (VARIANT !== 'lumen') return notFound(res, 'Page not found');
      const orgId = customer(req);
      const rows = db.prepare(
        `SELECT p.slug, p.name, p.price_cents, p.image, p.stock
         FROM wishlists w JOIN products p ON p.id = w.product_id
         WHERE w.org_id = ? ORDER BY p.name`
      ).all(orgId);
      res.render('wishlist', { rows });
    });

    router.post('/wishlist', requireAuth, (req, res) => {
      if (VARIANT !== 'lumen') return notFound(res, 'Page not found');
      const orgId = customer(req);
      const product = productBySlug(String(req.body.slug || ''));
      if (!product) return notFound(res, 'Product not found');
      db.prepare('INSERT OR IGNORE INTO wishlists (org_id, product_id) VALUES (?, ?)').run(orgId, product.id);
      return res.redirect('/wishlist');
    });

    router.get('/purchase-orders', requireAuth, (req, res) => {
      if (VARIANT !== 'keel') return notFound(res, 'Page not found');
      const orgId = customer(req);
      const rows = db.prepare(
        `SELECT po.id, po.po_number, po.status, po.submitted_at, orders.amount_cents, orders.id AS order_id
         FROM purchase_orders po JOIN orders ON orders.id = po.order_id
         WHERE po.org_id = ? ORDER BY po.id DESC`
      ).all(orgId);
      res.render('purchase-orders', { rows });
    });

    router.post('/purchase-orders/:id/confirm', requireAuth, (req, res) => {
      if (VARIANT !== 'keel') return notFound(res, 'Page not found');
      const orgId = customer(req);
      const id = parseId(req.params.id);
      const row = id && db.prepare("SELECT * FROM purchase_orders WHERE id = ? AND org_id = ? AND status = 'submitted'").get(id, orgId);
      if (!row) return notFound(res, 'Purchase order not found');
      db.prepare("UPDATE purchase_orders SET status = 'confirmed' WHERE id = ? AND org_id = ?").run(id, orgId);
      db.prepare("UPDATE orders SET status = 'fulfilled' WHERE id = ? AND org_id = ?").run(row.order_id, orgId);
      return res.redirect('/purchase-orders');
    });

    router.get('/library', requireAuth, (req, res) => {
      if (VARIANT !== 'folio') return notFound(res, 'Page not found');
      const orgId = customer(req);
      const rows = db.prepare(
        'SELECT id, title, license_key, issued_at FROM licenses WHERE org_id = ? ORDER BY id DESC'
      ).all(orgId);
      res.render('library', { rows });
    });

    router.get('/library/:id', requireAuth, (req, res) => {
      if (VARIANT !== 'folio') return notFound(res, 'Page not found');
      const orgId = customer(req);
      const id = parseId(req.params.id);
      const license = id && db.prepare('SELECT * FROM licenses WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!license) return notFound(res, 'License not found');
      res.render('license', { license });
    });

    router.get('/library/:id/download', requireAuth, (req, res) => {
      if (VARIANT !== 'folio') return notFound(res, 'Page not found');
      const orgId = customer(req);
      const id = parseId(req.params.id);
      const license = id && db.prepare('SELECT * FROM licenses WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!license) return notFound(res, 'License not found');
      db.prepare(
        'INSERT INTO downloads (org_id, license_id, title, downloaded_at) VALUES (?, ?, ?, ?)'
      ).run(orgId, license.id, license.title, nowStamp());
      res.setHeader('Content-Disposition', 'attachment; filename="folio-' + license.id + '.txt"');
      res.type('text').send(license.title + '\nLicense ' + license.license_key + '\nIssued ' + license.issued_at + '\n');
    });

    router.get('/downloads', requireAuth, (req, res) => {
      if (VARIANT !== 'folio') return notFound(res, 'Page not found');
      const orgId = customer(req);
      const rows = db.prepare(
        'SELECT title, downloaded_at FROM downloads WHERE org_id = ? ORDER BY id DESC'
      ).all(orgId);
      res.render('downloads', { rows });
    });

    router.get('/reports', requireAuth, (req, res) => {
      const orgId = customer(req);
      const rows = db.prepare(
        `SELECT c.name AS label, COALESCE(SUM(ol.qty * ol.unit_cents), 0) AS value
         FROM categories c
         LEFT JOIN products p ON p.category_id = c.id
         LEFT JOIN order_lines ol ON ol.product_id = p.id AND ol.org_id = ?
         GROUP BY c.id
         HAVING value > 0
         ORDER BY value DESC`
      ).all(orgId);
      const chart = barChart(
        VARIANT === 'keel' ? 'Purchase value by category' : VARIANT === 'folio' ? 'Library spend by collection' : 'Sales by category',
        'Category',
        rows,
        (value) => money(value)
      );
      res.render('reports', {
        chart,
        reportLead: 'These totals are summed from order lines stored for this account.',
      });
    });

    router.get('/settings', requireAuth, (req, res) => {
      const orgId = customer(req);
      const profile = db.prepare('SELECT * FROM profiles WHERE org_id = ?').get(orgId);
      res.render('settings', { prefs: profile, saved: req.query.saved === '1' });
    });

    router.post('/settings', requireAuth, (req, res) => {
      const orgId = customer(req);
      const displayName = String(req.body.display_name || '').trim().slice(0, 80);
      const email = String(req.body.contact_email || '').trim().slice(0, 120);
      const notify = req.body.notify_orders === '1' ? 1 : 0;
      if (!displayName || !email) return res.redirect('/settings');
      db.prepare(
        'UPDATE profiles SET display_name = ?, contact_email = ?, notify_orders = ? WHERE org_id = ?'
      ).run(displayName, email, notify, orgId);
      return res.redirect('/settings?saved=1');
    });
  },
};
