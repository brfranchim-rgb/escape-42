/* =========================================================
   JOGO NA TV: andar, mirar, agir, dicas, tempo
   ========================================================= */
let tvStarted = false, peers = [], soloView = null;
function elapsed() { return G.stage === 0 ? 0 : (G.finalT || (performance.now() - G.t0) / 1000); }
const fmt = s => String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(Math.floor(s % 60)).padStart(2, '0');
function flashMsg(t, c) { const f = $('#flash'); f.textContent = t; f.style.color = c || '#ece6d6'; f.classList.remove('on'); void f.offsetWidth; f.classList.add('on'); }
function broadcast() {
  const st = { stage: G.stage, time: fmt(elapsed()), aim: G.aim ? G.aim.label : '', ui: UI && UI.ctl ? UI.ctl() : null, done: G.done };
  safeEmit('state', st); if (soloView) soloView(st);
}
function objective() {
  const f = G.f;
  if (G.done) return 'Caso encerrado.';
  if (!f.heard) return 'A secretária eletrônica está piscando.';
  if (!f.login) return 'Entre no computador (a senha é o número do caso).';
  if (!f.mail) return 'Leia o e-mail do informante no computador.';
  if (!f.plate) return 'Consulte a placa do Opala nas fichas do computador.';
  if (!f.corvo) return 'Ligue para o Corvo.';
  if (!f.open) return 'Descubra o segredo do arquivo de aço.';
  return 'Leia as provas de Helena.';
}
function hint() {
  if (G.stage !== 1) return;
  const f = G.f, k = !f.heard ? 'heard' : !f.login ? 'login' : !f.mail ? 'mail' : !f.plate ? 'plate' : !f.corvo ? 'corvo' : !f.open ? 'open' : 'end';
  const n = G.hintN[k] = (G.hintN[k] || 0) + 1;
  const T = {
    heard: ['A luz vermelha piscando na mesa é a secretária eletrônica, ao lado do telefone. Chegue perto e use AGIR.'],
    login: ['O recado do delegado diz que a senha do computador é o número do caso.', 'O número do caso está na ficha no topo do quadro de investigação: 0317.'],
    mail: ['No computador, abra o CORREIO. O e-mail do Corvo ainda não foi lido.'],
    plate: ['O Corvo pediu para consultar a placa do Opala preto. A foto do carro está no quadro.', 'No computador, abra FICHAS e digite a placa sem traço: BZK4471.'],
    corvo: ['O número do Corvo desta semana é 555 seguido dos 4 números da placa do Opala.', 'Disque 555-4471 no telefone da mesa.'],
    open: ['O segredo do arquivo é a hora do encontro de Helena com "P.". A agenda vermelha dela está na mesa.', 'Na agenda, segunda-feira 14: encontro com P. às 23h40. O segredo é 2 3 4 0.'],
    end: ['Abra o envelope na gaveta do arquivo de aço.']
  }[k];
  flashMsg(T[Math.min(n, T.length) - 1], '#f0d98c');
}
function finish() {
  if (G.done) return; G.done = true; G.stage = 2; G.finalT = (performance.now() - G.t0) / 1000;
  audio.ok(); setTimeout(() => { $('#winTime').textContent = fmt(G.finalT); $('#win').classList.remove('hidden'); broadcast(); }, 600);
}
/* ---- o que fazer com cada ponto da sala ---- */
function useSpot(id) {
  if (G.stage !== 1) return;
  audio.click();
  if (id === 'computador') openUI(PC);
  else if (id === 'telefone') openUI(TEL);
  else if (id === 'secretaria') { TEL.autoMsg = true; openUI(TEL); }
  else if (id === 'quadro') { QB.zoom = false; openUI(QB); }
  else if (id === 'arquivo') { if (G.f.open) openUI(DocView('envelope', finish)); else openUI(LOCK); }
  else if (DOCS[id]) openUI(DocView(id));
  else if (id === 'porta') flashMsg('Trancada por fora. Ninguém sai antes de fechar o caso.', '#ece6d6');
  else if (id === 'janela') flashMsg('Lá embaixo, o trânsito do centro. Domingo, 20 de março de 1994.', '#ece6d6');
}
function doAct() {
  if (G.stage === 0) { begin(); return; }
  if (UI) { UI.ok(); return; }
  if (G.aim) useSpot(G.aim.id);
}
function begin() {
  if (G.stage || !FR.ready) return;
  audio.start(); G.stage = 1; G.t0 = performance.now();
  $('#lobby').classList.add('hidden'); flashMsg('Caso 0317. A luz da secretária eletrônica está piscando.', '#f3dfa8'); broadcast();
}

/* ---- comandos do celular ---- */
function handleCmd(d) {
  switch (d.t) {
    case 'start': begin(); break;
    case 'pad': { const c = v => Math.max(-1, Math.min(1, +v || 0)), now = performance.now(); P.mx = c(d.mx); P.mz = c(d.my); V.lx = c(d.lx); V.ly = c(d.ly); P.mT = V.lT = now; break; }
    case 'hint': hint(); break;
    case 'act': doAct(); break;
    case 'ui': uiCmd(String(d.a || '')); break;
    case 'key': if (UI && UI.key) UI.key(String(d.k || '').slice(0, 1) === '⌫' ? '⌫' : String(d.k || '').slice(0, 1)); break;
    case 'text': if (UI && UI.text) UI.text(String(d.v || '').slice(0, 30)); break;
  }
}

/* ---- teclado e mouse (PC / notebook) ---- */
function bindPC() {
  const tv = $('#tv'); let down = null, moved = 0;
  tv.addEventListener('mousedown', e => { if (UI || e.target.closest('button,.panel')) return; down = { x: e.clientX, y: e.clientY }; moved = 0; });
  addEventListener('mousemove', e => { if (!down) return; const dx = e.clientX - down.x, dy = e.clientY - down.y; moved += Math.abs(dx) + Math.abs(dy); V.ty -= dx * .004; V.tp = clampP(V.tp - dy * .004); down = { x: e.clientX, y: e.clientY }; });
  addEventListener('mouseup', () => { if (down && moved < 6 && G.stage === 1 && !UI) doAct(); down = null; });
  // toque na tela do jogo (modo só celular): arrastar olha
  let tch = null;
  tv.addEventListener('touchstart', e => { if (UI || e.target.closest('button,.panel')) return; const t = e.touches[0]; tch = { x: t.clientX, y: t.clientY }; }, { passive: true });
  tv.addEventListener('touchmove', e => { if (!tch) return; const t = e.touches[0]; V.ty -= (t.clientX - tch.x) * .006; V.tp = clampP(V.tp - (t.clientY - tch.y) * .006); tch = { x: t.clientX, y: t.clientY }; }, { passive: true });
  tv.addEventListener('touchend', () => { tch = null; });
  addEventListener('keydown', e => {
    if (!tvStarted) return;
    const k = e.key || ({ 13: 'Enter', 27: 'Escape', 8: 'Backspace', 37: 'ArrowLeft', 38: 'ArrowUp', 39: 'ArrowRight', 40: 'ArrowDown' })[e.keyCode] || String.fromCharCode(e.keyCode || 0);
    if (UI) {
      if (k === 'Escape') UI.back(); else if (k === 'Enter') UI.ok(); else if (k === 'Backspace') UI.key('⌫');
      else if (/^Arrow/.test(k)) UI.nav(k.slice(5).toLowerCase()); else if (k.length === 1 && /[0-9A-Za-z*# \-]/.test(k)) UI.key(k);
      e.preventDefault(); return;
    }
    if (k === 'Enter' || k === 'e' || k === 'E' || k === ' ') { doAct(); e.preventDefault(); return; }
    if (k === 'h' || k === 'H') { hint(); return; }
    if (k === 'p' || k === 'P') { $('#fps').classList.toggle('hidden'); return; }
    V.keys[k.toLowerCase()] = true;
  });
  addEventListener('keyup', e => { V.keys[(e.key || '').toLowerCase()] = false; });
}

/* ---- laço principal (30 quadros iguais na TV) ---- */
let fClock = '', fObj = '', fLast = performance.now(), navT = 0;
function fLoop(t) {
  requestAnimationFrame(fLoop);
  if (FR.cap30) { if (t - FR.lastDraw < 28) return; FR.lastDraw = t - FR.lastDraw > 100 ? t : FR.lastDraw + 1000 / 30; }
  const raw = Math.min(.1, (t - fLast) / 1000); fLast = t;
  FR.dts = FR.dts ? FR.dts + (raw - FR.dts) * .2 : raw; const dt = Math.min(.05, FR.dts);
  if (!FG || !FG.data) return;
  if (t - (FR.loadT || 0) < 2500) { FR.fpsN = 0; FR.fpsT = t; }
  FR.fpsN++; if (t - FR.fpsT > 2000) { const fps = FR.fpsN * 1000 / (t - FR.fpsT); FR.fpsN = 0; FR.fpsT = t; $('#fps').textContent = Math.round(fps) + ' fps · ' + Math.round(FR.scale * 100) + '%';
    if (!FR.cap30) { if (fps < 45) { if (FR.scale > .7) { FR.scale -= .15; FG.resize(); } else FR.cap30 = true; } }
    else if (fps < 27 && FR.scale > .6) { FR.scale -= .1; FG.resize(); } }
  const K = V.keys;
  if (t - V.lT > 500) V.lx = V.ly = 0;
  if (t - P.mT > 500) P.mx = P.mz = 0;
  if (UI) {
    // com uma tela aberta, o joystick esquerdo navega (com repetição) e nada anda
    const ax = Math.abs(P.mx) > Math.abs(P.mz) ? P.mx : 0, az = ax ? 0 : P.mz;
    if ((Math.abs(ax) > .6 || Math.abs(az) > .6) && t > navT) { UI.nav(ax > .6 ? 'right' : ax < -.6 ? 'left' : az > .6 ? 'up' : 'down'); navT = t + 330; }
    if (Math.abs(ax) < .3 && Math.abs(az) < .3) navT = 0;
  } else {
    const sp = 1.6 * dt;
    if (K.arrowleft) V.ty += sp; if (K.arrowright) V.ty -= sp;
    if (K.arrowup) V.tp = clampP(V.tp + sp); if (K.arrowdown) V.tp = clampP(V.tp - sp);
    const ls = Math.min(1, dt * 14); V.lxs += (V.lx - V.lxs) * ls; V.lys += (V.ly - V.lys) * ls;
    if (Math.abs(V.lxs) > .005 || Math.abs(V.lys) > .005) { const curve = v => (v < 0 ? -1 : 1) * Math.pow(Math.abs(v), 1.6); V.ty -= curve(V.lxs) * 3.0 * dt; V.tp = clampP(V.tp + curve(V.lys) * 1.8 * dt); V.yaw = V.ty; V.pitch = V.tp; }
  }
  V.yaw += (V.ty - V.yaw) * Math.min(1, dt * 12); V.pitch += (V.tp - V.pitch) * Math.min(1, dt * 12);
  let ix = (K.d ? 1 : 0) - (K.a ? 1 : 0) + P.mx, iz = (K.w ? 1 : 0) - (K.s ? 1 : 0) + P.mz;
  const il = Math.hypot(ix, iz); if (il > 1) { ix /= il; iz /= il; }
  if (G.stage !== 1 || UI || !FR.ready) ix = iz = 0;
  const sy = Math.sin(V.yaw), cy = Math.cos(V.yaw);
  const tx = (ix * cy - iz * sy) * F_SPEED, ty = (ix * sy + iz * cy) * F_SPEED, acc = Math.min(1, dt * ((ix || iz) ? 8 : 10));
  FR.vx += (tx - FR.vx) * acc; FR.vy += (ty - FR.vy) * acc;
  const extra = G.dyn.gaveta > .05 ? [[-1.87, -1.87 + .44 * G.dyn.gaveta, -.76, -.32]] : null; // gaveta aberta também bloqueia
  const nx = FR.x + FR.vx * dt; if (!fBlocked(nx, FR.y, extra)) FR.x = nx; else FR.vx = 0;
  const ny = FR.y + FR.vy * dt; if (!fBlocked(FR.x, ny, extra)) FR.y = ny; else FR.vy = 0;
  // gaveta deslizando
  Object.keys(G.dynTo).forEach(k => { const d = G.dynTo[k] - G.dyn[k]; if (Math.abs(d) > .001) G.dyn[k] += d * Math.min(1, dt * 3.2); });
  if (FG.fadeTo > FG.fade) FG.fade = Math.min(1, FG.fade + dt * 5); else if (FG.fadeTo < FG.fade) FG.fade = Math.max(0, FG.fade - dt * 2.5);
  // mira: o ponto de interação mais alinhado com o olhar, ao alcance
  const T = FG.data.plan.targets, eye = FG.data.eye || 1.6, fwx = -sy * Math.cos(V.pitch), fwy = cy * Math.cos(V.pitch), fwz = Math.sin(V.pitch);
  let best = null, bd = 1e9;
  if (!UI && G.stage === 1) Object.keys(T).forEach(id => {
    const p = T[id], dx = p[0] - FR.x, dy = p[1] - FR.y, dz = p[2] - eye, dist = Math.hypot(dx, dy, dz);
    const big = id === 'quadro' ? 1.1 : id === 'porta' || id === 'janela' || id === 'mapa' ? .45 : id === 'arquivo' ? .3 : .16;
    if (dist > (id === 'quadro' ? 3.2 : 2.2)) return;
    const a = Math.acos(Math.max(-1, Math.min(1, (dx * fwx + dy * fwy + dz * fwz) / dist))), lim = Math.max(7 * D2R, Math.atan(big / dist));
    if (a < lim && a / lim < bd) { bd = a / lim; best = id; }
  });
  const label = best ? SPOTS[best] : '';
  if (label !== FR.aimLabel) { FR.aimLabel = label; G.aim = best ? { id: best, label } : null; $('#aim').textContent = label ? label + ' · AGIR' : ''; broadcast(); }
  // desenha
  const gl = FG.gl;
  gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  if (FR.ready) {
    const M = fMat(70 * D2R, FG.cvs.width / FG.cvs.height, V.yaw, V.pitch, FR.x, FR.y, eye);
    gl.uniform3f(FG.uCam, FR.x, FR.y, eye); gl.uniform3f(FG.uDir, M.fw[0], M.fw[1], M.fw[2]);
    gl.uniform1f(FG.uExp, FG.data.exp || .47); gl.uniform1f(FG.uFade, FG.fade);
    const blink = !G.f.heard && G.stage === 1 ? (Math.floor(t / 600) % 2 ? 1 : .08) : .08;
    fDraw(M.m, { dyn: G.dyn, led: [1.6 * blink + .1, .12 * blink + .02, .05], screenB: .95 });
  }
  const ck = G.stage ? fmt(elapsed()) : fClock; if (ck !== fClock) { fClock = ck; $('#clock').textContent = ck; }
  const ob = G.stage ? objective() : 'Conectando…'; if (ob !== fObj) { fObj = ob; $('#obj').textContent = ob; }
}

/* ---- iniciar na TV (com QR) ou só no celular ---- */
function startTV() {
  if (tvStarted) return; tvStarted = true;
  $('#home').classList.add('hidden'); $('#tv').classList.remove('hidden');
  $('#start').disabled = true; $('#start').textContent = 'Carregando a sala…';
  initFree(() => { drawMonitor(); $('#start').disabled = false; $('#start').textContent = 'Começar'; if (G.autoBegin) begin(); });
  fGet(SCENE + 'quadro.json', 'json').then(b => { BOARD = b; }, () => {});
  bindPC(); $('#again').onclick = () => location.reload(); $('#start').onclick = () => begin();
  requestAnimationFrame(fLoop);
  if (G.solo) { dispatchEvent(new Event('resize')); return; }
  const code = Array.from({ length: 4 }, () => 'ABCDEFGHJKLMNPQRSTUVWXYZ'[Math.floor(Math.random() * 24)]).join('');
  G.code = code; $('#codeBig').textContent = code; $('#codeMini').textContent = 'Sala ' + code;
  try { new QRCode($('#qr'), { text: BASE() + '#sala-' + code, width: 180, height: 180, colorDark: '#0b0b09', colorLight: '#ece6d6' }); } catch (e) {}
  connect(code).then(r => {
    if (!r) { $('#roomNote').textContent = 'Não consegui abrir a sala. Verifique a internet da TV e recarregue a página.'; return; }
    $('#roomNote').textContent = r.local ? 'Sem internet para a sala: modo teste só neste computador.' : 'Sala aberta. Escaneie o QR com a câmera do celular.';
    r.on('cmd', d => handleCmd(d || {}));
    r.onPeers(list => { peers = (list || []).map(p => ({ state: (p && p.state) || {} })).filter(p => p.state.role === 'player'); renderPlayers(); });
    try { r.presence({ role: 'tv' }); } catch (e) {}
  });
  renderPlayers(); setInterval(broadcast, 1000);
}
function renderPlayers() {
  const e = $('#players'); e.textContent = '';
  if (!peers.length) { const s = el('span', '', 'Nenhum celular ainda'); s.style.opacity = .6; e.append(s); return; }
  peers.forEach((p, i) => e.append(el('span', '', (p.state.name || 'Jogador ' + (i + 1)).slice(0, 20))));
}
function startSolo() {
  if (tvStarted) return;
  document.body.classList.add('solo'); G.solo = true; G.autoBegin = true;
  $('#lobby .box').innerHTML = '<h1>Caso 0317</h1><p>Carregando a sala…</p>';
  startTV();
  $('#ctl').classList.remove('hidden'); soloView = mountCtl($('#ctl'), d => handleCmd(d || {}), '', true); soloView({ stage: 0, solo: true });
  try { const de = document.documentElement, rq = de.requestFullscreen || de.webkitRequestFullscreen; const p = rq && rq.call(de); if (p && p.catch) p.catch(() => {}); } catch (e) {}
}
window.__e42d = { G, FR, V, P, begin: () => begin(), use: id => useSpot(id), ui: a => uiCmd(a), key: k => UI && UI.key(k), text: v => UI && UI.text(v), hint: () => hint() }; // para testes e depuração
