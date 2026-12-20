// WebGL guided upsampling for LiteRT's 256x256 alpha mask.
// Falls back by returning null when WebGL is unavailable or unstable.
(function (root) {
  'use strict';

  const SIDE = 256;
  const TEXEL = 1 / SIDE;
  let canvas = null;
  let gl = null;
  let program = null;
  let vertexBuffer = null;
  let guideTexture = null;
  let maskTexture = null;
  let failed = false;
  let failureReason = '';
  let draws = 0;

  const VERTEX_SHADER = `
    attribute vec2 aPosition;
    varying vec2 vUv;
    void main() {
      vUv = aPosition * 0.5 + 0.5;
      gl_Position = vec4(aPosition, 0.0, 1.0);
    }
  `;

  function fragmentShaderSource(precision) {
    return `
      precision ${precision} float;
      varying vec2 vUv;
      uniform sampler2D uGuide;
      uniform sampler2D uMask;
      uniform vec2 uTexel;
      uniform vec2 uGuideTexel;
      uniform vec4 uMaskRect;
      uniform float uRangeSharpness;
      uniform float uStrength;

      float luminance(vec3 c) {
        return dot(c, vec3(0.2126, 0.7152, 0.0722));
      }

      void main() {
        vec2 centerMaskUv = uMaskRect.xy + vUv * uMaskRect.zw;
        float centerLuma = luminance(texture2D(uGuide, vUv).rgb);
        float centerMask = texture2D(uMask, centerMaskUv).a;
        float weightedMask = 0.0;
        float totalWeight = 0.0;

        // 5x5 joint-bilateral neighborhood in the original 256px mask grid.
        for (int y = -2; y <= 2; y++) {
          for (int x = -2; x <= 2; x++) {
            vec2 offset = vec2(float(x), float(y));
            vec2 maskOffset = offset * uTexel;
            vec2 sampleMaskUv = clamp(centerMaskUv + maskOffset,
                                      uMaskRect.xy + 0.5 * uTexel,
                                      uMaskRect.xy + uMaskRect.zw - 0.5 * uTexel);
            vec2 guideOffset = maskOffset / max(uMaskRect.zw, vec2(0.0001));
            vec2 sampleGuideUv = clamp(vUv + guideOffset,
                                       0.5 * uGuideTexel,
                                       1.0 - 0.5 * uGuideTexel);
            float sampleLuma = luminance(texture2D(uGuide, sampleGuideUv).rgb);
            float difference = sampleLuma - centerLuma;
            float spatialWeight = exp(-dot(offset, offset) * 0.18);
            float rangeWeight = exp(-difference * difference * uRangeSharpness);
            float weight = spatialWeight * rangeWeight;
            weightedMask += texture2D(uMask, sampleMaskUv).a * weight;
            totalWeight += weight;
          }
        }

        float guidedMask = weightedMask / max(totalWeight, 0.0001);
        float alpha = clamp(mix(centerMask, guidedMask, uStrength), 0.0, 1.0);
        gl_FragColor = vec4(1.0, 1.0, 1.0, alpha);
      }
    `;
  }

  function compileShader(type, source) {
    const shader = gl.createShader(type);
    if (!shader) throw new Error('تعذر إنشاء Shader لتحسين القناع.');
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      const message = gl.getShaderInfoLog(shader) || 'Shader compilation failed';
      gl.deleteShader(shader);
      throw new Error(message);
    }
    return shader;
  }

  function createTexture() {
    const texture = gl.createTexture();
    if (!texture) throw new Error('تعذر حجز ذاكرة Texture لتحسين القناع.');
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return texture;
  }

  function initialize() {
    if (failed) return false;
    if (gl && program && vertexBuffer && guideTexture && maskTexture) return true;

    canvas = document.createElement('canvas');
    gl = canvas.getContext('webgl', {
      alpha: true,
      antialias: false,
      depth: false,
      stencil: false,
      premultipliedAlpha: false,
      preserveDrawingBuffer: true,
      powerPreference: 'low-power'
    });
    if (!gl) throw new Error('WebGL غير متاح في WebView الحالي.');

    canvas.addEventListener('webglcontextlost', function (event) {
      if (event && event.preventDefault) event.preventDefault();
      failed = true;
      failureReason = 'webgl-context-lost';
    });

    const precisionInfo = gl.getShaderPrecisionFormat
      ? gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT)
      : null;
    const precision = precisionInfo && precisionInfo.precision > 0 ? 'highp' : 'mediump';
    const vertex = compileShader(gl.VERTEX_SHADER, VERTEX_SHADER);
    const fragment = compileShader(gl.FRAGMENT_SHADER, fragmentShaderSource(precision));

    program = gl.createProgram();
    if (!program) throw new Error('تعذر إنشاء برنامج GPU لتحسين القناع.');
    gl.attachShader(program, vertex);
    gl.attachShader(program, fragment);
    gl.linkProgram(program);
    gl.deleteShader(vertex);
    gl.deleteShader(fragment);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      throw new Error(gl.getProgramInfoLog(program) || 'GPU program link failed');
    }

    vertexBuffer = gl.createBuffer();
    if (!vertexBuffer) throw new Error('تعذر إنشاء Vertex Buffer لتحسين القناع.');
    gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([
      -1, -1, 1, -1, -1, 1, 1, 1
    ]), gl.STATIC_DRAW);

    guideTexture = createTexture();
    maskTexture = createTexture();
    gl.useProgram(program);
    const position = gl.getAttribLocation(program, 'aPosition');
    if (position < 0) throw new Error('GPU position attribute is unavailable.');
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
    gl.uniform1i(gl.getUniformLocation(program, 'uGuide'), 0);
    gl.uniform1i(gl.getUniformLocation(program, 'uMask'), 1);
    gl.uniform2f(gl.getUniformLocation(program, 'uTexel'), TEXEL, TEXEL);
    gl.uniform2f(gl.getUniformLocation(program, 'uGuideTexel'), TEXEL, TEXEL);
    gl.uniform4f(gl.getUniformLocation(program, 'uMaskRect'), 0.0, 0.0, 1.0, 1.0);
    gl.uniform1f(gl.getUniformLocation(program, 'uRangeSharpness'), 20.0);
    gl.uniform1f(gl.getUniformLocation(program, 'uStrength'), 0.88);
    gl.disable(gl.BLEND);
    gl.disable(gl.DITHER);
    return true;
  }

  function upload(texture, unit, source) {
    gl.activeTexture(unit);
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, source);
  }

  function refine(guideFrame, lowResolutionMask, width, height, maskRect) {
    if (failed || !guideFrame || !lowResolutionMask) return null;
    const outWidth = Math.round(Number(width) || 0);
    const outHeight = Math.round(Number(height) || 0);
    if (guideFrame.width !== outWidth || guideFrame.height !== outHeight ||
        lowResolutionMask.width !== SIDE || lowResolutionMask.height !== SIDE ||
        outWidth < 2 || outHeight < 2 || outWidth > 960 || outHeight > 960) return null;

    try {
      if (!initialize()) return null;
      if (gl.isContextLost && gl.isContextLost()) throw new Error('WebGL context lost.');
      if (canvas.width !== outWidth) canvas.width = outWidth;
      if (canvas.height !== outHeight) canvas.height = outHeight;

      gl.viewport(0, 0, outWidth, outHeight);
      gl.useProgram(program);
      gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
      const rect = maskRect || { x: 0, y: 0, width: SIDE, height: SIDE };
      const rx = Math.max(0, Math.min(SIDE - 1, Number(rect.x) || 0));
      const ry = Math.max(0, Math.min(SIDE - 1, Number(rect.y) || 0));
      const rw = Math.max(1, Math.min(SIDE - rx, Number(rect.width) || SIDE));
      const rh = Math.max(1, Math.min(SIDE - ry, Number(rect.height) || SIDE));
      gl.uniform2f(gl.getUniformLocation(program, 'uGuideTexel'), 1 / outWidth, 1 / outHeight);
      gl.uniform4f(gl.getUniformLocation(program, 'uMaskRect'), rx / SIDE, ry / SIDE, rw / SIDE, rh / SIDE);
      gl.activeTexture(gl.TEXTURE0);
      upload(guideTexture, gl.TEXTURE0, guideFrame);
      upload(maskTexture, gl.TEXTURE1, lowResolutionMask);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      const error = gl.getError();
      if (error !== gl.NO_ERROR) throw new Error('WebGL mask refinement error: ' + error);
      draws += 1;
      return canvas;
    } catch (error) {
      failed = true;
      failureReason = String(error && error.message || error || 'gpu-failure');
      return null;
    }
  }

  function release() {
    try {
      if (gl && !gl.isContextLost()) {
        if (guideTexture) gl.deleteTexture(guideTexture);
        if (maskTexture) gl.deleteTexture(maskTexture);
        if (vertexBuffer) gl.deleteBuffer(vertexBuffer);
        if (program) gl.deleteProgram(program);
        const lose = gl.getExtension('WEBGL_lose_context');
        if (lose) lose.loseContext();
      }
    } catch (_) { }
    canvas = null;
    gl = null;
    program = null;
    vertexBuffer = null;
    guideTexture = null;
    maskTexture = null;
    failed = false;
    failureReason = '';
  }

  root.ClipForgeGpuMaskRefiner = Object.freeze({
    version: '0.15.0',
    refine,
    release,
    get diagnostics() {
      return Object.freeze({ enabled: !!(gl && program && !failed), draws, failureReason });
    }
  });
})(typeof window !== 'undefined' ? window : globalThis);