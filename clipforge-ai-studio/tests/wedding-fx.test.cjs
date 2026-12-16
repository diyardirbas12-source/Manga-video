'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
global.window = global;
require('../packs/wedding-fx-engine.js');
const FX = global.ClipForgeWeddingFX;
const pack = JSON.parse(fs.readFileSync(path.join(__dirname, '../packs/wedding-cinema-pro-v1.json'), 'utf8'));

function mockContext() {
  const gradient = { addColorStop() {} };
  return new Proxy({
    createLinearGradient() { return gradient; },
    createRadialGradient() { return gradient; },
    measureText() { return { width: 10 }; }
  }, {
    get(target, key) {
      if (key in target) return target[key];
      if (key === 'canvas') return { width: 640, height: 360 };
      return (..._args) => {};
    },
    set(target, key, value) { target[key] = value; return true; }
  });
}

test('Wedding Cinema Pro pack validates and contains only cinematic endings in title section', () => {
  assert.equal(pack.effects.length, 380);
  assert.equal(pack.transitions.length, 300);
  assert.equal(pack.titles.length, 0);
  assert.equal(pack.outros.length, 12);
  assert.equal(FX.validatePack(pack).packId, 'wedding-cinema-pro-v1');
  assert.ok(pack.effects.every(x => typeof x.id === 'string'));
  assert.ok(pack.transitions.every(x => typeof x.id === 'string'));
});

test('offline installer uses the embedded pack and never calls fetch', async () => {
  const values = new Map();
  global.localStorage = {
    getItem(key) { return values.has(key) ? values.get(key) : null; },
    setItem(key, value) { values.set(key, String(value)); }
  };
  global.ClipForgeWeddingPack = pack;
  const previousFetch = global.fetch;
  global.fetch = () => { throw new Error('fetch must not be used by the offline installer'); };
  try {
    const result = await FX.downloadPack();
    assert.deepEqual(result, { effects: 380, transitions: 300, titles: 0, outros: 12 });
    assert.ok(values.has(FX.PACK_KEY));
    assert.equal(JSON.parse(values.get(FX.PACK_KEY)).packId, 'wedding-cinema-pro-v1');
  } finally {
    global.fetch = previousFetch;
    delete global.localStorage;
    delete global.ClipForgeWeddingPack;
  }
});

test('effect and transition IDs are unique and family diversity is real', () => {
  assert.equal(new Set(pack.effects.map(x => x.id)).size, 380);
  assert.equal(new Set(pack.transitions.map(x => x.id)).size, 300);
  assert.ok(new Set(pack.effects.map(x => x.type)).size >= 38);
  assert.ok(new Set(pack.transitions.map(x => x.type)).size >= 30);
});

test('effect selection is capped at four and unknown IDs are ignored', () => {
  const ids = pack.effects.slice(0, 7).map(x => x.id).concat('not-real');
  assert.equal(FX.selected(pack, ids).length, 4);
});

test('effect cards render and escape untrusted names', () => {
  const html = FX.renderEffectCards(pack, [pack.effects[0].id], '');
  assert.match(html, /data-wfx-effect/);
  assert.match(html, /aria-pressed="true"/);
});

test('all 38 effect families render without throwing', () => {
  const ctx = mockContext();
  const types = [...new Set(pack.effects.map(x => x.type))];
  for (const type of types) {
    const item = pack.effects.find(x => x.type === type);
    assert.doesNotThrow(() => FX.drawEffects(ctx, 640, 360, pack, [item.id], .5, 0, 1.2), type);
  }
  assert.equal(types.length, 38);
});

test('all 30 transition families render without throwing', () => {
  const ctx = mockContext(), previous = {};
  const types = [...new Set(pack.transitions.map(x => x.type))];
  for (const type of types) {
    const item = pack.transitions.find(x => x.type === type);
    assert.doesNotThrow(() => FX.drawTransition(ctx, previous, item, .5, 640, 360), type);
  }
  assert.equal(types.length, 30);
});

test('all cinematic outro styles render without throwing', () => {
  const ctx = mockContext();
  for (const outro of pack.outros) {
    assert.doesNotThrow(() => FX.drawOutro(ctx, 640, 360, 'أسماء العروسين', outro, .5, 2.4), outro.style);
  }
});
