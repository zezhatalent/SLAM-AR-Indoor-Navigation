// Thin wrapper around the FastAPI backend.

const API = '/api';

async function get(path) {
  const r = await fetch(API + path);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

async function post(path, body) {
  const r = await fetch(API + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {}),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export const api = {
  map: () => get('/map'),
  state: () => get('/state'),
  hazards: () => get('/hazards'),

  move: (distance = 1) => post('/localization/move', { distance }),
  turn: (angle = 90) => post('/localization/turn', { angle }),
  reset: () => post('/localization/reset', {}),
  teleport: (x, y, heading) => post('/localization/teleport', { x, y, heading }),
  loopClosure: () => post('/localization/loop_closure', {}),

  navigate: (destination) => post('/navigate', { destination }),
  navigatePoint: (x, y) => post('/navigate/point', { x, y }),
  stopNav: () => post('/navigate/stop', {}),
  nextInstruction: () => get('/navigate/next'),

  voice: (text) => post('/voice/command', { text }),

  fieldtest: (body) => post('/fieldtest/run', body),
  fieldResults: () => get('/fieldtest/results'),
};
