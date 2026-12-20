const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function loadRefiner({ webgl = true } = {}) {
  const calls = { draws: 0, uploaded: 0, released: 0 };
  const gl = {
    VERTEX_SHADER: 1, FRAGMENT_SHADER: 2, COMPILE_STATUS: 3, LINK_STATUS: 4,
    ARRAY_BUFFER: 5, STATIC_DRAW: 6, TEXTURE_2D: 7, TEXTURE_MIN_FILTER: 8,
    TEXTURE_MAG_FILTER: 9, TEXTURE_WRAP_S: 10, TEXTURE_WRAP_T: 11,
    LINEAR: 12, CLAMP_TO_EDGE: 13, FLOAT: 14, BLEND: 15, DITHER: 16,
    TEXTURE0: 17, TEXTURE1: 18, UNPACK_FLIP_Y_WEBGL: 19, RGBA: 20,
    UNSIGNED_BYTE: 21, TRIANGLE_STRIP: 22, NO_ERROR: 0, HIGH_FLOAT: 23,
    createShader: () => ({}), shaderSource() {}, compileShader() {},
    getShaderParameter: () => true, getShaderInfoLog: () => '', deleteShader() {},
    createProgram: () => ({}), attachShader() {}, linkProgram() {},
    getProgramParameter: () => true, getProgramInfoLog: () => '',
    createBuffer: () => ({}), bindBuffer() {}, bufferData() {},
    createTexture: () => ({}), bindTexture() {}, texParameteri() {},
    useProgram() {}, getAttribLocation: () => 0, enableVertexAttribArray() {},
    vertexAttribPointer() {}, getUniformLocation: () => ({}), uniform1i() {},
    uniform2f() {}, uniform4f() {}, uniform1f() {}, disable() {}, activeTexture() {},
    pixelStorei() {}, texImage2D() { calls.uploaded += 1; },
    viewport() {}, drawArrays() { calls.draws += 1; }, getError: () => 0,
    isContextLost: () => false, getExtension: () => null,
    getShaderPrecisionFormat: () => ({ precision: 23 }),
    deleteTexture() {}, deleteBuffer() {}, deleteProgram() {},
  };
  const canvas = {
    width: 1, height: 1,
    getContext(type) { return type === 'webgl' && webgl ? gl : null; },
    addEventListener() {},
  };
  const window = {};
  const sandbox = { window, document: { createElement: () => ({ ...canvas }) },
    Float32Array, Math, Number, Object, String, Error };
  const source = fs.readFileSync(path.join(__dirname, '../gpu-mask-refinement.js'), 'utf8');
  vm.runInNewContext(source, sandbox);
  return { api: window.ClipForgeGpuMaskRefiner, calls };
}

test('GPU mask refiner renders a target-size canvas from 256px guide and mask textures', () => {
  const { api, calls } = loadRefiner();
  const output = api.refine({ width: 640, height: 360 }, { width: 256, height: 256 }, 640, 360, { x: 0, y: 56, width: 256, height: 144 });
  assert.ok(output, api.diagnostics.failureReason);
  assert.equal(output.width, 640);
  assert.equal(output.height, 360);
  assert.equal(calls.uploaded, 2);
  assert.equal(calls.draws, 1);
  assert.equal(api.diagnostics.enabled, true);
  assert.equal(api.diagnostics.draws, 1);
});

test('GPU mask refiner returns null when WebGL is unavailable', () => {
  const { api } = loadRefiner({ webgl: false });
  const output = api.refine({ width: 640, height: 360 }, { width: 256, height: 256 }, 640, 360, { x: 0, y: 56, width: 256, height: 144 });
  assert.equal(output, null);
  assert.equal(api.diagnostics.enabled, false);
  assert.match(api.diagnostics.failureReason, /WebGL/);
});

test('GPU mask refiner rejects unexpected dimensions without a GPU draw', () => {
  const { api, calls } = loadRefiner();
  assert.equal(api.refine({ width: 640, height: 360 }, { width: 128, height: 128 }, 640, 360), null);
  assert.equal(calls.draws, 0);
});
