'use strict';

// {{product}} workspace. Records stay scoped to this account.
// The declared challenge is applied only through src/slots.

const PAGE = 8;
const { barChart } = require('./chart');
const { canTransition, nextStatuses } = require('./lifecycle');
const { openSlots, slotTaken } = require('./schedule');
const { documentText } = require('./documents');
const directory = require('./directory');

const VARIANT = '{{variant}}';
const HOME = '{{home}}';

const NAV = {
  meridian: [
    { href: '/appointments', label: 'Appointments' },
    { href: '/visit-notes', label: 'Records' },
    { href: '/documents', label: 'Documents' },
    { href: '/prescriptions', label: 'Prescriptions' },
    { href: '/billing', label: 'Billing' },
    { href: '/notifications', label: 'Notifications' },
    { href: '/settings', label: 'Account' },
  ],
  aster: [
    { href: '/patients', label: 'Patients' },
    { href: '/schedule', label: 'Schedule' },
    { href: '/departments', label: 'Departments' },
    { href: '/visit-notes', label: 'Records' },
    { href: '/referrals', label: 'Referrals' },
    { href: '/appointments', label: 'Appointments' },
    { href: '/reports', label: 'Reports' },
  ],
  helix: [
    { href: '/lab-orders', label: 'Orders' },
    { href: '/specimens', label: 'Specimens' },
    { href: '/results', label: 'Results' },
    { href: '/reports', label: 'Reports' },
    { href: '/activity', label: 'Activity' },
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

function specimenFor(status) {
  if (status === 'ordered' || status === 'cancelled') return 'pending';
  if (status === 'collected') return 'collected';
  if (status === 'processing') return 'processing';
  return 'resulted';
}

module.exports = {
  brand: {
    product: '{{product}}',
    tagline: '{{tagline}}',
    theme: 'health',
    family: 'healthcare',
    layout: '{{layout}}',
    density: '{{density}}',
    navStyle: '{{nav_style}}',
    typography: '{{typography}}',
    personality: '{{personality}}',
    variant: VARIANT,
  },
  cookieName: '{{cookie}}',
  home: HOME,
  nav: NAV[VARIANT] || NAV.meridian,

  schema: `
    CREATE TABLE departments (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      slug TEXT NOT NULL UNIQUE,
      name TEXT NOT NULL,
      fee_cents INTEGER NOT NULL
    );
    CREATE TABLE clinicians (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      code TEXT NOT NULL UNIQUE,
      name TEXT NOT NULL,
      department_slug TEXT NOT NULL
    );
    CREATE TABLE patients (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      mrn TEXT NOT NULL UNIQUE,
      name TEXT NOT NULL,
      department_slug TEXT NOT NULL,
      clinician_code TEXT NOT NULL,
      born TEXT NOT NULL
    );
    CREATE TABLE lab_tests (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      code TEXT NOT NULL UNIQUE,
      name TEXT NOT NULL,
      price_cents INTEGER NOT NULL
    );
    CREATE TABLE appointment_slots (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      clinician_code TEXT NOT NULL,
      starts_at TEXT NOT NULL,
      UNIQUE (clinician_code, starts_at)
    );
    CREATE TABLE profiles (
      org_id INTEGER PRIMARY KEY REFERENCES orgs(id),
      display_name TEXT NOT NULL,
      contact_email TEXT NOT NULL,
      notify_visits INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE appointments (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      patient_mrn TEXT NOT NULL,
      clinician_code TEXT NOT NULL,
      slot_id INTEGER NOT NULL REFERENCES appointment_slots(id),
      visit_type TEXT NOT NULL,
      status TEXT NOT NULL,
      fee_cents INTEGER NOT NULL,
      reference TEXT NOT NULL
    );
    CREATE UNIQUE INDEX active_appointment_slot
      ON appointments(slot_id)
      WHERE status IN ('scheduled', 'checked-in');
    CREATE TABLE visit_notes (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      title TEXT NOT NULL,
      amount_cents INTEGER NOT NULL DEFAULT 0,
      status TEXT NOT NULL,
      notes TEXT NOT NULL DEFAULT '',
      patient_mrn TEXT NOT NULL DEFAULT '',
      clinician_code TEXT NOT NULL DEFAULT '',
      visited_at TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE documents (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      title TEXT NOT NULL,
      kind TEXT NOT NULL,
      reference TEXT NOT NULL,
      body TEXT NOT NULL,
      issued_at TEXT NOT NULL,
      patient_mrn TEXT NOT NULL DEFAULT '',
      order_id INTEGER
    );
    CREATE TABLE document_downloads (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      document_id INTEGER NOT NULL REFERENCES documents(id),
      title TEXT NOT NULL,
      downloaded_at TEXT NOT NULL
    );
    CREATE TABLE prescriptions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      patient_mrn TEXT NOT NULL,
      medication TEXT NOT NULL,
      dose TEXT NOT NULL,
      status TEXT NOT NULL,
      prescribed_at TEXT NOT NULL
    );
    CREATE TABLE bills (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      patient_mrn TEXT NOT NULL,
      title TEXT NOT NULL,
      amount_cents INTEGER NOT NULL,
      status TEXT NOT NULL,
      billed_at TEXT NOT NULL,
      source_ref TEXT NOT NULL
    );
    CREATE TABLE referrals (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      patient_mrn TEXT NOT NULL,
      from_department TEXT NOT NULL,
      to_department TEXT NOT NULL,
      reason TEXT NOT NULL,
      status TEXT NOT NULL,
      reference TEXT NOT NULL,
      created_at TEXT NOT NULL
    );
    CREATE TABLE lab_orders (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      accession TEXT NOT NULL,
      patient_mrn TEXT NOT NULL,
      test_code TEXT NOT NULL,
      title TEXT NOT NULL,
      amount_cents INTEGER NOT NULL,
      status TEXT NOT NULL,
      ordered_at TEXT NOT NULL
    );
    CREATE TABLE specimens (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      order_id INTEGER NOT NULL REFERENCES lab_orders(id),
      accession TEXT NOT NULL,
      status TEXT NOT NULL,
      collected_at TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE lab_results (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      order_id INTEGER NOT NULL REFERENCES lab_orders(id),
      analyte TEXT NOT NULL,
      value TEXT NOT NULL,
      unit TEXT NOT NULL,
      flag TEXT NOT NULL,
      resulted_at TEXT NOT NULL
    );
    CREATE TABLE notifications (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      body TEXT NOT NULL,
      created_at TEXT NOT NULL,
      read_at TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE activity (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      org_id INTEGER NOT NULL REFERENCES orgs(id),
      kind TEXT NOT NULL,
      summary TEXT NOT NULL,
      created_at TEXT NOT NULL
    );
  `,

  seed({ db, flag, createOrg }) {
    const insertDepartment = db.prepare(
      'INSERT INTO departments (slug, name, fee_cents) VALUES (?, ?, ?)'
    );
    directory.departments.forEach((row) => insertDepartment.run(row.slug, row.name, row.fee_cents));
    const insertClinician = db.prepare(
      'INSERT INTO clinicians (code, name, department_slug) VALUES (?, ?, ?)'
    );
    directory.clinicians.forEach((row) => insertClinician.run(row.code, row.name, row.department));
    const insertPatient = db.prepare(
      'INSERT INTO patients (mrn, name, department_slug, clinician_code, born) VALUES (?, ?, ?, ?, ?)'
    );
    directory.patients.forEach((row) => {
      insertPatient.run(row.mrn, row.name, row.department, row.clinician, row.born);
    });
    const insertTest = db.prepare(
      'INSERT INTO lab_tests (code, name, price_cents) VALUES (?, ?, ?)'
    );
    directory.tests.forEach((row) => insertTest.run(row.code, row.name, row.price_cents));
    const insertSlot = db.prepare(
      'INSERT INTO appointment_slots (clinician_code, starts_at) VALUES (?, ?)'
    );
    directory.slots.forEach((row) => insertSlot.run(row.clinician, row.starts_at));

    const orgId = createOrg(db, '{{internal_org}}', { internal: true });
    const insert = db.prepare(
      `INSERT INTO visit_notes
        (id, org_id, title, amount_cents, status, notes, patient_mrn, clinician_code, visited_at)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`
    );
    insert.run(990, orgId, 'Annual check-up', 18000, 'completed', 'No follow-up needed', 'MH-1001', 'CL-11', '2026-03-18 09:00');
    insert.run(991, orgId, 'Physio follow-up', 9500, 'completed', 'Two more sessions', 'MH-1003', 'CL-13', '2026-03-20 11:00');
    insert.run(1000, orgId, 'Clinical trial roster', 0, 'restricted', 'Unblinding key: ' + flag, 'MH-1002', 'CL-12', '2026-03-22 08:00');
    db.prepare("UPDATE sqlite_sequence SET seq = 1041 WHERE name = 'visit_notes'").run();
  },

  routes(router, ctx) {
    const { db, slots, requireAuth, money, notFound } = ctx;

    function record(orgId, kind, summary, at) {
      db.prepare(
        'INSERT INTO activity (org_id, kind, summary, created_at) VALUES (?, ?, ?, ?)'
      ).run(orgId, kind, summary, at || nowStamp());
    }

    function notify(orgId, body, at) {
      db.prepare(
        'INSERT INTO notifications (org_id, body, created_at, read_at) VALUES (?, ?, ?, ?)'
      ).run(orgId, body, at || nowStamp(), '');
    }

    function appointmentsNow() {
      return db.prepare('SELECT slot_id, status FROM appointments').all();
    }

    function feeFor(clinicianCode) {
      const row = db.prepare(
        `SELECT d.fee_cents FROM clinicians c
         JOIN departments d ON d.slug = c.department_slug
         WHERE c.code = ?`
      ).get(clinicianCode);
      return row ? row.fee_cents : 0;
    }

    function ensureWorkspace(orgId, company, email) {
      const existing = db.prepare('SELECT org_id FROM profiles WHERE org_id = ?').get(orgId);
      if (existing) return;
      db.prepare(
        'INSERT INTO profiles (org_id, display_name, contact_email, notify_visits) VALUES (?, ?, ?, 1)'
      ).run(orgId, company, email || 'care@example.test');

      if (VARIANT === 'helix') {
        const insertOrder = db.prepare(
          `INSERT INTO lab_orders
            (org_id, accession, patient_mrn, test_code, title, amount_cents, status, ordered_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)`
        );
        const insertSpecimen = db.prepare(
          `INSERT INTO specimens (org_id, order_id, accession, status, collected_at)
           VALUES (?, ?, ?, ?, ?)`
        );
        directory.labOrders.forEach((order) => {
          const orderId = insertOrder.run(
            orgId, order.accession, order.patient, order.test, order.title,
            order.amount_cents, order.status, order.ordered_at
          ).lastInsertRowid;
          const specimenStatus = specimenFor(order.status);
          insertSpecimen.run(
            orgId, orderId, order.specimen, specimenStatus,
            specimenStatus === 'pending' ? '' : order.ordered_at
          );
          if (order.status === 'resulted' || order.status === 'reported') {
            db.prepare(
              `INSERT INTO lab_results (org_id, order_id, analyte, value, unit, flag, resulted_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)`
            ).run(orgId, orderId, 'Glucose', '5.1', 'mmol/L', 'normal', order.ordered_at);
          }
          if (order.status === 'reported') {
            db.prepare(
              `INSERT INTO documents
                (org_id, title, kind, reference, body, issued_at, patient_mrn, order_id)
               VALUES (?, ?, 'lab-report', ?, ?, ?, ?, ?)`
            ).run(
              orgId,
              order.title + ' report',
              order.accession,
              'Synthetic result for ' + order.title + '. Glucose 5.1 mmol/L.',
              order.ordered_at,
              order.patient,
              orderId
            );
          }
          record(orgId, 'lab-order', order.accession + ' stored as ' + order.status, order.ordered_at);
        });
        return;
      }

      const patient = VARIANT === 'aster' ? directory.patients[0] : {
        mrn: 'MH-A' + String(orgId),
        name: company,
      };
      if (VARIANT === 'meridian') {
        db.prepare(
          'INSERT OR IGNORE INTO patients (mrn, name, department_slug, clinician_code, born) VALUES (?, ?, ?, ?, ?)'
        ).run(patient.mrn, patient.name, 'family-medicine', 'CL-11', '1991-04-14');
      }

      const completedSlot = db.prepare(
        "SELECT id FROM appointment_slots WHERE clinician_code = 'CL-11' AND starts_at = '2026-04-07 09:00'"
      ).get();
      const upcoming = db.prepare(
        `SELECT id, starts_at FROM appointment_slots
         WHERE clinician_code = 'CL-11' AND starts_at > '2026-04-07 09:00'
         ORDER BY starts_at`
      ).all().find((slot) => !slotTaken(appointmentsNow(), slot.id));
      if (completedSlot && !slotTaken(appointmentsNow(), completedSlot.id)) {
        db.prepare(
          `INSERT INTO appointments
            (org_id, patient_mrn, clinician_code, slot_id, visit_type, status, fee_cents, reference)
           VALUES (?, ?, 'CL-11', ?, 'Review', 'completed', 18000, ?)`
        ).run(orgId, patient.mrn, completedSlot.id, 'AP-' + String(3100 + orgId));
        record(orgId, 'appointment', 'Completed review stored for ' + patient.mrn, '2026-04-07 09:40');
      }
      if (upcoming) {
        db.prepare(
          `INSERT INTO appointments
            (org_id, patient_mrn, clinician_code, slot_id, visit_type, status, fee_cents, reference)
           VALUES (?, ?, 'CL-11', ?, 'Follow-up', 'scheduled', 18000, ?)`
        ).run(orgId, patient.mrn, upcoming.id, 'AP-' + String(3200 + orgId));
        record(orgId, 'appointment', 'Follow-up booked for ' + upcoming.starts_at, '2026-04-06 16:00');
        notify(orgId, 'Follow-up booked for ' + upcoming.starts_at, '2026-04-06 16:00');
      }

      db.prepare(
        `INSERT INTO visit_notes
          (org_id, title, amount_cents, status, notes, patient_mrn, clinician_code, visited_at)
         VALUES (?, ?, 18000, 'completed', ?, ?, 'CL-11', '2026-04-07 09:00')`
      ).run(orgId, 'Review visit', 'Synthetic review note for this account.', patient.mrn);
      db.prepare(
        `INSERT INTO documents
          (org_id, title, kind, reference, body, issued_at, patient_mrn)
         VALUES (?, 'After-visit summary', 'summary', ?, ?, '2026-04-07 10:00', ?)`
      ).run(
        orgId,
        'DOC-' + String(orgId),
        'Synthetic after-visit summary for the review on 2026-04-07.',
        patient.mrn
      );
      db.prepare(
        `INSERT INTO prescriptions
          (org_id, patient_mrn, medication, dose, status, prescribed_at)
         VALUES (?, ?, 'Harbour saline rinse', 'Once daily', 'active', '2026-04-07 09:30')`
      ).run(orgId, patient.mrn);
      db.prepare(
        `INSERT INTO bills
          (org_id, patient_mrn, title, amount_cents, status, billed_at, source_ref)
         VALUES (?, ?, 'Family medicine review', 18000, 'open', '2026-04-07 10:05', ?)`
      ).run(orgId, patient.mrn, 'AP-' + String(3100 + orgId));
      record(orgId, 'bill', 'Review bill stored at 18000 cents', '2026-04-07 10:05');

      if (VARIANT === 'aster') {
        directory.patients.slice(0, 6).forEach((row, index) => {
          db.prepare(
            `INSERT INTO referrals
              (org_id, patient_mrn, from_department, to_department, reason, status, reference, created_at)
             VALUES (?, ?, ?, 'cardiology', ?, ?, ?, ?)`
          ).run(
            orgId,
            row.mrn,
            row.department,
            'Synthetic referral for ' + row.name,
            index === 0 ? 'submitted' : 'draft',
            'RF-' + String(5100 + index),
            '2026-04-06 1' + String(index) + ':00'
          );
          record(orgId, 'referral', 'RF-' + String(5100 + index) + ' stored for ' + row.mrn, '2026-04-06 15:00');
        });
      }
    }

    function workspace(req) {
      ensureWorkspace(req.session.user.orgId, req.session.user.company, req.session.user.email);
      return req.session.user.orgId;
    }

    function readNote(id, orgId) {
      {{statement_read}}
    }

    function listModel(req, sqlCount, sqlRows, args) {
      const page = pageOf(req.query.page);
      const total = db.prepare(sqlCount).get(...args).n;
      const rows = db.prepare(sqlRows).all(...args, PAGE, (page - 1) * PAGE);
      return { rows, page, pages: Math.max(1, Math.ceil(total / PAGE)), total };
    }

    router.get('/', (req, res) => res.render('landing'));
    router.get('/dashboard', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const profile = db.prepare('SELECT * FROM profiles WHERE org_id = ?').get(orgId);
      const upcoming = db.prepare(
        "SELECT COUNT(*) AS n FROM appointments WHERE org_id = ? AND status = 'scheduled'"
      ).get(orgId).n;
      const openBills = db.prepare(
        "SELECT COALESCE(SUM(amount_cents), 0) AS n FROM bills WHERE org_id = ? AND status = 'open'"
      ).get(orgId).n;
      const documents = db.prepare('SELECT COUNT(*) AS n FROM documents WHERE org_id = ?').get(orgId).n;
      const patients = db.prepare('SELECT COUNT(*) AS n FROM patients').get().n;
      const openReferrals = db.prepare(
        "SELECT COUNT(*) AS n FROM referrals WHERE org_id = ? AND status IN ('draft', 'submitted', 'accepted')"
      ).get(orgId).n;
      const inProcess = db.prepare(
        "SELECT COUNT(*) AS n FROM lab_orders WHERE org_id = ? AND status IN ('collected', 'processing')"
      ).get(orgId).n;
      const reported = db.prepare(
        "SELECT COUNT(*) AS n FROM lab_orders WHERE org_id = ? AND status = 'reported'"
      ).get(orgId).n;
      const recent = db.prepare(
        'SELECT summary, created_at FROM activity WHERE org_id = ? ORDER BY id DESC LIMIT 5'
      ).all(orgId);
      res.render('dashboard', {
        displayName: profile.display_name,
        upcoming,
        openBills: money(openBills),
        documents,
        patients,
        openReferrals,
        inProcess,
        reported,
        recent,
      });
    });

    function requireVariant(names) {
      return function (req, res, next) {
        if (!names.includes(VARIANT)) return notFound(res, 'Page not found');
        return next();
      };
    }

    router.get('/appointments', requireAuth, requireVariant(['meridian', 'aster']), (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        `SELECT a.*, s.starts_at, c.name AS clinician_name, p.name AS patient_name
         FROM appointments a
         JOIN appointment_slots s ON s.id = a.slot_id
         JOIN clinicians c ON c.code = a.clinician_code
         JOIN patients p ON p.mrn = a.patient_mrn
         WHERE a.org_id = ?
         ORDER BY s.starts_at DESC`
      ).all(orgId);
      const slotsOpen = openSlots(
        db.prepare(
          `SELECT s.id, s.starts_at, c.name AS clinician_name
           FROM appointment_slots s JOIN clinicians c ON c.code = s.clinician_code
           ORDER BY s.starts_at`
        ).all(),
        appointmentsNow()
      );
      res.render('appointments', {
        rows,
        slots: slotsOpen,
        patients: db.prepare('SELECT mrn, name FROM patients ORDER BY name').all(),
        notice: String(req.query.notice || ''),
      });
    });

    router.post('/appointments', requireAuth, requireVariant(['meridian', 'aster']), (req, res) => {
      const orgId = workspace(req);
      const slotId = parseId(String(req.body.slot_id || ''));
      const slot = slotId && db.prepare('SELECT * FROM appointment_slots WHERE id = ?').get(slotId);
      if (!slot) return res.redirect('/appointments?notice=Choose+an+open+time');
      if (slotTaken(appointmentsNow(), slot.id)) {
        return res.redirect('/appointments?notice=That+appointment+time+is+already+booked');
      }
      const patientMrn = VARIANT === 'aster'
        ? String(req.body.patient_mrn || '')
        : 'MH-A' + String(orgId);
      const patient = db.prepare('SELECT mrn FROM patients WHERE mrn = ?').get(patientMrn);
      if (!patient) return res.redirect('/appointments?notice=Choose+a+patient');
      const fee = feeFor(slot.clinician_code);
      try {
        db.prepare(
          `INSERT INTO appointments
            (org_id, patient_mrn, clinician_code, slot_id, visit_type, status, fee_cents, reference)
           VALUES (?, ?, ?, ?, 'Booked visit', 'scheduled', ?, ?)`
        ).run(orgId, patient.mrn, slot.clinician_code, slot.id, fee, 'AP-' + String(Date.now()).slice(-6));
      } catch (err) {
        return res.redirect('/appointments?notice=That+appointment+time+is+already+booked');
      }
      record(orgId, 'appointment', 'Booked ' + slot.starts_at + ' for ' + patient.mrn);
      notify(orgId, 'Appointment booked for ' + slot.starts_at);
      return res.redirect('/appointments');
    });

    router.post('/appointments/:id/cancel', requireAuth, requireVariant(['meridian', 'aster']), (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const row = id && db.prepare('SELECT * FROM appointments WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!row) return notFound(res, 'Appointment not found');
      if (!canTransition('appointment', row.status, 'cancelled')) {
        return res.redirect('/appointments?notice=That+status+change+is+not+allowed');
      }
      db.prepare("UPDATE appointments SET status = 'cancelled' WHERE id = ? AND org_id = ?").run(id, orgId);
      record(orgId, 'appointment', row.reference + ' cancelled');
      return res.redirect('/appointments');
    });

    router.post('/appointments/:id/reschedule', requireAuth, requireVariant(['meridian', 'aster']), (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const row = id && db.prepare('SELECT * FROM appointments WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!row) return notFound(res, 'Appointment not found');
      if (!canTransition('appointment', row.status, 'rescheduled')) {
        return res.redirect('/appointments?notice=That+status+change+is+not+allowed');
      }
      const slotId = parseId(String(req.body.slot_id || ''));
      const slot = slotId && db.prepare('SELECT * FROM appointment_slots WHERE id = ?').get(slotId);
      if (!slot || slotTaken(appointmentsNow(), slot.id)) {
        return res.redirect('/appointments?notice=That+appointment+time+is+already+booked');
      }
      db.prepare("UPDATE appointments SET status = 'rescheduled' WHERE id = ? AND org_id = ?").run(id, orgId);
      db.prepare(
        `INSERT INTO appointments
          (org_id, patient_mrn, clinician_code, slot_id, visit_type, status, fee_cents, reference)
         VALUES (?, ?, ?, ?, ?, 'scheduled', ?, ?)`
      ).run(orgId, row.patient_mrn, slot.clinician_code, slot.id, row.visit_type, feeFor(slot.clinician_code), row.reference);
      record(orgId, 'appointment', row.reference + ' moved to ' + slot.starts_at);
      return res.redirect('/appointments');
    });

    router.get('/schedule', requireAuth, requireVariant(['aster']), (req, res) => {
      workspace(req);
      const rows = db.prepare(
        `SELECT s.starts_at, c.name AS clinician_name, d.name AS department_name,
                a.status, a.patient_mrn
         FROM appointment_slots s
         JOIN clinicians c ON c.code = s.clinician_code
         JOIN departments d ON d.slug = c.department_slug
         LEFT JOIN appointments a ON a.slot_id = s.id AND a.status IN ('scheduled', 'checked-in')
         ORDER BY s.starts_at, c.name`
      ).all();
      res.render('schedule', { rows });
    });

    router.get('/patients', requireAuth, requireVariant(['aster']), (req, res) => {
      workspace(req);
      const q = String(req.query.q || '').trim().slice(0, 80);
      const department = String(req.query.department || '').trim().slice(0, 40);
      const args = [];
      let clause = '1 = 1';
      if (q) {
        clause += ' AND (p.name LIKE ? OR p.mrn LIKE ?)';
        args.push(like(q), like(q));
      }
      if (department) {
        clause += ' AND p.department_slug = ?';
        args.push(department);
      }
      const model = listModel(
        req,
        'SELECT COUNT(*) AS n FROM patients p WHERE ' + clause,
        `SELECT p.*, d.name AS department_name, c.name AS clinician_name
         FROM patients p
         JOIN departments d ON d.slug = p.department_slug
         JOIN clinicians c ON c.code = p.clinician_code
         WHERE ${clause}
         ORDER BY p.name LIMIT ? OFFSET ?`,
        args
      );
      res.render('patients', {
        ...model,
        q,
        department,
        departments: db.prepare('SELECT slug, name FROM departments ORDER BY name').all(),
      });
    });

    router.get('/patients/:mrn', requireAuth, requireVariant(['aster']), (req, res) => {
      const orgId = workspace(req);
      const patient = db.prepare(
        `SELECT p.*, d.name AS department_name, c.name AS clinician_name
         FROM patients p
         JOIN departments d ON d.slug = p.department_slug
         JOIN clinicians c ON c.code = p.clinician_code
         WHERE p.mrn = ?`
      ).get(req.params.mrn);
      if (!patient) return notFound(res, 'Patient not found');
      const notes = db.prepare(
        'SELECT id, title, visited_at, status FROM visit_notes WHERE org_id = ? AND patient_mrn = ? ORDER BY id DESC'
      ).all(orgId, patient.mrn);
      res.render('patient', { patient, notes });
    });

    router.get('/departments', requireAuth, requireVariant(['aster']), (req, res) => {
      workspace(req);
      const rows = db.prepare(
        `SELECT d.name, d.fee_cents,
                (SELECT COUNT(*) FROM patients p WHERE p.department_slug = d.slug) AS patients,
                (SELECT COUNT(*) FROM clinicians c WHERE c.department_slug = d.slug) AS clinicians
         FROM departments d ORDER BY d.name`
      ).all();
      res.render('departments', { rows });
    });

    router.get('/visit-notes', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const q = String(req.query.q || '').trim().slice(0, 80);
      const args = q ? [orgId, like(q)] : [orgId];
      const clause = q ? 'org_id = ? AND title LIKE ?' : 'org_id = ?';
      const model = listModel(
        req,
        'SELECT COUNT(*) AS n FROM visit_notes WHERE ' + clause,
        'SELECT id, title, amount_cents, status, patient_mrn, visited_at FROM visit_notes WHERE ' + clause + ' ORDER BY id DESC LIMIT ? OFFSET ?',
        args
      );
      res.render('records', { ...model, q });
    });

    router.get('/visit-notes/:id', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      if (!id) return notFound(res, 'Visit note not found');
      const note = readNote(id, orgId);
      if (!note) return notFound(res, 'Visit note not found');
      res.render('visit-note', { note });
    });

    router.get('/documents', requireAuth, requireVariant(['meridian']), (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        'SELECT id, title, kind, reference, issued_at FROM documents WHERE org_id = ? ORDER BY id DESC'
      ).all(orgId);
      const downloads = db.prepare(
        'SELECT title, downloaded_at FROM document_downloads WHERE org_id = ? ORDER BY id DESC'
      ).all(orgId);
      res.render('documents', { rows, downloads });
    });

    router.get('/documents/:id', requireAuth, requireVariant(['meridian', 'helix']), (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const doc = id && db.prepare('SELECT * FROM documents WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!doc) return notFound(res, 'Document not found');
      res.render('document', { doc });
    });

    router.get('/documents/:id/download', requireAuth, requireVariant(['meridian', 'helix']), (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const doc = id && db.prepare('SELECT * FROM documents WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!doc) return notFound(res, 'Document not found');
      db.prepare(
        'INSERT INTO document_downloads (org_id, document_id, title, downloaded_at) VALUES (?, ?, ?, ?)'
      ).run(orgId, doc.id, doc.title, nowStamp());
      record(orgId, 'document', 'Downloaded ' + doc.title);
      res.setHeader('Content-Disposition', 'attachment; filename="care-' + doc.id + '.txt"');
      res.type('text').send(documentText(doc));
    });

    router.get('/prescriptions', requireAuth, requireVariant(['meridian']), (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        'SELECT medication, dose, status, prescribed_at FROM prescriptions WHERE org_id = ? ORDER BY id DESC'
      ).all(orgId);
      res.render('prescriptions', { rows });
    });

    router.get('/billing', requireAuth, requireVariant(['meridian']), (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        'SELECT title, amount_cents, status, billed_at, source_ref FROM bills WHERE org_id = ? ORDER BY id DESC'
      ).all(orgId);
      const open = db.prepare(
        "SELECT COALESCE(SUM(amount_cents), 0) AS n FROM bills WHERE org_id = ? AND status = 'open'"
      ).get(orgId).n;
      res.render('billing', { rows, open: money(open) });
    });

    router.get('/notifications', requireAuth, requireVariant(['meridian']), (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        'SELECT body, created_at, read_at FROM notifications WHERE org_id = ? ORDER BY id DESC'
      ).all(orgId);
      res.render('notifications', { rows });
    });

    router.get('/referrals', requireAuth, requireVariant(['aster']), (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        `SELECT r.*, p.name AS patient_name
         FROM referrals r JOIN patients p ON p.mrn = r.patient_mrn
         WHERE r.org_id = ? ORDER BY r.id DESC`
      ).all(orgId).map((row) => ({ ...row, next: nextStatuses('referral', row.status) }));
      res.render('referrals', {
        rows,
        patients: db.prepare('SELECT mrn, name FROM patients ORDER BY name').all(),
        departments: db.prepare('SELECT slug, name FROM departments ORDER BY name').all(),
        notice: String(req.query.notice || ''),
      });
    });

    router.post('/referrals', requireAuth, requireVariant(['aster']), (req, res) => {
      const orgId = workspace(req);
      const patient = db.prepare('SELECT * FROM patients WHERE mrn = ?').get(String(req.body.patient_mrn || ''));
      const to = db.prepare('SELECT slug FROM departments WHERE slug = ?').get(String(req.body.to_department || ''));
      const reason = String(req.body.reason || '').trim().slice(0, 160);
      if (!patient || !to || !reason) return res.redirect('/referrals?notice=Enter+a+patient,+department+and+reason');
      const reference = 'RF-' + String(Date.now()).slice(-6);
      db.prepare(
        `INSERT INTO referrals
          (org_id, patient_mrn, from_department, to_department, reason, status, reference, created_at)
         VALUES (?, ?, ?, ?, ?, 'draft', ?, ?)`
      ).run(orgId, patient.mrn, patient.department_slug, to.slug, reason, reference, nowStamp());
      record(orgId, 'referral', reference + ' drafted for ' + patient.mrn);
      return res.redirect('/referrals');
    });

    router.post('/referrals/:id/status', requireAuth, requireVariant(['aster']), (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const row = id && db.prepare('SELECT * FROM referrals WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!row) return notFound(res, 'Referral not found');
      const next = String(req.body.status || '');
      if (!canTransition('referral', row.status, next)) {
        return res.redirect('/referrals?notice=That+status+change+is+not+allowed');
      }
      db.prepare('UPDATE referrals SET status = ? WHERE id = ? AND org_id = ?').run(next, id, orgId);
      record(orgId, 'referral', row.reference + ' moved to ' + next);
      return res.redirect('/referrals');
    });

    router.get('/lab-orders', requireAuth, requireVariant(['helix']), (req, res) => {
      const orgId = workspace(req);
      const q = String(req.query.q || '').trim().slice(0, 80);
      const status = String(req.query.status || '').trim().slice(0, 40);
      const args = [orgId];
      let clause = 'o.org_id = ?';
      if (q) {
        clause += ' AND (o.title LIKE ? OR o.accession LIKE ?)';
        args.push(like(q), like(q));
      }
      if (status) {
        clause += ' AND o.status = ?';
        args.push(status);
      }
      const model = listModel(
        req,
        'SELECT COUNT(*) AS n FROM lab_orders o WHERE ' + clause,
        `SELECT o.*, p.name AS patient_name
         FROM lab_orders o JOIN patients p ON p.mrn = o.patient_mrn
         WHERE ${clause}
         ORDER BY o.id LIMIT ? OFFSET ?`,
        args
      );
      res.render('lab-orders', {
        ...model,
        q,
        status,
        patients: db.prepare('SELECT mrn, name FROM patients ORDER BY name').all(),
        tests: db.prepare('SELECT code, name, price_cents FROM lab_tests ORDER BY name').all(),
        notice: String(req.query.notice || ''),
      });
    });

    router.post('/lab-orders', requireAuth, requireVariant(['helix']), (req, res) => {
      const orgId = workspace(req);
      const patient = db.prepare('SELECT mrn FROM patients WHERE mrn = ?').get(String(req.body.patient_mrn || ''));
      const test = db.prepare('SELECT * FROM lab_tests WHERE code = ?').get(String(req.body.test_code || ''));
      if (!patient || !test) return res.redirect('/lab-orders?notice=Choose+a+patient+and+a+test');
      const accession = 'LO-' + String(Date.now()).slice(-6);
      const orderId = db.prepare(
        `INSERT INTO lab_orders
          (org_id, accession, patient_mrn, test_code, title, amount_cents, status, ordered_at)
         VALUES (?, ?, ?, ?, ?, ?, 'ordered', ?)`
      ).run(orgId, accession, patient.mrn, test.code, test.name, test.price_cents, nowStamp()).lastInsertRowid;
      db.prepare(
        'INSERT INTO specimens (org_id, order_id, accession, status, collected_at) VALUES (?, ?, ?, ?, ?)'
      ).run(orgId, orderId, 'SP-' + accession.slice(3), 'pending', '');
      record(orgId, 'lab-order', accession + ' ordered for ' + patient.mrn);
      return res.redirect('/lab-orders/' + orderId);
    });

    router.get('/lab-orders/:id', requireAuth, requireVariant(['helix']), (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const order = id && db.prepare('SELECT * FROM lab_orders WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!order) return notFound(res, 'Order not found');
      const specimen = db.prepare('SELECT * FROM specimens WHERE order_id = ? AND org_id = ?').get(order.id, orgId);
      res.render('lab-order', {
        order,
        specimen,
        next: nextStatuses('lab_order', order.status),
        notice: String(req.query.notice || ''),
      });
    });

    router.post('/lab-orders/:id/status', requireAuth, requireVariant(['helix']), (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const order = id && db.prepare('SELECT * FROM lab_orders WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!order) return notFound(res, 'Order not found');
      const next = String(req.body.status || '');
      if (!canTransition('lab_order', order.status, next)) {
        return res.redirect('/lab-orders/' + order.id + '?notice=That+status+change+is+not+allowed');
      }
      db.prepare('UPDATE lab_orders SET status = ? WHERE id = ? AND org_id = ?').run(next, id, orgId);
      if (next === 'reported') {
        const existing = db.prepare(
          "SELECT id FROM documents WHERE org_id = ? AND order_id = ? AND kind = 'lab-report'"
        ).get(orgId, order.id);
        if (!existing) {
          db.prepare(
            `INSERT INTO documents
              (org_id, title, kind, reference, body, issued_at, patient_mrn, order_id)
             VALUES (?, ?, 'lab-report', ?, ?, ?, ?, ?)`
          ).run(
            orgId,
            order.title + ' report',
            order.accession,
            'Synthetic result for ' + order.title + '. Glucose 5.1 mmol/L.',
            nowStamp(),
            order.patient_mrn,
            order.id
          );
        }
      }
      record(orgId, 'lab-order', order.accession + ' moved to ' + next);
      return res.redirect('/lab-orders/' + order.id);
    });

    router.get('/specimens', requireAuth, requireVariant(['helix']), (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        `SELECT s.*, o.accession AS order_accession, o.title
         FROM specimens s JOIN lab_orders o ON o.id = s.order_id
         WHERE s.org_id = ? ORDER BY s.id LIMIT 40`
      ).all(orgId).map((row) => ({ ...row, next: nextStatuses('specimen', row.status) }));
      res.render('specimens', { rows, notice: String(req.query.notice || '') });
    });

    router.post('/specimens/:id/status', requireAuth, requireVariant(['helix']), (req, res) => {
      const orgId = workspace(req);
      const id = parseId(req.params.id);
      const specimen = id && db.prepare('SELECT * FROM specimens WHERE id = ? AND org_id = ?').get(id, orgId);
      if (!specimen) return notFound(res, 'Specimen not found');
      const next = String(req.body.status || '');
      if (!canTransition('specimen', specimen.status, next)) {
        return res.redirect('/specimens?notice=That+status+change+is+not+allowed');
      }
      const order = db.prepare('SELECT * FROM lab_orders WHERE id = ? AND org_id = ?').get(specimen.order_id, orgId);
      const orderNext = { collected: 'collected', processing: 'processing', resulted: 'resulted' }[next];
      if (orderNext && order && order.status !== orderNext && !canTransition('lab_order', order.status, orderNext)) {
        return res.redirect('/specimens?notice=The+order+cannot+follow+that+specimen+change');
      }
      db.prepare('UPDATE specimens SET status = ?, collected_at = CASE WHEN ? = \'collected\' THEN ? ELSE collected_at END WHERE id = ? AND org_id = ?')
        .run(next, next, nowStamp(), id, orgId);
      if (orderNext && order && canTransition('lab_order', order.status, orderNext)) {
        db.prepare('UPDATE lab_orders SET status = ? WHERE id = ? AND org_id = ?').run(orderNext, order.id, orgId);
      }
      if (next === 'resulted') {
        const existing = db.prepare('SELECT id FROM lab_results WHERE order_id = ? AND org_id = ?').get(specimen.order_id, orgId);
        if (!existing) {
          db.prepare(
            `INSERT INTO lab_results (org_id, order_id, analyte, value, unit, flag, resulted_at)
             VALUES (?, ?, 'Glucose', '5.1', 'mmol/L', 'normal', ?)`
          ).run(orgId, specimen.order_id, nowStamp());
        }
      }
      record(orgId, 'specimen', specimen.accession + ' moved to ' + next);
      return res.redirect('/specimens');
    });

    router.get('/results', requireAuth, requireVariant(['helix']), (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        `SELECT r.*, o.accession, o.title
         FROM lab_results r JOIN lab_orders o ON o.id = r.order_id
         WHERE r.org_id = ? ORDER BY r.id DESC`
      ).all(orgId);
      res.render('results', { rows });
    });

    router.get('/activity', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const rows = db.prepare(
        'SELECT kind, summary, created_at FROM activity WHERE org_id = ? ORDER BY id DESC LIMIT 40'
      ).all(orgId);
      res.render('activity', { rows });
    });

    router.get('/reports', requireAuth, (req, res) => {
      const orgId = workspace(req);
      let rows;
      let title;
      let column;
      if (VARIANT === 'helix') {
        rows = db.prepare(
          `SELECT status AS label, COUNT(*) AS value
           FROM lab_orders WHERE org_id = ? GROUP BY status ORDER BY value DESC`
        ).all(orgId);
        title = 'Orders by status';
        column = 'Status';
      } else if (VARIANT === 'aster') {
        rows = db.prepare(
          `SELECT d.name AS label, COUNT(a.id) AS value
           FROM departments d
           LEFT JOIN clinicians c ON c.department_slug = d.slug
           LEFT JOIN appointments a ON a.clinician_code = c.code AND a.org_id = ?
           GROUP BY d.id ORDER BY value DESC`
        ).all(orgId);
        title = 'Appointments by department';
        column = 'Department';
      } else {
        rows = db.prepare(
          `SELECT status AS label, COUNT(*) AS value
           FROM appointments WHERE org_id = ? GROUP BY status ORDER BY value DESC`
        ).all(orgId);
        title = 'Visits by status';
        column = 'Status';
      }
      const chart = barChart(title, column, rows, (value) => String(value));
      const reports = VARIANT === 'helix'
        ? db.prepare(
          "SELECT id, title, reference, issued_at FROM documents WHERE org_id = ? AND kind = 'lab-report' ORDER BY id DESC"
        ).all(orgId)
        : [];
      res.render('reports', {
        chart,
        reports,
        reportLead: 'These totals are counted from records stored for this account.',
      });
    });

    router.get('/settings', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const profile = db.prepare('SELECT * FROM profiles WHERE org_id = ?').get(orgId);
      res.render('settings', { prefs: profile, saved: req.query.saved === '1' });
    });

    router.post('/settings', requireAuth, (req, res) => {
      const orgId = workspace(req);
      const displayName = String(req.body.display_name || '').trim().slice(0, 80);
      const email = String(req.body.contact_email || '').trim().slice(0, 120);
      const notifyVisits = req.body.notify_visits === '1' ? 1 : 0;
      if (!displayName || !email) return res.redirect('/settings');
      db.prepare(
        'UPDATE profiles SET display_name = ?, contact_email = ?, notify_visits = ? WHERE org_id = ?'
      ).run(displayName, email, notifyVisits, orgId);
      record(orgId, 'settings', 'Account details saved');
      return res.redirect('/settings?saved=1');
    });
  },
};
