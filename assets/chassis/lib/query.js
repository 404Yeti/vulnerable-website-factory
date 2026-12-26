'use strict';

// Search and pagination helpers. Callers still own the SQL and the page size.
function searchText(raw, limit) {
  const max = limit == null ? 80 : limit;
  return String(raw || '').trim().slice(0, max);
}

function like(value) {
  return '%' + String(value || '').replace(/[%_]/g, '') + '%';
}

function pageOf(raw) {
  const page = Number.parseInt(raw, 10);
  return Number.isInteger(page) && page > 0 ? page : 1;
}

function pageCount(total, pageSize) {
  return Math.max(1, Math.ceil(total / pageSize));
}

function offset(page, pageSize) {
  return (page - 1) * pageSize;
}

function listModel(rows, page, total, pageSize) {
  return { rows, page, pages: pageCount(total, pageSize), total };
}

module.exports = { searchText, like, pageOf, pageCount, offset, listModel };
