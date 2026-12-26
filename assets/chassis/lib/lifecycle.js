'use strict';

// Reusable status machines. A transition is allowed only when the target is listed
// for the current status. Terminal statuses have an empty list.
const MACHINES = {
  appointment: {
    scheduled: ['checked-in', 'cancelled', 'rescheduled'],
    'checked-in': ['completed', 'cancelled'],
    completed: [],
    cancelled: [],
    rescheduled: [],
  },
  referral: {
    draft: ['submitted'],
    submitted: ['accepted', 'declined'],
    accepted: ['completed'],
    declined: [],
    completed: [],
  },
  lab_order: {
    ordered: ['collected', 'cancelled'],
    collected: ['processing'],
    processing: ['resulted'],
    resulted: ['reported'],
    reported: [],
    cancelled: [],
  },
  specimen: {
    pending: ['collected'],
    collected: ['received'],
    received: ['processing'],
    processing: ['resulted'],
    resulted: [],
  },
  job: {
    queued: ['in_progress', 'cancelled'],
    in_progress: ['ready', 'cancelled'],
    ready: ['collected'],
    collected: [],
    cancelled: [],
  },
  rental: {
    requested: ['confirmed', 'cancelled'],
    confirmed: ['dispatched', 'cancelled'],
    dispatched: ['returned'],
    returned: [],
    cancelled: [],
  },
};

function nextStatuses(kind, from) {
  const machine = MACHINES[kind];
  if (!machine || !Object.prototype.hasOwnProperty.call(machine, from)) return [];
  return machine[from].slice();
}

function canTransition(kind, from, to) {
  return nextStatuses(kind, from).includes(to);
}

module.exports = { MACHINES, canTransition, nextStatuses };
