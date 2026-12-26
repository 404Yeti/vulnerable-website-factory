'use strict';

// Availability is derived from persisted appointments. A slot stays open only when
// no active appointment still holds it.
const ACTIVE = new Set(['scheduled', 'checked-in']);

function isActive(status, statuses) {
  return (statuses ? new Set(statuses) : ACTIVE).has(status);
}

function slotTaken(appointments, slotId, statuses) {
  return appointments.some((row) => row.slot_id === slotId && isActive(row.status, statuses));
}

function openSlots(slots, appointments, statuses) {
  return slots.filter((slot) => !slotTaken(appointments, slot.id, statuses));
}

module.exports = { ACTIVE, isActive, slotTaken, openSlots };
