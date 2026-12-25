// Pure functions (tested with Node) plus a small DOM renderer. No external libraries.
const NO_DATA = '#bdbdbd';
const SHADES = ['#fee5d9', '#fcae91', '#fb6a4a', '#de2d26', '#a50f15'];

function colour(value, max) {
  if (value === null || value === undefined) return NO_DATA; // unmatched is not zero
  if (max <= 0) return SHADES[0];
  return SHADES[Math.min(SHADES.length - 1, Math.floor((value / max) * SHADES.length))];
}

function polygons(geometry) {
  return geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
}

function toShapes(collection, width, metric) {
  const points = collection.features.flatMap(f => polygons(f.geometry).flat(2));
  if (!points.length) throw new Error('The file has no polygons');
  let [minX, minY, maxX, maxY] = [Infinity, Infinity, -Infinity, -Infinity];
  for (const [x, y] of points) {
    minX = Math.min(minX, x); maxX = Math.max(maxX, x);
    minY = Math.min(minY, y); maxY = Math.max(maxY, y);
  }
  // Shrink longitude by cos(latitude) so shapes are not stretched east-west.
  const k = Math.cos(((minY + maxY) / 2) * Math.PI / 180);
  const scale = width / ((maxX - minX) * k);
  const project = ([x, y]) => `${((x - minX) * k * scale).toFixed(1)},${((maxY - y) * scale).toFixed(1)}`;
  const max = Math.max(0, ...collection.features.map(f => f.properties[metric] ?? 0));
  return {
    height: (maxY - minY) * scale,
    shapes: collection.features.map(f => ({
      d: polygons(f.geometry).flat().map(ring => 'M' + ring.map(project).join('L') + 'Z').join(''),
      fill: colour(f.properties[metric], max),
      label: `${f.properties.name}: ${f.properties[metric] ?? 'no matched data'}` +
             (f.properties.year ? ` (${f.properties.year})` : ''),
    })),
  };
}

function render(svg, collection, metric) {
  const { height, shapes } = toShapes(collection, 800, metric);
  svg.setAttribute('viewBox', `0 0 800 ${height}`);
  svg.replaceChildren(...shapes.map(shape => {
    const make = name => document.createElementNS('http://www.w3.org/2000/svg', name);
    const path = make('path'), title = make('title');
    path.setAttribute('d', shape.d);
    path.setAttribute('fill', shape.fill);
    path.setAttribute('fill-rule', 'evenodd');
    path.setAttribute('stroke', '#333');
    path.setAttribute('vector-effect', 'non-scaling-stroke');
    title.textContent = shape.label; // textContent: file contents are never parsed as HTML
    path.append(title);
    return path;
  }));
}

if (typeof module !== 'undefined') module.exports = { colour, toShapes, NO_DATA };
