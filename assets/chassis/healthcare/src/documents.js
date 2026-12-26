'use strict';

// Text documents only. Binary downloads stay outside this slice.
function documentText(doc) {
  return [
    doc.title,
    'Reference ' + doc.reference,
    'Issued ' + doc.issued_at,
    '',
    doc.body,
    '',
  ].join('\n');
}

module.exports = { documentText };
