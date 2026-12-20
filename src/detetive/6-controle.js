/* =========================================================
   CELULAR (controle): dois joysticks flutuantes; quando uma tela abre na TV,
   o celular vira o teclado dela (computador, telefone, segredo) ou setas (papéis, quadro).
   ========================================================= */
function startCtl(code) {
  $('#home').classList.add('hidden'); $('#ctl').classList.remove('hidden');
  const view = mountCtl($('#ctl'), d => safeEmit('cmd', d), code);
  view({ stage: 0 });
  connect(code).then(r => {
    if (!r) { view({ stage: 0, lost: true }); return; }
    const name = (() => { try { return localStorage.getItem('e42name') || ''; } catch (e) { return ''; } })();
    try { r.presence({ role: 'player', name }); } catch (e) {}
    r.on('state', d => d && typeof d === 'object' && view(d));
  });
}
function mountCtl(host, send, code, solo) {
  host.textContent = '';
  const buzz = ms => { try { navigator.vibrate && navigator.vibrate(ms || 25); } catch (e) {} };
  const top = el('div', 'c-top'); const tl = el('span'); tl.append('Sala ', el('b', '', code)); const tr = el('span'); top.append(tl, tr);
  const wrap = el('div'); wrap.style.cssText = 'display:flex;flex-direction:column;gap:12px;flex:1;min-height:0'; host.append(top, wrap);
  let key = '', msgEl = null, dispEl = null, ttlEl = null;
  const myName = () => { try { return localStorage.getItem('e42name') || ''; } catch (e) { return ''; } };
  const aimText = st => st.aim ? 'Mirando: ' + st.aim : 'Esquerdo anda · direito olha';
  const inp = { mx: 0, my: 0, lx: 0, ly: 0 }; let dirty = false, lastTx = 0, padTimer = null;
  const active = () => inp.mx || inp.my || inp.lx || inp.ly;
  function padTick() { const now = performance.now(); if (dirty || (active() && now - lastTx > 150)) { dirty = false; lastTx = now; send({ t: 'pad', mx: +inp.mx.toFixed(2), my: +inp.my.toFixed(2), lx: +inp.lx.toFixed(2), ly: +inp.ly.toFixed(2) }); } }
  const rotated = () => host.classList.contains('rot90');
  const toUI = (dx, dy) => rotated() ? { x: dy, y: -dx } : { x: dx, y: dy };
  function fitRotation() {
    const on = !solo && host.classList.contains('gp-on') && innerHeight > innerWidth;
    host.classList.toggle('rot90', on); host.style.width = on ? innerHeight + 'px' : ''; host.style.height = on ? innerWidth + 'px' : '';
  }
  addEventListener('resize', fitRotation); addEventListener('orientationchange', () => setTimeout(fitRotation, 200));
  function stick(label, kx, ky) {
    const zone = el('div', 'zone'), ring = el('div', 'ring'), knob = el('div', 'knob');
    ring.append(knob); zone.append(ring, el('span', 'zl', label));
    const home = () => { ring.style.left = '50%'; ring.style.top = '50%'; }; home();
    let id = null, c0 = null; const R = 50, DEAD = .1;
    const local = e => { const r = zone.getBoundingClientRect(); const p = toUI(e.clientX - (r.left + r.width / 2), e.clientY - (r.top + r.height / 2)); return { x: p.x + zone.offsetWidth / 2, y: p.y + zone.offsetHeight / 2 }; };
    const set = e => {
      const p = local(e); let dx = p.x - c0.x, dy = p.y - c0.y; const l = Math.hypot(dx, dy);
      if (l > R) { c0.x += dx - dx * R / l; c0.y += dy - dy * R / l; dx *= R / l; dy *= R / l; ring.style.left = c0.x + 'px'; ring.style.top = c0.y + 'px'; }
      knob.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
      const m = Math.min(1, Math.hypot(dx, dy) / R), k = m < DEAD ? 0 : (m - DEAD) / (1 - DEAD) / (m || 1);
      inp[kx] = dx / R * k; inp[ky] = -dy / R * k; dirty = true;
    };
    zone.addEventListener('pointerdown', e => { if (id !== null) return; e.preventDefault(); try { zone.setPointerCapture(e.pointerId); } catch (_) {} id = e.pointerId; c0 = local(e); ring.style.left = c0.x + 'px'; ring.style.top = c0.y + 'px'; ring.classList.add('on'); set(e); });
    zone.addEventListener('pointermove', e => { if (e.pointerId === id) { e.preventDefault(); set(e); } });
    const end = e => { if (e.pointerId !== id) return; id = null; inp[kx] = inp[ky] = 0; dirty = true; knob.style.transform = ''; ring.classList.remove('on'); home(); };
    zone.addEventListener('pointerup', end); zone.addEventListener('pointercancel', end);
    return zone;
  }
  function fullscreen() {
    const lock = () => { try { const p = screen.orientation && screen.orientation.lock('landscape'); if (p && p.catch) p.catch(() => {}); } catch (e) {} };
    try { const de = document.documentElement, rq = de.requestFullscreen || de.webkitRequestFullscreen; const p = rq && rq.call(de); if (p && p.then) p.then(lock, () => {}); else lock(); } catch (e) {}
  }
  const B = (txt, cls, fn, ms) => { const b = el('button', cls || '', txt); b.onclick = () => { buzz(ms || 15); fn(); }; return b; };
  const ui = a => send({ t: 'ui', a });
  function dpad() {
    const g = el('div', 'dpad'), sp = () => el('span');
    g.append(sp(), B('▲', '', () => ui('up')), sp(), B('◀', '', () => ui('left')), B('OK', 'main', () => ui('ok'), 30), B('▶', '', () => ui('right')), sp(), B('▼', '', () => ui('down')), sp());
    return g;
  }
  function keypad(list, fn) { const k = el('div', 'keys'); list.forEach(x => k.append(B(x, x === 'OK' ? 'main' : '', () => fn(x), 20))); return k; }
  function renderUI(st) {
    const u = st.ui, box = el('div', 'uic'), ca = el('div', 'ca'), cb = el('div', 'cb'); ttlEl = el('div', 'ttl', u.title || ''); ca.append(ttlEl);
    const wide = (...bs) => { const w = el('div', 'wide'); bs.forEach(b => w.append(b)); return w; };
    if (u.kind === 'pc') {
      if (u.input) {
        const row = el('div', 'txtrow'), i = el('input'); i.placeholder = u.ph || ''; i.autocapitalize = 'characters'; i.autocomplete = 'off'; i.spellcheck = false; i.maxLength = 24;
        const go = () => { if (!i.value.trim()) return; send({ t: 'text', v: i.value.trim() }); i.value = ''; i.blur(); buzz(25); };
        i.onkeydown = e => { if (e.key === 'Enter') { go(); e.preventDefault(); } };
        row.append(i, B('Enviar', 'main', go)); ca.append(row);
      }
      ca.append(wide(B('Voltar', '', () => ui('back')), B('Sair do PC', '', () => ui('close'))));
      cb.append(dpad());
    } else if (u.kind === 'tel' || u.kind === 'lock') {
      dispEl = el('div', 'disp2', u.disp || ' '); ca.append(dispEl);
      if (u.kind === 'tel') {
        cb.append(keypad(['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#'], k => send({ t: 'key', k })));
        ca.append(wide(B('Secretária', '', () => send({ t: 'key', k: '#' })), B('Desligar', '', () => send({ t: 'key', k: '*' }))), wide(B('Sair do telefone', '', () => ui('close'))), el('div', 'note-s', 'Ligações locais: 555 + 4 números. # ouve a secretária, * desliga.'));
      } else {
        cb.append(keypad(['1', '2', '3', '4', '5', '6', '7', '8', '9', '⌫', '0', 'OK'], k => k === 'OK' ? ui('ok') : send({ t: 'key', k })));
        ca.append(wide(B('Sair', '', () => ui('close'))), el('div', 'note-s', 'Digite os 4 números e toque em OK.'));
      }
    } else {
      cb.append(dpad()); ca.append(wide(B('Voltar', '', () => ui('back')), B('Fechar', '', () => ui('close'))), el('div', 'note-s', u.kind === 'quadro' ? 'Setas escolhem a pista, OK aproxima.' : 'Setas viram a página.'));
    }
    box.append(ca, cb); wrap.append(box);
  }
  function render(st) {
    wrap.textContent = ''; msgEl = dispEl = ttlEl = null;
    const play = st.stage === 1 && !st.ui;
    host.classList.toggle('gp-on', play); fitRotation();
    clearInterval(padTimer); inp.mx = inp.my = inp.lx = inp.ly = 0;
    if (play) padTimer = setInterval(padTick, 50);
    if (!st.stage) {
      const msg = el('div', 'c-msg'); wrap.append(msg);
      if (solo) { msg.textContent = 'Carregando a sala…'; return; }
      msg.textContent = st.lost ? 'Não consegui conectar à sala. Confira a internet e recarregue a página.' : 'Você está na sala. Deite o celular para jogar. Quando todos entrarem, comecem.';
      const nm = el('input'); nm.placeholder = 'Seu nome'; nm.maxLength = 16; nm.value = myName(); nm.setAttribute('aria-label', 'Seu nome');
      nm.onchange = () => { try { localStorage.setItem('e42name', nm.value); } catch (e) {} try { rm && rm.presence({ role: 'player', name: nm.value }); } catch (e) {} };
      wrap.append(nm, B('Iniciar partida', 'main', () => { fullscreen(); send({ t: 'start' }); }), B('Tela cheia', '', fullscreen)); return;
    }
    if (st.stage === 2) { wrap.append(el('div', 'c-msg', 'Caso resolvido em ' + st.time + '.')); return; }
    if (st.ui) { renderUI(st); return; }
    const msg = el('div', 'gp-msg', aimText(st)); msgEl = msg; wrap.append(msg);
    const gp = el('div', 'gp'), mid = el('div', 'mid');
    mid.append(B('AGIR', 'act', () => send({ t: 'act' }), 30), B('Dica', '', () => send({ t: 'hint' })));
    gp.append(stick('ANDAR', 'mx', 'my'), mid, stick('OLHAR', 'lx', 'ly'));
    wrap.append(gp);
  }
  return function view(st) {
    tr.textContent = st.time || '';
    const u = st.ui, k = (st.stage || 0) + '|' + (st.lost ? 1 : 0) + '|' + (u ? u.kind + (u.input ? 'i' : '') : '');
    if (k === key) {
      if (msgEl) msgEl.textContent = aimText(st);
      if (u && ttlEl) ttlEl.textContent = u.title || '';
      if (u && dispEl) dispEl.textContent = u.disp || ' ';
      return;
    }
    key = k; render(st);
  };
}

/* ---------------- rotas ---------------- */
function route() {
  const h = location.hash.slice(1);
  if (h === 'tv') startTV(); else if (h === 'solo') startSolo(); else if (/^sala-[A-Z]{4}$/.test(h)) startCtl(h.slice(5));
}
$('#goTV').onclick = () => { location.hash = 'tv'; };
$('#goSolo').onclick = () => { location.hash = 'solo'; };
addEventListener('hashchange', route);
route();
