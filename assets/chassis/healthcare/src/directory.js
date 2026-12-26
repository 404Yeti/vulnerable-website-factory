'use strict';

// Synthetic clinic directory. Names, identifiers, dates and amounts are fictional
// and stay consistent across patients, clinicians, visits and laboratory orders.

const departments = [
  { slug: 'family-medicine', name: 'Family medicine', fee_cents: 18000 },
  { slug: 'cardiology', name: 'Cardiology', fee_cents: 24000 },
  { slug: 'physiotherapy', name: 'Physiotherapy', fee_cents: 9500 },
  { slug: 'laboratory', name: 'Laboratory', fee_cents: 12000 },
];

const clinicians = [
  { code: 'CL-11', name: 'Lena Okonkwo', department: 'family-medicine' },
  { code: 'CL-12', name: 'Priya Shah', department: 'cardiology' },
  { code: 'CL-13', name: 'Mateo Ruiz', department: 'physiotherapy' },
  { code: 'CL-14', name: 'Hannah Cole', department: 'laboratory' },
];

const given = [
  'Adaeze', 'Jonah', 'Mira', 'Owen', 'Sable', 'Ivo', 'Nia', 'Callum',
  'Leila', 'Hugo', 'Amara', 'Felix', 'Rina', 'Theo', 'Yara', 'Ellis',
  'Noor', 'Pavel', 'Soren', 'Amina', 'Jules', 'Keiko', 'Bram', 'Talia',
];
const family = [
  'Nwosu', 'Pell', 'Sato', 'Berg', 'Quinn', 'Marin', 'Okada', 'Frost',
  'Haddad', 'Ivers', 'Coley', 'Nguyen', 'Patel', 'Brooks', 'Silva', 'Kerr',
  'Rahman', 'Novak', 'Adler', 'Mensah', 'Park', 'Ito', 'Voss', 'Reed',
];

const patients = given.map((first, index) => {
  const department = departments[index % departments.length];
  const clinician = clinicians[index % clinicians.length];
  return {
    mrn: 'MH-' + String(1001 + index),
    name: first + ' ' + family[index],
    department: department.slug,
    clinician: clinician.code,
    born: '19' + String(68 + (index % 20)) + '-0' + String((index % 9) + 1) + '-14',
  };
});

const tests = [
  { code: 'HM-01', name: 'Harbour metabolic panel', price_cents: 6400 },
  { code: 'NC-02', name: 'North quay culture', price_cents: 4200 },
  { code: 'CB-03', name: 'Cedar blood count', price_cents: 3800 },
  { code: 'LP-04', name: 'Lantern lipid panel', price_cents: 5100 },
  { code: 'TH-05', name: 'Tide hormone panel', price_cents: 7200 },
  { code: 'UR-06', name: 'Quay urine screen', price_cents: 2900 },
];

const ORDER_STATUSES = ['ordered', 'collected', 'processing', 'resulted', 'reported', 'processing'];

const labOrders = patients.map((patient, index) => {
  const test = tests[index % tests.length];
  const day = 6 + (index % 4);
  const hour = index % 2 === 0 ? '09:15' : '13:40';
  return {
    accession: 'LO-' + String(2401 + index),
    specimen: 'SP-' + String(2401 + index),
    patient: patient.mrn,
    test: test.code,
    title: test.name,
    amount_cents: test.price_cents,
    status: ORDER_STATUSES[index % ORDER_STATUSES.length],
    ordered_at: '2026-04-0' + String(day) + ' ' + hour,
  };
});

const SLOT_DAYS = ['2026-04-07', '2026-04-08', '2026-04-09'];
const SLOT_TIMES = ['09:00', '11:00', '14:00'];

const slots = [];
clinicians.forEach((clinician) => {
  SLOT_DAYS.forEach((day) => {
    SLOT_TIMES.forEach((time) => {
      slots.push({
        clinician: clinician.code,
        starts_at: day + ' ' + time,
      });
    });
  });
});

module.exports = { departments, clinicians, patients, tests, labOrders, slots };
