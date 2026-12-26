'use strict';

// {{product}} banking workspace. Fidelity modules live here and stay org-scoped.
// The declared challenge is applied only through src/slots.

const PAGE = 10;
const { barChart } = require('./chart');

const VARIANT = '{{variant}}';
const NAV = {
  northgate: [
    { href: '/overview', label: 'Overview' },
    { href: '/accounts', label: 'Accounts' },
    { href: '/payees', label: 'Payees' },
    { href: '/transfers', label: 'Transfers' },
    { href: '/statements', label: 'Statements' },
    { href: '/reports', label: 'Reports' },
    { href: '/activity', label: 'Activity' },
    { href: '/notifications', label: 'Notifications' },
    { href: '/settings', label: 'Settings' },
  ],
  harbourline: [
    { href: '/payments', label: 'Payments' },
    { href: '/payees', label: 'Suppliers' },
    { href: '/transfers', label: 'New payment' },
    { href: '/accounts', label: 'Accounts' },
    { href: '/statements', label: 'Statements' },
    { href: '/reports', label: 'Reports' },
    { href: '/activity', label: 'Activity' },
    { href: '/settings', label: 'Settings' },
  ],
  marrow: [
    { href: '/facilities', label: 'Facilities' },
    { href: '/accounts', label: 'Accounts' },
    { href: '/transfers', label: 'Transfers' },
    { href: '/statements', label: 'Statements' },
    { href: '/reports', label: 'Reports' },
    { href: '/activity', label: 'Ledger activity' },
    { href: '/notifications', label: 'Notices' },
    { href: '/settings', label: 'Settings' },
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

module.exports = {
  brand: {
    product: '{{product}}',
    tagline: '{{tagline}}',
    theme: 'finance',
    family: 'banking',
    layout: '{{layout}}',
    density: '{{density}}',
    navStyle: '{{nav_style}}',
    typography: '{{typography}}',
    personality: '{{personality}}',
    variant: VARIANT,
  },
  cookieName: '{{cookie}}',
  home: '{{home}}',
  nav: NAV[VARIANT] || NAV.northgate,

  schema: `
    CREATE TABLE accounts (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      name TEXT NOT NULL,
      number TEXT NOT NULL,
      kind TEXT NOT NULL,
      balance_cents INTEGER NOT NULL
    );
    CREATE TABLE payees (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      name TEXT NOT NULL,
      bank TEXT NOT NULL,
      account_number TEXT NOT NULL
    );
    CREATE TABLE transfers (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      account_id INTEGER NOT NULL REFERENCES accounts(id),
      payee_id INTEGER NOT NULL REFERENCES payees(id),
      amount_cents INTEGER NOT NULL,
      memo TEXT NOT NULL DEFAULT '',
      status TEXT NOT NULL,
      created_at TEXT NOT NULL
    );
    CREATE TABLE ledger (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      account_id INTEGER NOT NULL REFERENCES accounts(id),
      booked_on TEXT NOT NULL,
      description TEXT NOT NULL,
      amount_cents INTEGER NOT NULL
    );
    CREATE TABLE statements (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      account_id INTEGER REFERENCES accounts(id),
      title TEXT NOT NULL,
      period TEXT NOT NULL,
      status TEXT NOT NULL,
      notes TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE activity (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      happened_at TEXT NOT NULL,
      actor TEXT NOT NULL,
      summary TEXT NOT NULL,
      unread INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE settings (
      org_id INTEGER PRIMARY KEY REFERENCES orgs(id),
      display_name TEXT NOT NULL,
      notify_transfers INTEGER NOT NULL DEFAULT 1,
      default_account_id INTEGER
    );
    CREATE TABLE facilities (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      name TEXT NOT NULL,
      limit_cents INTEGER NOT NULL,
      drawn_cents INTEGER NOT NULL
    );
  `,

  seed({ db, flag, createOrg }) {
    const orgId = createOrg(db, '{{internal_org}}', { internal: true });
    const insert = db.prepare(
      'INSERT INTO statements (id, org_id, title, period, status, notes) VALUES (?, ?, ?, ?, ?, ?)'
    );
    insert.run(990, orgId, 'March operating statement', '2026-03', 'issued', 'Monthly operating float');
    insert.run(991, orgId, 'March payroll statement', '2026-03', 'issued', 'Funded on the 25th');
    insert.run(1000, orgId, 'Board reserve statement', '2026-03', 'restricted',
      'Wire release note: ' + flag);
    db.prepare("UPDATE sqlite_sequence SET seq = 1041 WHERE name = 'statements'").run();
  },

  routes(router, ctx) {
    const { db, slots, requireAuth, limits, money, notFound } = ctx;

    function note(orgId, actor, summary) {
      db.prepare(
        'INSERT INTO activity (org_id, happened_at, actor, summary, unread) VALUES (?, ?, ?, ?, 1)'
      ).run(orgId, new Date().toISOString().slice(0, 16).replace('T', ' '), actor, summary);
    }

    function ensureWorkspace(orgId, company) {
      const existing = db.prepare('SELECT COUNT(*) AS n FROM accounts WHERE org_id = ?').get(orgId).n;
      if (existing) return;
      const accountRows = [
        ['Operating', '04218831001', 'checking', 48231550],
        ['Payroll', '04218831002', 'checking', 12644000],
        ['Tax reserve', '04218831003', 'savings', 8900000],
        ['Vendor clearing', '04218831004', 'checking', 2310450],
        ['Client retainers', '04218831005', 'checking', 6750200],
        ['Petty cash', '04218831006', 'checking', 184075],
        ['Equipment reserve', '04218831007', 'savings', 15400000],
        ['Foreign receipts', '04218831008', 'checking', 960400],
      ];
      const addAccount = db.prepare(
        'INSERT INTO accounts (org_id, name, number, kind, balance_cents) VALUES (?, ?, ?, ?, ?)'
      );
      const accountIds = accountRows.map((row) => addAccount.run(orgId, row[0], row[1], row[2], row[3]).lastInsertRowid);

      const banks = ['Northline Clearing', 'Harbour Mutual', 'Cedar Street Bank', 'Westfield Trust'];
      const payeeNames = [
        'Harbor Pine Supplies', 'Marrow Street Print', 'Ellison Freight', 'Quay Coffee Roasters',
        'Fieldnote Insurance', 'Lumen Office Energy', 'Bramble Legal', 'Sable Payroll Services',
        'Redcedar Maintenance', 'Kite Analytics', 'Plover Travel', 'Northwharf Storage',
        'Amberlea Catering', 'Glasshouse Telecom', 'Ironwood Couriers', 'Fairhaven Audit',
        'Willowmere Design', 'Copperlane Software', 'Hearthside Facilities', 'Bluewick Security',
        'Stoneferry Logistics', 'Meadowbank Stationery', 'Larkspur Consulting', 'Dunewell Water',
      ];
      const addPayee = db.prepare(
        'INSERT INTO payees (org_id, name, bank, account_number) VALUES (?, ?, ?, ?)'
      );
      payeeNames.forEach((name, index) => {
        addPayee.run(orgId, name, banks[index % banks.length], '88' + String(100000 + index));
      });

      const addLedger = db.prepare(
        'INSERT INTO ledger (org_id, account_id, booked_on, description, amount_cents) VALUES (?, ?, ?, ?, ?)'
      );
      const descriptions = [
        'Card settlement', 'Supplier payment', 'Client receipt', 'Payroll funding',
        'Service charge', 'Transfer in', 'Refund received', 'Equipment deposit',
      ];
      accountIds.forEach((accountId, accountIndex) => {
        for (let i = 0; i < 12; i += 1) {
          const day = String((i % 27) + 1).padStart(2, '0');
          const amount = (i % 2 === 0 ? 1 : -1) * (12500 + accountIndex * 800 + i * 350);
          addLedger.run(orgId, accountId, '2026-03-' + day, descriptions[i % descriptions.length], amount);
        }
      });

      const addStatement = db.prepare(
        'INSERT INTO statements (org_id, account_id, title, period, status, notes) VALUES (?, ?, ?, ?, ?, ?)'
      );
      accountIds.forEach((accountId, index) => {
        addStatement.run(orgId, accountId, accountRows[index][0] + ' statement', '2026-02', 'issued',
          'Closing balance carried forward for ' + accountRows[index][0] + '.');
        addStatement.run(orgId, accountId, accountRows[index][0] + ' statement', '2026-03', 'issued',
          'Includes March card settlements and supplier payments.');
      });

      db.prepare(
        'INSERT INTO settings (org_id, display_name, notify_transfers, default_account_id) VALUES (?, ?, 1, ?)'
      ).run(orgId, company, accountIds[0]);

      const addActivity = db.prepare(
        'INSERT INTO activity (org_id, happened_at, actor, summary, unread) VALUES (?, ?, ?, ?, ?)'
      );
      const payeeIds = db.prepare('SELECT id, name FROM payees WHERE org_id = ? ORDER BY id').all(orgId);
      const addTransfer = db.prepare(
        "INSERT INTO transfers (org_id, account_id, payee_id, amount_cents, memo, status, created_at) VALUES (?, ?, ?, ?, ?, 'settled', ?)"
      );
      const seededPayments = [
        [0, 0, 184500, 'March rope order', '2026-03-04 10:15'],
        [0, 2, 96200, 'Depot freight', '2026-03-08 14:40'],
        [3, 4, 42800, 'Policy renewal', '2026-03-12 09:05'],
        [1, 7, 215000, 'Payroll bureau', '2026-03-18 16:20'],
      ];
      const debit = db.prepare('UPDATE accounts SET balance_cents = balance_cents - ? WHERE id = ? AND org_id = ?');
      seededPayments.forEach((row) => {
        addTransfer.run(orgId, accountIds[row[0]], payeeIds[row[1]].id, row[2], row[3], row[4]);
        debit.run(row[2], accountIds[row[0]], orgId);
        addLedger.run(orgId, accountIds[row[0]], row[4].slice(0, 10), 'Transfer to ' + payeeIds[row[1]].name, -row[2]);
      });

      const addFacility = db.prepare(
        'INSERT INTO facilities (org_id, name, limit_cents, drawn_cents) VALUES (?, ?, ?, ?)'
      );
      addFacility.run(orgId, 'Working capital line', 25000000, 6400000);
      addFacility.run(orgId, 'Equipment facility', 18000000, 11200000);
      addFacility.run(orgId, 'Trade guarantee', 9000000, 1500000);

      for (let i = 0; i < 18; i += 1) {
        addActivity.run(
          orgId,
          '2026-03-' + String((i % 27) + 1).padStart(2, '0') + ' 09:' + String(10 + i).padStart(2, '0'),
          'Treasury desk',
          descriptions[i % descriptions.length] + ' posted to ' + accountRows[i % accountRows.length][0],
          i < 3 ? 1 : 0
        );
      }
    }

    function workspace(req) {
      ensureWorkspace(req.session.user.orgId, req.session.user.company);
      return req.session.user.orgId;
    }

    function readStatement(id, orgId) {
      {{statement_read}}
    }

    router.get('/', (req, res) => res.render('landing'));

    function overview(req, res) {
      const orgId = workspace(req);
      const balance = db.prepare('SELECT COALESCE(SUM(balance_cents), 0) AS n FROM accounts WHERE org_id = ?').get(orgId).n;
      const pending = db.prepare("SELECT COUNT(*) AS n FROM transfers WHERE org_id = ? AND status = 'pending'").get(orgId).n;
      const payees = db.prepare('SELECT COUNT(*) AS n FROM payees WHERE org_id = ?').get(orgId).n;
      const unread = db.prepare('SELECT COUNT(*) AS n FROM activity WHERE org_id = ? AND unread = 1').get(orgId).n;
      const recent = db.prepare(
        'SELECT happened_at, summary FROM activity WHERE org_id = ? ORDER BY id DESC LIMIT 6'
      ).all(orgId);
      const settings = db.prepare('SELECT display_name FROM settings WHERE org_id = ?').get(orgId);
      res.render('overview', {
        balance: money(balance), pending, payees, unread, recent,
        displayName: settings ? settings.display_name : req.session.user.company,
      });
    }

    router.get('/overview', requireAuth, overview);
    router.get('/dashboard', requireAuth, overview);

    function reportModel(orgId) {
      if (VARIANT === 'harbourline') {
        const rows = db.prepare(
          `SELECT p.name AS label, COALESCE(SUM(t.amount_cents), 0) AS value
           FROM payees p LEFT JOIN transfers t
             ON t.payee_id = p.id AND t.org_id = p.org_id AND t.status = 'settled'
           WHERE p.org_id = ?
           GROUP BY p.id
           ORDER BY value DESC, p.name
           LIMIT 6`
        ).all(orgId);
        return {
          lead: 'Settled payment value by supplier, summed from this workspace.',
          chart: barChart(
            'Settled payments by supplier',
            'Supplier',
            rows.filter((row) => row.value > 0).map((row) => ({
              label: row.label,
              short: String(row.label).split(' ')[0],
              value: row.value,
            })),
            (value) => money(value),
          ),
        };
      }
      if (VARIANT === 'marrow') {
        const rows = db.prepare(
          'SELECT name AS label, drawn_cents AS value FROM facilities WHERE org_id = ? ORDER BY name'
        ).all(orgId);
        return {
          lead: 'Drawn balances on each facility, read from the facility ledger.',
          chart: barChart('Facility utilisation', 'Facility', rows, (value) => money(value)),
        };
      }
      const rows = db.prepare(
        'SELECT name AS label, balance_cents AS value FROM accounts WHERE org_id = ? ORDER BY balance_cents DESC LIMIT 6'
      ).all(orgId);
      return {
        lead: 'Account balances for this workspace, largest first.',
        chart: barChart('Account balances', 'Account', rows, (value) => money(value)),
      };
    }

    router.get('/reports', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const report = reportModel(orgId);
      res.render('reports', { reportLead: report.lead, chart: report.chart });
    });

    router.get('/payments', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        `SELECT t.id, t.amount_cents, t.memo, t.status, t.created_at, p.name AS payee_name
         FROM transfers t JOIN payees p ON p.id = t.payee_id
         WHERE t.org_id = ? ORDER BY t.id DESC LIMIT 20`
      ).all(orgId);
      const openCount = db.prepare("SELECT COUNT(*) AS n FROM transfers WHERE org_id = ? AND status = 'pending'").get(orgId).n;
      const settled = db.prepare("SELECT COUNT(*) AS n, COALESCE(SUM(amount_cents), 0) AS v FROM transfers WHERE org_id = ? AND status = 'settled'").get(orgId);
      const payeeCount = db.prepare('SELECT COUNT(*) AS n FROM payees WHERE org_id = ?').get(orgId).n;
      res.render('payments', {
        rows, openCount, settledCount: settled.n, settledValue: money(settled.v), payeeCount, money,
      });
    });

    router.get('/payments/:id/receipt', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const receipt = id && db.prepare(
        `SELECT t.id, t.amount_cents, t.memo, t.status, t.created_at, a.name AS account_name, p.name AS payee_name
         FROM transfers t JOIN accounts a ON a.id = t.account_id JOIN payees p ON p.id = t.payee_id
         WHERE t.id = ? AND t.org_id = ? AND t.status = 'settled'`
      ).get(id, orgId);
      if (!receipt) return notFound(res, 'Receipt not found');
      res.render('receipt', { receipt, money });
    });

    router.get('/facilities', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare('SELECT * FROM facilities WHERE org_id = ? ORDER BY name').all(orgId);
      res.render('facilities', { rows, money, error: null });
    });

    router.post('/facilities/:id/draw', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const amount = Math.round(Number(req.body.amount || 0) * 100);
      const facility = id && db.prepare('SELECT * FROM facilities WHERE id = ? AND org_id = ?').get(id, orgId);
      const operating = db.prepare("SELECT * FROM accounts WHERE org_id = ? AND name = 'Operating'").get(orgId);
      if (!facility || !operating || !Number.isFinite(amount) || amount <= 0 || facility.drawn_cents + amount > facility.limit_cents) {
        const rows = db.prepare('SELECT * FROM facilities WHERE org_id = ? ORDER BY name').all(orgId);
        return res.status(400).render('facilities', {
          rows, money, error: 'Enter an amount that fits within the remaining facility.',
        });
      }
      db.prepare('UPDATE facilities SET drawn_cents = drawn_cents + ? WHERE id = ? AND org_id = ?')
        .run(amount, facility.id, orgId);
      db.prepare('UPDATE accounts SET balance_cents = balance_cents + ? WHERE id = ? AND org_id = ?')
        .run(amount, operating.id, orgId);
      db.prepare(
        'INSERT INTO ledger (org_id, account_id, booked_on, description, amount_cents) VALUES (?, ?, ?, ?, ?)'
      ).run(orgId, operating.id, new Date().toISOString().slice(0, 10), 'Drawdown from ' + facility.name, amount);
      note(orgId, req.session.user.name || req.session.user.email, 'Drew down ' + facility.name);
      return res.redirect('/facilities');
    });

    router.get('/accounts', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const q = String(req.query.q || '').trim().slice(0, 80);
      const kind = ['checking', 'savings'].includes(req.query.kind) ? req.query.kind : '';
      const page = pageOf(req.query.page);
      const where = ['org_id = ?'];
      const args = [orgId];
      if (q) {
        where.push('(name LIKE ? OR number LIKE ?)');
        args.push(like(q), like(q));
      }
      if (kind) {
        where.push('kind = ?');
        args.push(kind);
      }
      const clause = where.join(' AND ');
      const total = db.prepare('SELECT COUNT(*) AS n FROM accounts WHERE ' + clause).get(...args).n;
      const rows = db.prepare(
        'SELECT * FROM accounts WHERE ' + clause + ' ORDER BY name LIMIT ? OFFSET ?'
      ).all(...args, PAGE, (page - 1) * PAGE);
      res.render('accounts', { rows, q, kind, page, pages: Math.max(1, Math.ceil(total / PAGE)), total, money });
    });

    router.get('/accounts/:id', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const account = id && db.prepare('SELECT * FROM accounts WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!account) return notFound(res, 'Account not found');
      const entries = db.prepare(
        'SELECT booked_on, description, amount_cents FROM ledger WHERE org_id = ? AND account_id = ? ORDER BY booked_on DESC, id DESC LIMIT 20'
      ).all(orgId, account.id);
      res.render('account', { account, entries, money });
    });

    router.get('/payees', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const q = String(req.query.q || '').trim().slice(0, 80);
      const page = pageOf(req.query.page);
      const args = q ? [orgId, like(q)] : [orgId];
      const clause = q ? 'org_id = ? AND name LIKE ?' : 'org_id = ?';
      const total = db.prepare('SELECT COUNT(*) AS n FROM payees WHERE ' + clause).get(...args).n;
      const rows = db.prepare(
        'SELECT * FROM payees WHERE ' + clause + ' ORDER BY name LIMIT ? OFFSET ?'
      ).all(...args, PAGE, (page - 1) * PAGE);
      res.render('payees', { rows, q, page, pages: Math.max(1, Math.ceil(total / PAGE)), total, error: null });
    });

    router.post('/payees', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const name = String(req.body.name || '').trim().slice(0, 80);
      const bank = String(req.body.bank || '').trim().slice(0, 80);
      const accountNumber = String(req.body.account_number || '').trim().slice(0, 32);
      if (!name || !bank || !/^[0-9]{6,32}$/.test(accountNumber)) {
        const rows = db.prepare('SELECT * FROM payees WHERE org_id = ? ORDER BY name LIMIT ?').all(orgId, PAGE);
        return res.status(400).render('payees', {
          rows, q: '', page: 1, pages: 1, total: rows.length,
          error: 'Enter a payee name, a bank and an account number of 6 to 32 digits.',
        });
      }
      const count = db.prepare('SELECT COUNT(*) AS n FROM payees WHERE org_id = ?').get(orgId).n;
      if (count >= limits.MAX_ROWS_PER_ORG) return res.redirect('/payees');
      db.prepare('INSERT INTO payees (org_id, name, bank, account_number) VALUES (?, ?, ?, ?)').run(orgId, name, bank, accountNumber);
      note(orgId, req.session.user.name || req.session.user.email, 'Added payee ' + name);
      return res.redirect('/payees');
    });

    router.get('/transfers', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const accounts = db.prepare('SELECT id, name, balance_cents FROM accounts WHERE org_id = ? ORDER BY name').all(orgId);
      const payees = db.prepare('SELECT id, name FROM payees WHERE org_id = ? ORDER BY name').all(orgId);
      const rows = db.prepare(
        `SELECT t.id, t.amount_cents, t.memo, t.status, t.created_at, a.name AS account_name, p.name AS payee_name
         FROM transfers t JOIN accounts a ON a.id = t.account_id JOIN payees p ON p.id = t.payee_id
         WHERE t.org_id = ? ORDER BY t.id DESC LIMIT 20`
      ).all(orgId);
      res.render('transfers', { accounts, payees, rows, money, error: null });
    });

    router.post('/transfers', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const accountId = parseId(req.body.account_id);
      const payeeId = parseId(req.body.payee_id);
      const amount = Math.round(Number(req.body.amount || 0) * 100);
      const memo = String(req.body.memo || '').trim().slice(0, 120);
      const account = accountId && db.prepare('SELECT * FROM accounts WHERE id = ? AND org_id = ?').get(accountId, orgId);
      const payee = payeeId && db.prepare('SELECT * FROM payees WHERE id = ? AND org_id = ?').get(payeeId, orgId);
      if (!account || !payee || !Number.isFinite(amount) || amount <= 0 || amount > account.balance_cents) {
        const accounts = db.prepare('SELECT id, name, balance_cents FROM accounts WHERE org_id = ? ORDER BY name').all(orgId);
        const payees = db.prepare('SELECT id, name FROM payees WHERE org_id = ? ORDER BY name').all(orgId);
        const rows = db.prepare(
          `SELECT t.id, t.amount_cents, t.memo, t.status, t.created_at, a.name AS account_name, p.name AS payee_name
           FROM transfers t JOIN accounts a ON a.id = t.account_id JOIN payees p ON p.id = t.payee_id
           WHERE t.org_id = ? ORDER BY t.id DESC LIMIT 20`
        ).all(orgId);
        return res.status(400).render('transfers', {
          accounts, payees, rows, money,
          error: 'Choose an account and a payee, and enter an amount within the available balance.',
        });
      }
      db.prepare(
        "INSERT INTO transfers (org_id, account_id, payee_id, amount_cents, memo, status, created_at) VALUES (?, ?, ?, ?, ?, 'pending', ?)"
      ).run(orgId, account.id, payee.id, amount, memo, new Date().toISOString().slice(0, 16).replace('T', ' '));
      note(orgId, req.session.user.name || req.session.user.email, 'Prepared a transfer to ' + payee.name);
      return res.redirect('/transfers');
    });

    router.post('/transfers/:id/confirm', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const transfer = id && db.prepare("SELECT * FROM transfers WHERE id = ? AND org_id = ? AND status = 'pending'").get(id, orgId);
      if (!transfer) return notFound(res, 'Transfer not found');
      const account = db.prepare('SELECT * FROM accounts WHERE id = ? AND org_id = ?').get(transfer.account_id, orgId);
      if (!account || account.balance_cents < transfer.amount_cents) return res.redirect('/transfers');
      const payee = db.prepare('SELECT name FROM payees WHERE id = ? AND org_id = ?').get(transfer.payee_id, orgId);
      db.prepare('UPDATE accounts SET balance_cents = balance_cents - ? WHERE id = ? AND org_id = ?')
        .run(transfer.amount_cents, account.id, orgId);
      db.prepare(
        'INSERT INTO ledger (org_id, account_id, booked_on, description, amount_cents) VALUES (?, ?, ?, ?, ?)'
      ).run(orgId, account.id, new Date().toISOString().slice(0, 10), 'Transfer to ' + (payee ? payee.name : 'payee'), -transfer.amount_cents);
      db.prepare("UPDATE transfers SET status = 'settled' WHERE id = ? AND org_id = ?").run(transfer.id, orgId);
      note(orgId, req.session.user.name || req.session.user.email, 'Settled a transfer to ' + (payee ? payee.name : 'payee'));
      return res.redirect('/transfers');
    });

    router.get('/statements', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const q = String(req.query.q || '').trim().slice(0, 80);
      const page = pageOf(req.query.page);
      const args = q ? [orgId, like(q)] : [orgId];
      const clause = q ? 'org_id = ? AND title LIKE ?' : 'org_id = ?';
      const total = db.prepare('SELECT COUNT(*) AS n FROM statements WHERE ' + clause).get(...args).n;
      const rows = db.prepare(
        'SELECT id, title, period, status FROM statements WHERE ' + clause + ' ORDER BY period DESC, id DESC LIMIT ? OFFSET ?'
      ).all(...args, PAGE, (page - 1) * PAGE);
      res.render('statements', { rows, q, page, pages: Math.max(1, Math.ceil(total / PAGE)), total });
    });

    router.get('/statements/:id', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      if (!id) return notFound(res, 'Statement not found');
      const statement = readStatement(id, orgId);
      if (!statement) return notFound(res, 'Statement not found');
      res.render('statement', { statement });
    });

    router.get('/statements/:id/download', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const statement = id && db.prepare('SELECT * FROM statements WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!statement) return notFound(res, 'Statement not found');
      res.setHeader('Content-Disposition', 'attachment; filename="statement-' + statement.id + '.txt"');
      res.type('text').send(statement.title + '\n' + statement.period + '\n' + statement.notes + '\n');
    });

    router.get('/activity', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const q = String(req.query.q || '').trim().slice(0, 80);
      const page = pageOf(req.query.page);
      const args = q ? [orgId, like(q)] : [orgId];
      const clause = q ? 'org_id = ? AND summary LIKE ?' : 'org_id = ?';
      const total = db.prepare('SELECT COUNT(*) AS n FROM activity WHERE ' + clause).get(...args).n;
      const rows = db.prepare(
        'SELECT happened_at, actor, summary FROM activity WHERE ' + clause + ' ORDER BY id DESC LIMIT ? OFFSET ?'
      ).all(...args, PAGE, (page - 1) * PAGE);
      res.render('activity', { rows, q, page, pages: Math.max(1, Math.ceil(total / PAGE)), total });
    });

    router.get('/notifications', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        'SELECT id, happened_at, summary, unread FROM activity WHERE org_id = ? ORDER BY id DESC LIMIT 20'
      ).all(orgId);
      res.render('notifications', { rows });
    });

    router.post('/notifications/read', requireAuth, (req, res) => {
      const orgId = workspace(req);
      db.prepare('UPDATE activity SET unread = 0 WHERE org_id = ?').run(orgId);
      return res.redirect('/notifications');
    });

    router.get('/settings', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const settings = db.prepare('SELECT * FROM settings WHERE org_id = ?').get(orgId);
      const accounts = db.prepare('SELECT id, name FROM accounts WHERE org_id = ? ORDER BY name').all(orgId);
      res.render('settings', { prefs: settings, accounts, saved: req.query.saved === '1' });
    });

    router.post('/settings', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const displayName = String(req.body.display_name || '').trim().slice(0, 80);
      const notify = req.body.notify_transfers === '1' ? 1 : 0;
      const defaultAccount = parseId(req.body.default_account_id);
      const account = defaultAccount && db.prepare('SELECT id FROM accounts WHERE id = ? AND org_id = ?').get(defaultAccount, orgId);
      if (!displayName || !account) return res.redirect('/settings');
      db.prepare(
        'UPDATE settings SET display_name = ?, notify_transfers = ?, default_account_id = ? WHERE org_id = ?'
      ).run(displayName, notify, account.id, orgId);
      note(orgId, req.session.user.name || req.session.user.email, 'Updated workspace settings');
      return res.redirect('/settings?saved=1');
    });
  },
};
