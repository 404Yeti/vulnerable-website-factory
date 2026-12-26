'use strict';

// Generic lab entry. The specification and presentation live beside this file.
const spec = require('./composition.json');
module.exports = require('./compose-runtime')(spec, __dirname);
