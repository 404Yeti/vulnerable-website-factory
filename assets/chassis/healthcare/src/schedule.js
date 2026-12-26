'use strict';

// Availability is derived from persisted appointments. A slot stays open only when
// no active appointment still holds it.
const ACTIVE = new Set(['scheduled', 'checked-in']);

function isActive(status) {
  return ACTIVE.has(status);
}

function slotTaken(appointments, slotId) {
  return appointments.some((row) => row.slot_id === slotId && isActive(row.status));
}

function openSlots(slots, appointments) {
  return slots.filter((slot) => !slotTaken(appointments, slot.id));
}

module.exports = { ACTIVE, isActive, slotTaken, openSlots };
