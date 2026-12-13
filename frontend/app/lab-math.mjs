/** Deterministic calculations shared by the local STEM simulations. */
export function buoyancy(mass, volume, fluidDensity) {
  if (![mass, volume, fluidDensity].every(x => Number.isFinite(x) && x > 0)) throw new RangeError('Positive finite values required');
  const density = mass / volume;
  const ratio = density / fluidDensity;
  const state = Math.abs(ratio - 1) < 1e-9 ? 'neutral' : ratio < 1 ? 'float' : 'sink';
  return { density, state, submerged: Math.min(1, ratio) * 100 };
}
export function reflection(angle, length = 100) {
  if (!Number.isFinite(angle) || angle < 0 || angle >= 90 || !Number.isFinite(length) || length <= 0) throw new RangeError('Angle must be in [0, 90)');
  const radians = angle * Math.PI / 180;
  return { reflectedAngle: angle, dx: length * Math.sin(radians), dy: length * Math.cos(radians) };
}
export function lineValue(m, c, x) { return m * x + c; }
export function xIntercept(m, c) { return m === 0 ? null : -c / m; }
// A pedagogical animation, not a molecular dynamics simulation.
function bounce(value, max) { const p = ((value % (2 * max)) + 2 * max) % (2 * max); return p <= max ? p : 2 * max - p; }
export function particlePosition(i, phase, intensity, seconds) {
  const speed = 0.25 + intensity / 100;
  const t = seconds * speed;
  const col = i % 8, row = Math.floor(i / 8);
  if (phase === 'solid') return { x: 44 + col * 24 + 2.5 * Math.sin(t * 9 + i), y: 112 + row * 22 + 2.5 * Math.cos(t * 8 + i) };
  const height = phase === 'liquid' ? 92 : 174;
  const factor = phase === 'liquid' ? 18 : 48;
  return { x: 12 + bounce(i * 37 + t * factor * (1 + (i % 5) / 4), 246), y: 190 - height + bounce(i * 53 + t * factor * (1 + (i % 7) / 5), height - 10) };
}
const topicLabs = {'PHY-01':'density','PHY-04':'particles','PHY-08':'reflection','MAT-12':'functions'};
export function labForTopic(id) { return Object.hasOwn(topicLabs,id) ? topicLabs[id] : null; }
