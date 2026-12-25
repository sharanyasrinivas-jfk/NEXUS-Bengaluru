// SYNTHETIC shapes only.
const test = require('node:test');
const assert = require('node:assert');
const { toShapes, colour, NO_DATA } = require('./map.js');

const area = (name, total, x) => ({
  type: 'Feature',
  geometry: { type: 'MultiPolygon', coordinates: [[[[x, 0], [x + 1, 0], [x + 1, 1], [x, 1], [x, 0]]]] },
  properties: { name, total_crashes: total, year: total === null ? null : 2024 },
});

test('unmatched areas are grey, not zero', () => {
  const { shapes } = toShapes({ features: [area('A', 10, 0), area('B', null, 1)] }, 800, 'total_crashes');
  assert.notStrictEqual(shapes[0].fill, NO_DATA);
  assert.strictEqual(shapes[1].fill, NO_DATA);
  assert.match(shapes[1].label, /no matched data/);
  assert.notStrictEqual(colour(0, 10), NO_DATA);
});

test('shapes fit the width with north at the top', () => {
  const { shapes, height } = toShapes({ features: [area('A', 1, 0)] }, 800, 'total_crashes');
  assert.ok(shapes[0].d.startsWith(`M0.0,${height.toFixed(1)}`));
  assert.ok(shapes[0].d.includes('800.0,0.0'));
});

test('an empty file is an error', () => {
  assert.throws(() => toShapes({ features: [] }, 800, 'total_crashes'), /no polygons/);
});
