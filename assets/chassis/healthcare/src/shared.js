'use strict';

// Load a chassis helper from the source tree in tests, or from the image at runtime.
const fs = require('fs');
const path = require('path');

function shared(name) {
  const local = path.join(__dirname, '..', '..', 'lib', name);
  return require(fs.existsSync(local) ? local : path.join('/chassis/lib', name));
}

module.exports = shared;
