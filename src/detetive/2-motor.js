/* =========================================================
   MOTOR GRÁFICO ESCAPE 42 PARA TV (mesmo do /realista)
   WebGL 1 puro, um shader só, luz assada no Blender (cena3d/assar_detetive.py -> cena-detetive/).
   Casca: textura repetida nítida x mapa de luz. Móveis: cor assada num atlas. Vidro por último, translúcido.
   Extras desta sala: peça que desliza (gaveta, uniforme uOff), tela do monitor e LED desenhados vivos (uMode 3).
   Coordenadas do Blender: x leste, y norte, z para cima; yaw 0 olha para +y.
   ========================================================= */
const FR = { x: .35, y: -1.55, vx: 0, vy: 0, room: 'o', ready: false, busy: false, scale: 1, fpsN: 0, fpsT: 0, cap30: Q.tv, lastDraw: 0, dts: 0, loadT: 0 };
const V = { yaw: 0, pitch: -.06, ty: 0, tp: -.06, keys: {}, lx: 0, ly: 0, lT: 0, lxs: 0, lys: 0 };
const P = { mx: 0, mz: 0, mT: 0 };
let FG = null;
const F_SPEED = 1.7, F_PR = .28;
const TW = () => ($('#tv') && $('#tv').clientWidth) || innerWidth, TH = () => ($('#tv') && $('#tv').clientHeight) || innerHeight;
const clampP = p => Math.max(-1.25, Math.min(1.25, p));

function initFree(onReady) {
  const tvEl = $('#tv');
  const cvs = document.createElement('canvas'); cvs.style.cssText = 'display:block;width:100%;height:100%';
  tvEl.insertBefore(cvs, tvEl.firstChild);
  const gl = cvs.getContext('webgl', { antialias: true, alpha: false, depth: true, stencil: false }) || cvs.getContext('experimental-webgl', { antialias: true });
  if (!gl) { $('#roomNote').textContent = 'Este navegador não tem WebGL.'; return; }
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s)); return s; };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, 'attribute vec3 p; attribute vec2 uv; attribute vec2 lm; uniform mat4 m; uniform vec3 uOff; varying vec2 vUv; varying vec2 vLm; varying vec3 vP;' +
    'void main(){ vec3 q = p + uOff; vUv = uv; vLm = lm; vP = q; gl_Position = m * vec4(q, 1.0); }'));
  // precisão alta: em mediump (16 bits, comum em TV) a textura treme ao andar
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, '#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n' +
    'uniform sampler2D tA; uniform sampler2D tL; uniform sampler2D tT; uniform float uMode; uniform float uEmit; uniform float uExp; uniform vec3 uCam; uniform vec3 uDir; uniform float uLamp; uniform float uFade; uniform vec3 uTint;' +
    'varying vec2 vUv; varying vec2 vLm; varying vec3 vP;' +
    'void main(){' +
    ' if (uMode > 2.5) { gl_FragColor = vec4(texture2D(tA, vUv).rgb * uTint * (1.0 - uFade), 1.0); return; }' + // tela do monitor / LED: cor própria, sem luz
    ' if (uMode > 1.5) { gl_FragColor = vec4(vec3(0.55, 0.62, 0.62) * (1.0 - uFade), 0.28); return; }' +
    ' vec3 L = texture2D(tL, vLm).rgb; L = L * L * sqrt(L) * 6.0;' + // (v ^ 2,5) x 6: desfaz a codificação do bake
    ' vec3 col = L;' +
    ' if (uMode < 0.5) { vec3 a = texture2D(tA, vUv, 0.35).rgb; a = a * a * (0.25 * a + 0.75); col = a * (L + uEmit); }' +
    ' vec3 d = vP - uCam; float dist = length(d); float s = smoothstep(0.84, 0.97, dot(d / dist, uDir)) * uLamp / (1.0 + dist * dist * 0.25);' +
    ' col *= uExp * (1.0 + s * 2.2);' +
    ' vec3 u = sqrt(col / (col + 1.0));' +
    ' vec3 o = vec3(texture2D(tT, vec2(u.r, 0.5)).r, texture2D(tT, vec2(u.g, 0.5)).r, texture2D(tT, vec2(u.b, 0.5)).r);' +
    ' o = clamp(mix(vec3(dot(o, vec3(0.3, 0.59, 0.11))), o, 1.3), 0.0, 1.0);' +
    ' gl_FragColor = vec4(o * (1.0 - uFade), 1.0); }'));
  gl.bindAttribLocation(prog, 0, 'p'); gl.linkProgram(prog); gl.useProgram(prog);
  const U = n => gl.getUniformLocation(prog, n);
  FG = { gl, cvs, prog, uM: U('m'), uMode: U('uMode'), uEmit: U('uEmit'), uExp: U('uExp'), uCam: U('uCam'), uDir: U('uDir'), uLamp: U('uLamp'), uFade: U('uFade'), uOff: U('uOff'), uTint: U('uTint'),
    lp: gl.getAttribLocation(prog, 'p'), lu: gl.getAttribLocation(prog, 'uv'), ll: gl.getAttribLocation(prog, 'lm'), tex: {}, mesh: {}, data: null, fade: 1, fadeTo: 0, onFade: null,
    aniso: gl.getExtension('EXT_texture_filter_anisotropic') || gl.getExtension('WEBKIT_EXT_texture_filter_anisotropic'), screen: null, white: null };
  gl.uniform1i(U('tA'), 0); gl.uniform1i(U('tL'), 1); gl.uniform1i(U('tT'), 2); fTone(gl);
  gl.uniform3f(FG.uOff, 0, 0, 0); gl.uniform3f(FG.uTint, 1, 1, 1); gl.uniform1f(FG.uLamp, 0);
  gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); // malha do Blender sem garantia de lado: desenha os dois
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  // textura branca 1x1 (LED) e a tela do monitor (canvas 512 x 512 desenhado pelo jogo)
  FG.white = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, FG.white); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array([255, 255, 255]));
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  const resize = () => { const s = Math.min(window.devicePixelRatio || 1, (Q.tv ? 1280 : 1920) / Math.max(1, TW())) * FR.scale; cvs.width = Math.round(TW() * s); cvs.height = Math.round(TH() * s); gl.viewport(0, 0, cvs.width, cvs.height); };
  FG.resize = resize; addEventListener('resize', resize); resize();
  fGet(SCENE + 'cena.json', 'json').then(D => { FG.data = D; return fRoom('o'); })
    .then(() => { FR.ready = true; onReady && onReady(); }, e => { console.error(e); flashMsg('Não consegui carregar o cenário. Recarregue a página.', '#e0675c'); });
}
function fGet(url, type) {
  return new Promise((res, rej) => { const x = new XMLHttpRequest(); x.open('GET', url); x.responseType = type === 'json' ? 'text' : 'arraybuffer'; x.onload = () => x.status === 200 ? res(type === 'json' ? JSON.parse(x.responseText) : x.response) : rej(url); x.onerror = () => rej(url); x.send(); });
}
function fTexParams(gl, mip, repeat) {
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  const w = repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, w); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, w);
  if (FG.aniso) gl.texParameterf(gl.TEXTURE_2D, FG.aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(FG.aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
}
function fTex(name, repeat) {
  if (FG.tex[name]) return FG.tex[name];
  return FG.tex[name] = new Promise((res, rej) => {
    const im = new Image(); im.onerror = () => rej(name);
    im.onload = () => {
      FR.loadT = performance.now(); // enviar textura trava a TV um instante: não conta na medição de desempenho
      const gl = FG.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im);
      const mip = !/^luz_/.test(name); if (mip) gl.generateMipmap(gl.TEXTURE_2D); // mapa de luz sem mipmap (senão aparecem emendas)
      fTexParams(gl, mip, repeat); res(t);
    };
    im.src = SCENE + name;
  });
}
function fMesh(name) {
  if (FG.mesh[name]) return FG.mesh[name];
  return FG.mesh[name] = fGet(SCENE + name).then(buf => {
    const gl = FG.gl, h = new Uint32Array(buf, 0, 2), nv = h[0], ni = h[1];
    const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(buf, 8, nv * 24), gl.STATIC_DRAW);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(buf, 8 + nv * 24, ni), gl.STATIC_DRAW);
    return { vb, ib, ni };
  });
}
function fRoom(r) {
  const D = FG.data, R = D.rooms[r], jobs = [];
  jobs.push(fMesh(R.casca.mesh), fTex(R.casca.tex)); R.casca.draws.forEach(d => { const M = D.mats[d[0]]; if (M) jobs.push(fTex(M.tex, !isDecal(d[0]))); });
  R.moveis.meshes.forEach(m => jobs.push(fMesh(m))); jobs.push(fTex(R.moveis.tex));
  Object.keys(R.dyn || {}).forEach(k => jobs.push(fMesh(R.dyn[k].mesh), fTex(R.dyn[k].tex)));
  ['vidro', 'tela', 'led'].forEach(k => { if (R[k]) jobs.push(fMesh(R[k])); });
  return Promise.all(jobs);
}
const isDecal = n => !/^(piso_|forro|tinta_|tijolo)/.test(n);
// tabela de cores finais (AgX calculado uma vez só); entrada: sqrt(c / (c + 1))
function fTone(gl) {
  const N = 1024, px = new Uint8Array(N * 4);
  const mul = (m, v) => [m[0] * v[0] + m[3] * v[1] + m[6] * v[2], m[1] * v[0] + m[4] * v[1] + m[7] * v[2], m[2] * v[0] + m[5] * v[1] + m[8] * v[2]];
  const A = [0.6274, 0.0691, 0.0164, 0.3293, 0.9195, 0.0880, 0.0433, 0.0113, 0.8956], B = [0.8566, 0.1373, 0.1119, 0.0951, 0.7612, 0.0768, 0.0483, 0.1014, 0.8113];
  const C = [1.1271, -0.1413, -0.1413, -0.1106, 1.1578, -0.1106, -0.0165, -0.0165, 1.2519], E = [1.6605, -0.1246, -0.0182, -0.5876, 1.1329, -0.1006, -0.0728, -0.0083, 1.1187];
  const con = x => { const x2 = x * x, x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232; };
  const lg = Math.log2 || (v => Math.log(v) / Math.LN2);
  for (let i = 0; i < N; i++) {
    const u = Math.min(i / (N - 1), .9999), q = u * u, x = q / (1 - q);
    let c = mul(B, mul(A, [x, x, x])).map(v => con(Math.max(0, Math.min(1, (lg(Math.max(v, 1e-4)) + 12.47393) / 16.5))));
    c = mul(C, c).map(v => Math.pow(Math.max(v, 0), 2.2)); c = mul(E, c).map(v => Math.pow(Math.max(0, Math.min(1, v)), 1 / 2.2));
    let o = (c[0] + c[1] + c[2]) / 3; o = o + (o * o * (3 - 2 * o) - o) * .4;
    px[i * 4] = px[i * 4 + 1] = px[i * 4 + 2] = Math.round(Math.max(0, Math.min(1, o)) * 255); px[i * 4 + 3] = 255;
  }
  const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, N, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, px);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.activeTexture(gl.TEXTURE0);
}
function fBind(m) {
  const gl = FG.gl; gl.bindBuffer(gl.ARRAY_BUFFER, m.vb); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, m.ib);
  gl.enableVertexAttribArray(FG.lp); gl.vertexAttribPointer(FG.lp, 3, gl.FLOAT, false, 24, 0);
  if (FG.lu >= 0) { gl.enableVertexAttribArray(FG.lu); gl.vertexAttribPointer(FG.lu, 2, gl.FLOAT, false, 24, 12); }
  if (FG.ll >= 0) { gl.enableVertexAttribArray(FG.ll); gl.vertexAttribPointer(FG.ll, 2, gl.UNSIGNED_SHORT, true, 24, 20); }
}
const fDone = {};
function fGot(kind, name, repeat) {
  const key = kind + name; if (fDone[key]) return fDone[key];
  const p = kind === 'm' ? fMesh(name) : fTex(name, repeat); p.then(v => { fDone[key] = v; }, () => {});
  return null;
}
/* tela do monitor: canvas desenhado pelo jogo, enviado só quando muda */
function fScreen(canvas) {
  const gl = FG.gl; if (!FG.screen) FG.screen = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, FG.screen); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, canvas); gl.generateMipmap(gl.TEXTURE_2D); fTexParams(gl, true, false);
}
function fDraw(mat, st) {
  const gl = FG.gl, D = FG.data, R = D.rooms.o;
  gl.uniformMatrix4fv(FG.uM, false, mat);
  const plain = (meshName, lt, mode) => {
    const m = fGot('m', meshName); if (!m || !lt) return;
    fBind(m); gl.uniform1f(FG.uMode, mode); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, lt); gl.uniform1f(FG.uEmit, 0);
    gl.drawElements(gl.TRIANGLES, m.ni, gl.UNSIGNED_SHORT, 0);
  };
  // casca: cada material com sua textura repetida (ou decalque) x mapa de luz
  const cm = fGot('m', R.casca.mesh), cl = fGot('t', R.casca.tex);
  if (cm && cl) {
    fBind(cm); gl.uniform1f(FG.uMode, 0); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, cl);
    R.casca.draws.forEach(d => {
      const M = D.mats[d[0]]; if (!M) return; const decal = isDecal(d[0]); const at = fGot('t', M.tex, !decal); if (!at) return;
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, at); gl.uniform1f(FG.uEmit, M.emit || 0);
      if (decal) { gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-2, -4); } // decalque não "briga" com a superfície de trás
      gl.drawElements(gl.TRIANGLES, d[2], gl.UNSIGNED_SHORT, d[1] * 2);
      if (decal) gl.disable(gl.POLYGON_OFFSET_FILL);
    });
  }
  const atlas = fGot('t', R.moveis.tex);
  R.moveis.meshes.forEach(n => plain(n, atlas, 1));
  // gaveta do arquivo: desliza pelo eixo dela
  Object.keys(R.dyn || {}).forEach(k => {
    const d = R.dyn[k], o = (st.dyn && st.dyn[k]) || 0, ax = d.axis || [1, 0, 0], L = (d.open || .4) * o;
    gl.uniform3f(FG.uOff, ax[0] * L, ax[1] * L, ax[2] * L); plain(d.mesh, fGot('t', d.tex), 1); gl.uniform3f(FG.uOff, 0, 0, 0);
  });
  // tela do monitor e LED da secretária
  if (R.tela && FG.screen) { const m = fGot('m', R.tela); if (m) { fBind(m); gl.uniform1f(FG.uMode, 3); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, FG.screen); const b = st.screenB || 1; gl.uniform3f(FG.uTint, b, b, b); gl.drawElements(gl.TRIANGLES, m.ni, gl.UNSIGNED_SHORT, 0); } }
  if (R.led) { const m = fGot('m', R.led); if (m) { fBind(m); gl.uniform1f(FG.uMode, 3); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, FG.white); const c = st.led || [.2, .02, .02]; gl.uniform3f(FG.uTint, c[0], c[1], c[2]); gl.drawElements(gl.TRIANGLES, m.ni, gl.UNSIGNED_SHORT, 0); } }
  gl.uniform3f(FG.uTint, 1, 1, 1);
  // vidro por último, transparente
  if (R.vidro) { const m = fGot('m', R.vidro); if (m) { gl.enable(gl.BLEND); gl.depthMask(false); gl.uniform1f(FG.uMode, 2); fBind(m); gl.drawElements(gl.TRIANGLES, m.ni, gl.UNSIGNED_SHORT, 0); gl.depthMask(true); gl.disable(gl.BLEND); } }
}
// projeção x vista (olho em x, y, z; yaw 0 = norte, positivo gira para a esquerda)
function fMat(fovy, asp, yaw, pitch, x, y, z) {
  const f = 1 / Math.tan(fovy / 2), nn = .1, ff = 22; // faixa curta: profundidade precisa nas TVs (16 bits)
  const cp = Math.cos(pitch), sp = Math.sin(pitch), cy = Math.cos(yaw), sy = Math.sin(yaw);
  const fw = [-sy * cp, cy * cp, sp], rt = [cy, sy, 0], up = [rt[1] * fw[2] - rt[2] * fw[1], rt[2] * fw[0] - rt[0] * fw[2], rt[0] * fw[1] - rt[1] * fw[0]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], e = [x, y, z];
  const v = [rt[0], up[0], -fw[0], 0, rt[1], up[1], -fw[1], 0, rt[2], up[2], -fw[2], 0, -dot(rt, e), -dot(up, e), dot(fw, e), 1];
  const p = [f / asp, 0, 0, 0, 0, f, 0, 0, 0, 0, (ff + nn) / (nn - ff), -1, 0, 0, 2 * ff * nn / (nn - ff), 0];
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += p[k * 4 + r] * v[c * 4 + k]; o[c * 4 + r] = s; }
  return { m: o, fw };
}
function fBlocked(x, y, extra) {
  const D = FG.data, R = D.plan.rooms.o;
  if (x < R.x0 + F_PR || x > R.x1 - F_PR || y < R.y0 + F_PR || y > R.y1 - F_PR) return true;
  const ob = D.plan.obst.o.concat(extra || []);
  for (let i = 0; i < ob.length; i++) { const o = ob[i], cx = Math.max(o[0], Math.min(x, o[1])), cy = Math.max(o[2], Math.min(y, o[3])); if ((x - cx) * (x - cx) + (y - cy) * (y - cy) < (F_PR - .05) * (F_PR - .05)) return true; }
  return false;
}
