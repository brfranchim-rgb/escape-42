/* =========================================================
   TELAS DE INTERAÇÃO NA TV (computador, telefone, papéis, quadro, cadeado)
   Desenhadas num palco de 1280 x 720 escalado para a tela. Cada tela responde a:
   nav(dir), ok(), back(), key(k), text(v) e diz ao celular que controles mostrar (ctl()).
   ========================================================= */
const G = { stage: 0, t0: 0, finalT: 0, f: {}, hintN: {}, aim: null, ui: null, solo: false, code: '', dyn: { gaveta: 0 }, dynTo: { gaveta: 0 }, done: false };
let UI = null; // tela aberta
const stage = () => $('#uiStage');
function fitStage() { const s = Math.min(TW() / 1280, TH() / 720); const st = stage(); if (st) { st.style.webkitTransform = st.style.transform = 'scale(' + s + ')'; } }
addEventListener('resize', fitStage);
function openUI(mod) {
  if (UI && UI.leave) UI.leave();
  UI = mod; V.keys = {}; $('#ui').classList.remove('hidden'); $('#cross').classList.add('hidden'); $('#aim').textContent = '';
  stage().innerHTML = ''; fitStage(); mod.enter(stage()); broadcast();
}
function closeUI() {
  if (!UI) return; const m = UI; UI = null; if (m.leave) m.leave();
  $('#ui').classList.add('hidden'); $('#cross').classList.remove('hidden'); stage().innerHTML = ''; $('#sub').innerHTML = '';
  FR.aimLabel = null; broadcast(); if (m.after) m.after();
}
function uiCmd(a) { if (!UI) return; if (a === 'close') { audio.click(); closeUI(); return; } if (a === 'ok') UI.ok(); else if (a === 'back') UI.back(); else UI.nav(a); }
const xBtn = () => { const b = el('button', 'ui-x', 'Fechar ✕'); b.onclick = () => closeUI(); return b; };
const foot = html => { const f = el('div', 'ui-foot'); f.innerHTML = html; return f; };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

/* ---------------------------------------------------------------- computador (SIP 2.0) */
const PC = {
  st: 'login', input: '', msg: '', sel: 0, mail: null, ficha: '', read: {},
  icons: [['mail', 'Correio'], ['fic', 'Fichas'], ['nota', 'Anotações'], ['lixo', 'Lixeira'], ['sair', 'Desligar']],
  kind: 'pc',
  enter(host) {
    const crt = el('div', 'crt'); this.scr = el('div', 'scr'); crt.append(this.scr, el('div', 'brand', 'POLITEC 486'), el('div', 'pwr'));
    host.append(crt, xBtn(), foot('Setas escolhem · <b>Enter</b> abre · <b>Esc</b> volta · digite no teclado ou no celular'));
    this.draw(); audio.pcOn();
  },
  leave() { drawMonitor(); },
  ctl() { return { kind: 'pc', title: 'Computador · ' + ({ login: 'senha', desk: 'área de trabalho', mail: 'correio', mailview: 'e-mail', fichas: 'fichas', notas: 'anotações', lixo: 'lixeira' })[this.st], input: this.st === 'login' || this.st === 'fichas', ph: this.st === 'login' ? 'Senha' : 'Nome ou placa' }; },
  draw() {
    const s = this.scr; if (!s) return; s.innerHTML = '';
    const win = (title, x, y, w, h) => { const d = el('div', 'win'); d.style.cssText = 'left:' + x + 'px;top:' + y + 'px;width:' + w + 'px;' + (h ? 'height:' + h + 'px' : ''); const tb = el('div', 'tb'); tb.append(el('span', '', title), el('span', '', '[×]')); const bd = el('div', 'bd'); d.append(tb, bd); s.append(d); return bd; };
    const field = (v, secret) => { const f = el('div'); f.style.cssText = 'background:#fff;color:#000;border:2px solid;border-color:#444 #fff #fff #444;padding:4px 8px;font-size:26px;min-height:38px'; f.append(secret ? '*'.repeat(v.length) : v); const c = el('span', 'blink', '_'); f.append(c); return f; };
    if (this.st === 'login') {
      const bd = win('SIP 2.0 · Sistema de Informações Policiais', 150, 140, 500);
      bd.append(el('div', '', 'Polícia Civil do Estado de São Paulo'), el('div', '', '42º Distrito Policial'), el('br'));
      bd.append(el('div', '', 'Usuário:  DET.PLANTONISTA'), el('div', '', 'Senha:'), field(this.input, true));
      const m = el('div', '', this.msg || 'Digite a senha e tecle ENTER.'); m.style.cssText = 'margin-top:10px;color:' + (this.msg ? '#a00' : '#333'); bd.append(m);
      return;
    }
    const ic = el('div', 'icons');
    this.icons.forEach((it, i) => { const d = el('div', 'ico ' + it[0]); d.append(el('i'), it[1] + (it[0] === 'mail' && !this.read.corvo ? ' (1)' : '')); if (this.st === 'desk' && i === this.sel) d.className += ' foc'; d.onclick = () => { this.sel = i; this.ok(); }; ic.append(d); });
    s.append(ic);
    const tb = el('div', 'taskbar', 'SIP 2.0   |   DET.PLANTONISTA   |   ' + new Date(1994, 2, 20, 14, 20 + Math.floor(elapsed() / 60)).toTimeString().slice(0, 5)); s.append(tb);
    if (this.st === 'mail') {
      const bd = win('Correio · Caixa de entrada', 60, 40, 680, 420); const l = el('div', 'lst');
      H.mails.forEach((m, i) => { const d = el('div', (i === this.sel ? 'sel ' : '') + (this.read[m.id] ? '' : 'new')); d.textContent = (this.read[m.id] ? '   ' : ' * ') + m.date.slice(0, 8) + '  ' + (m.from + '                    ').slice(0, 24) + m.subj; d.onclick = () => { this.sel = i; this.ok(); }; l.append(d); });
      bd.append(l, el('div', '', ' '), el('div', '', '* = não lido      ENTER abre · ESC volta'));
    } else if (this.st === 'mailview') {
      const m = this.mail, bd = win('Correio · ' + m.subj, 40, 24, 720, 450);
      bd.append(el('div', '', 'De: ' + m.from), el('div', '', 'Data: ' + m.date), el('div', '', 'Assunto: ' + m.subj), el('hr'), el('div', 'mailtxt', m.text));
    } else if (this.st === 'fichas') {
      const bd = win('Fichas · consulta de pessoas e veículos', 40, 24, 720, 450);
      bd.append(el('div', '', 'Nome ou placa (sem traço):'), field(this.input, false), el('br'), el('div', 'ficha', this.ficha || 'Digite e tecle ENTER.'));
    } else if (this.st === 'notas') {
      const bd = win('Anotações', 120, 40, 560, 420); bd.append(el('div', 'mailtxt', H.notas));
    } else if (this.st === 'lixo') {
      const bd = win('Lixeira', 120, 40, 560, 420); bd.append(el('div', 'mailtxt', H.lixo));
    }
  },
  nav(dir) {
    if (this.st === 'desk') { const n = this.icons.length; if (dir === 'right' || dir === 'down') this.sel = (this.sel + (dir === 'down' ? 4 : 1)) % n; else this.sel = (this.sel - (dir === 'up' ? 4 : 1) + n * 4) % n; audio.tick(); }
    else if (this.st === 'mail') { const n = H.mails.length; this.sel = (this.sel + (dir === 'down' || dir === 'right' ? 1 : n - 1)) % n; audio.tick(); }
    this.draw(); drawMonitor();
  },
  ok() {
    audio.click();
    if (this.st === 'login') {
      if (this.input === H.pcPass) { this.st = 'desk'; this.sel = 0; this.input = ''; this.msg = ''; G.f.login = 1; audio.ok(); flashMsg('Acesso liberado', '#9fd18a'); }
      else { this.msg = this.input ? 'Senha incorreta.' : ''; this.input = ''; if (this.msg) audio.bad(); }
    } else if (this.st === 'desk') {
      const k = this.icons[this.sel][0];
      if (k === 'mail') { this.st = 'mail'; this.sel = 0; } else if (k === 'fic') { this.st = 'fichas'; this.input = ''; this.ficha = ''; }
      else if (k === 'nota') this.st = 'notas'; else if (k === 'lixo') this.st = 'lixo'; else { closeUI(); return; }
    } else if (this.st === 'mail') { this.mail = H.mails[this.sel]; this.read[this.mail.id] = 1; if (this.mail.id === 'corvo') G.f.mail = 1; this.st = 'mailview'; }
    else if (this.st === 'fichas') {
      const q = this.input.trim().toUpperCase().replace(/\s+/g, ' '); if (!q) return;
      const f = H.fichas.find(x => x.keys.indexOf(q) >= 0 || x.keys.indexOf(q.replace(/-/g, '')) >= 0);
      this.ficha = f ? f.text : 'NENHUM REGISTRO PARA "' + q + '".'; if (f && f.keys[0] === 'BZK4471') { G.f.plate = 1; }
      if (!f) audio.bad();
    } else if (this.st === 'mailview') this.st = 'mail';
    this.draw(); drawMonitor(); broadcast();
  },
  back() {
    audio.tick();
    if (this.st === 'login' || this.st === 'desk') { closeUI(); return; }
    if (this.st === 'fichas' && this.input) { this.input = ''; }
    else this.st = this.st === 'mailview' ? 'mail' : 'desk';
    this.draw(); drawMonitor(); broadcast();
  },
  key(k) {
    if (this.st !== 'login' && this.st !== 'fichas') return;
    if (k === '⌫') this.input = this.input.slice(0, -1); else if (this.input.length < 24) this.input += k.toUpperCase();
    audio.tick(); this.msg = ''; this.draw(); drawMonitor();
  },
  text(v) { if (this.st !== 'login' && this.st !== 'fichas') return; this.input = String(v).toUpperCase().slice(0, 24); this.ok(); }
};

/* imagem da tela do monitor na sala 3D (canvas 512 x 512 esticado na tela 4:3) */
const monCv = document.createElement('canvas'); monCv.width = monCv.height = 512;
function drawMonitor() {
  if (!FG || !FG.gl) return;
  const g = monCv.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#0f6b6b'; g.fillRect(0, 0, 512, 512);
  const grad = g.createRadialGradient(256, 256, 60, 256, 256, 380); grad.addColorStop(0, 'rgba(255,255,255,.08)'); grad.addColorStop(1, 'rgba(0,0,0,.35)'); g.fillStyle = grad; g.fillRect(0, 0, 512, 512);
  const win = (x, y, w, h, title) => { g.fillStyle = '#c3c3c3'; g.fillRect(x, y, w, h); g.fillStyle = '#000080'; g.fillRect(x + 3, y + 3, w - 6, 30); g.fillStyle = '#fff'; g.font = 'bold 22px monospace'; g.fillText(title, x + 10, y + 26); };
  if (PC.st === 'login') {
    win(56, 150, 400, 200, 'SIP 2.0'); g.fillStyle = '#111'; g.font = '22px monospace'; g.fillText('42º Distrito Policial', 76, 214); g.fillText('Senha:', 76, 262);
    g.fillStyle = '#fff'; g.fillRect(170, 240, 260, 34); g.fillStyle = '#000'; g.fillText('*'.repeat(PC.input.length) + '_', 178, 264);
  } else {
    PC.icons.forEach((it, i) => { const x = 30 + (i % 4) * 118, y = 40 + Math.floor(i / 4) * 130; g.fillStyle = '#c3c3c3'; g.fillRect(x + 28, y, 60, 50); g.fillStyle = it[0] === 'mail' ? '#e9e9e9' : it[0] === 'fic' ? '#a03030' : '#000080'; g.fillRect(x + 36, y + 8, 44, 34); g.fillStyle = '#fff'; g.font = '20px monospace'; g.fillText(it[1], x + 14, y + 80); });
    if (PC.st !== 'desk') { win(40, 170, 432, 280, PC.st === 'fichas' ? 'Fichas' : PC.st === 'notas' ? 'Anotações' : PC.st === 'lixo' ? 'Lixeira' : 'Correio'); g.fillStyle = '#222'; for (let k = 0; k < 7; k++) g.fillRect(60, 225 + k * 30, 180 + ((k * 73) % 190), 12); }
    g.fillStyle = '#c3c3c3'; g.fillRect(0, 484, 512, 28);
  }
  fScreen(monCv);
}

/* ---------------------------------------------------------------- telefone e secretária eletrônica */
const TEL = {
  kind: 'tel', num: '', state: 'idle', who: '', tr: '', timer: null, last: '',
  enter(host) {
    const ph = el('div', 'phone'); ph.append(el('div', 'hs')); this.lcd = el('div', 'lcd'); ph.append(this.lcd);
    const keys = el('div', 'keys'); this.keyEls = {};
    ['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#'].forEach(k => { const b = el('div', 'pk', k); b.onclick = () => this.key(k); keys.append(b); this.keyEls[k] = b; });
    ph.append(keys);
    const info = el('div', 'callinfo'); this.h = el('h2', '', 'Telefone'); this.stEl = el('div', 'st'); this.trEl = el('div', 'tr');
    const ops = el('div', 'ops'); ops.innerHTML = '<b>0–9</b> discam · <b>#</b> secretária eletrônica · <b>*</b> desliga · <b>Esc</b> sai';
    info.append(this.h, this.stEl, this.trEl, ops);
    host.append(ph, info, xBtn(), foot('Disque com o teclado do celular (ou do computador). Ligações locais: 555 + 4 números.'));
    if (this.autoMsg) { this.autoMsg = false; setTimeout(() => this.machine(), 300); } else this.idle();
  },
  leave() { this.hang(true); },
  ctl() { return { kind: 'tel', title: this.state === 'talk' ? 'Em ligação · ' + this.who : 'Telefone', disp: this.num || '' }; },
  show() { if (!this.lcd) return; this.lcd.textContent = this.num ? this.fmt(this.num) : (this.state === 'machine' ? 'SECRETÁRIA' : 'DISQUE'); this.h.textContent = this.who || 'Telefone'; this.stEl.textContent = this.stTxt || ''; this.trEl.textContent = this.tr || ''; },
  fmt(n) { return n.length > 3 ? n.slice(0, 3) + '-' + n.slice(3) : n; },
  idle() { clearTimeout(this.timer); this.state = 'idle'; this.num = ''; this.who = ''; this.tr = ''; this.stTxt = 'Linha livre. Disque o número.'; audio.dial(); this.show(); broadcast(); },
  hang(silent) { clearTimeout(this.timer); clearInterval(this.typer); voice.stop(); audio.stopLoop(); if (!silent) audio.hang(); $('#sub').innerHTML = ''; this.state = 'idle'; },
  press(k) { const b = this.keyEls && this.keyEls[k]; if (b) { b.className = 'pk on'; setTimeout(() => { b.className = 'pk'; }, 140); } },
  key(k) {
    this.press(k);
    if (k === '*' || k === '⌫') { if (k === '⌫' && this.state === 'idle' && this.num) { this.num = this.num.slice(0, -1); this.show(); return; } this.hang(); this.idle(); return; }
    if (k === '#') { this.hang(true); this.machine(); return; }
    if (this.state !== 'idle') return;
    audio.key(k); this.num += k; this.show();
    const n = this.num; if ((n[0] === '1' && n.length === 3) || n.length === 7) { clearTimeout(this.timer); this.timer = setTimeout(() => this.call(n), 600); }
    broadcast();
  },
  text(v) { String(v).replace(/\D/g, '').split('').forEach(k => this.key(k)); },
  call(n) {
    this.state = 'ring'; this.last = n; const c = H.phones[n];
    this.who = this.fmt(n); this.stTxt = 'Chamando…'; this.tr = ''; this.show(); broadcast();
    if (!c) { if (n.length === 7 && n.slice(0, 3) === '555') audio.ringBack(6, () => { this.stTxt = 'Ninguém atende.'; this.show(); this.timer = setTimeout(() => this.idle(), 1500); }); else audio.invalid(() => { this.stTxt = 'O número discado não existe.'; this.tr = ''; this.show(); this.timer = setTimeout(() => this.idle(), 1800); }); return; }
    audio.ringBack(c.rings, () => this.talk(c.who, c.text, () => { if (c.flag) G.f[c.flag] = 1; this.stTxt = 'Ligação encerrada.'; this.show(); audio.hang(); broadcast(); this.timer = setTimeout(() => { if (UI === this) this.idle(); }, 2500); }));
  },
  talk(who, text, done) {
    this.state = 'talk'; this.who = who; this.stTxt = 'Em ligação'; this.tr = ''; this.show(); broadcast();
    voice.say(text, { rate: 1.04 });
    // legenda: o texto vai aparecendo enquanto a pessoa fala
    let i = 0; const words = text.split(' '); clearInterval(this.typer);
    const per = Math.max(170, Math.min(330, 23000 / words.length));
    this.typer = setInterval(() => {
      i++; this.tr = words.slice(0, i).join(' '); this.show(); $('#sub').innerHTML = '<b>' + esc(who) + ':</b> ' + esc(words.slice(Math.max(0, i - 18), i).join(' '));
      if (i >= words.length) { clearInterval(this.typer); this.timer = setTimeout(() => { $('#sub').innerHTML = ''; done && done(); }, 1800); }
    }, per);
  },
  machine() {
    this.state = 'machine'; this.num = ''; this.who = 'Secretária eletrônica'; this.stTxt = H.secretaria.length + ' mensagem'; this.tr = ''; this.show(); audio.beep(); broadcast();
    const m = H.secretaria[0];
    this.timer = setTimeout(() => {
      this.stTxt = 'Mensagem de ' + m.who + ' · ' + m.at; this.show();
      this.talk(m.who, m.text, () => { G.f.heard = 1; audio.beep(); this.stTxt = 'Fim das mensagens.'; this.who = 'Secretária eletrônica'; this.show(); broadcast(); this.timer = setTimeout(() => { if (UI === this) this.idle(); }, 2500); });
    }, 900);
  },
  nav() {}, ok() { if (this.state === 'idle' && this.num.length >= 3) { clearTimeout(this.timer); this.call(this.num); } }, back() { if (this.state === 'idle' && !this.num) closeUI(); else { this.hang(); this.idle(); } }
};

/* ---------------------------------------------------------------- papéis: pasta, agenda, jornal, lista telefônica, envelope */
function DocView(id, after) {
  const D = DOCS[id];
  return {
    kind: 'doc', pg: 0, after,
    enter(host) { this.host = host; audio.paper(); this.draw(); },
    draw() {
      const host = this.host; host.innerHTML = '';
      const sh = el('div', 'sheet ' + D.cls); sh.innerHTML = D.pages[this.pg]; host.append(sh);
      if (D.pages.length > 1) { sh.append(el('div', 'pgnum', 'página ' + (this.pg + 1) + ' de ' + D.pages.length)); const l = el('div', 'pgnav', '‹'), r = el('div', 'pgnav', '›'); l.style.left = '210px'; r.style.left = '1010px'; l.onclick = () => this.nav('left'); r.onclick = () => this.nav('right'); if (this.pg > 0) host.append(l); if (this.pg < D.pages.length - 1) host.append(r); }
      host.append(xBtn(), foot(D.title + (D.pages.length > 1 ? ' · <b>◀ ▶</b> viram a página' : '') + ' · <b>Esc</b> fecha'));
      if (id === 'agenda' && this.pg === 2) G.f.agenda = 1;
      broadcast();
    },
    ctl() { return { kind: 'doc', title: D.title + (D.pages.length > 1 ? ' · pág. ' + (this.pg + 1) + '/' + D.pages.length : '') }; },
    nav(dir) { const n = this.pg + (dir === 'right' || dir === 'down' ? 1 : -1); if (n < 0 || n >= D.pages.length) return; this.pg = n; audio.paper(); this.draw(); },
    ok() { if (this.pg < D.pages.length - 1) this.nav('right'); else closeUI(); },
    back() { closeUI(); }, key() {}, text() {}
  };
}

/* ---------------------------------------------------------------- quadro de investigação */
let BOARD = null; // itens (quadro.json): retângulo, título e transcrição
const QB = {
  kind: 'quadro', sel: 0, zoom: false,
  enter(host) { this.host = host; audio.paper(); this.draw(); },
  draw() {
    const host = this.host; host.innerHTML = ''; const it = BOARD || [];
    if (!this.zoom) {
      const b = el('div', 'board'); b.style.backgroundImage = 'url(' + SCENE + 'quadro.jpg)';
      it.forEach((x, i) => { const d = el('div', 'it' + (i === this.sel ? ' foc' : '')); const r = x.rect; d.style.cssText = 'left:' + r[0] * 1200 + 'px;top:' + r[1] * 600 + 'px;width:' + (r[2] - r[0]) * 1200 + 'px;height:' + (r[3] - r[1]) * 600 + 'px'; d.onclick = () => { this.sel = i; this.ok(); }; b.append(d); });
      host.append(b, xBtn(), foot('<b>Setas</b> escolhem a pista · <b>Enter</b> aproxima · <b>Esc</b> sai'));
    } else {
      const x = it[this.sel], r = x.rect, z = el('div', 'zoom'), im = el('div', 'img');
      const w = r[2] - r[0], h = r[3] - r[1], sc = Math.min(560 / (w * 2048), 500 / (h * 1024));
      im.style.backgroundImage = 'url(' + SCENE + 'quadro.jpg)'; im.style.backgroundSize = (2048 * sc) + 'px ' + (1024 * sc) + 'px';
      im.style.backgroundPosition = (-r[0] * 2048 * sc + (560 - w * 2048 * sc) / 2) + 'px ' + (-r[1] * 1024 * sc + (500 - h * 1024 * sc) / 2) + 'px';
      const t = el('div', 'txt'); t.append(el('h3', '', x.title), el('div', '', x.text)); z.append(im, t);
      host.append(z, xBtn(), foot('<b>◀ ▶</b> outras pistas · <b>Esc</b> volta ao quadro'));
      if (x.id === 'carro') G.f.sawPlate = 1;
    }
    broadcast();
  },
  ctl() { const x = (BOARD || [])[this.sel]; return { kind: 'quadro', title: 'Quadro · ' + (x ? x.title : '') }; },
  nav(dir) {
    const it = BOARD || []; if (!it.length) return;
    if (this.zoom) { this.sel = (this.sel + (dir === 'right' || dir === 'down' ? 1 : it.length - 1)) % it.length; audio.paper(); this.draw(); return; }
    const c = i => [(it[i].rect[0] + it[i].rect[2]) / 2, (it[i].rect[1] + it[i].rect[3]) / 2 * .5];
    const [cx, cy] = c(this.sel), dv = { left: [-1, 0], right: [1, 0], up: [0, -1], down: [0, 1] }[dir];
    let best = -1, bs = 1e9;
    it.forEach((x, i) => { if (i === this.sel) return; const [px, py] = c(i), dx = px - cx, dy = py - cy, along = dx * dv[0] + dy * dv[1]; if (along <= .01) return; const s = along + Math.abs(dx * dv[1] - dy * dv[0]) * 2.2; if (s < bs) { bs = s; best = i; } });
    if (best >= 0) { this.sel = best; audio.tick(); this.draw(); }
  },
  ok() { if (!this.zoom) { this.zoom = true; audio.paper(); this.draw(); } else { this.zoom = false; this.draw(); } },
  back() { if (this.zoom) { this.zoom = false; this.draw(); } else closeUI(); },
  key() {}, text() {}
};

/* ---------------------------------------------------------------- arquivo de aço: segredo de 4 rodas */
const LOCK = {
  kind: 'lock', d: [0, 0, 0, 0], sel: 0, msg: '',
  enter(host) {
    const b = el('div', 'lock'); b.append(el('h3', '', 'Arquivo de aço · segredo de 4 números')); this.w = el('div', 'wheels');
    this.wEls = this.d.map((v, i) => { const w = el('div', 'wheel'); w.onclick = e => { this.sel = i; const r = w.getBoundingClientRect(); this.spin(e.clientY < r.top + r.height / 2 ? 1 : -1); }; this.w.append(w); return w; });
    this.m = el('div', 'lockmsg'); b.append(this.w, this.m); host.append(b, xBtn(), foot('<b>◀ ▶</b> escolhem a roda · <b>▲ ▼</b> giram · números digitam direto · <b>Enter</b> puxa a gaveta'));
    this.draw();
  },
  ctl() { return { kind: 'lock', title: 'Arquivo de aço · segredo', disp: this.d.join('') }; },
  draw() { if (!this.wEls) return; this.wEls.forEach((w, i) => { w.textContent = this.d[i]; w.className = 'wheel' + (i === this.sel ? ' sel' : ''); }); this.m.textContent = this.msg; this.m.style.color = /não/.test(this.msg) ? '#7a1a12' : '#1c1c1c'; broadcast(); },
  spin(k) { this.d[this.sel] = (this.d[this.sel] + k + 10) % 10; this.msg = ''; audio.lockClick(); this.draw(); },
  nav(dir) { if (dir === 'left') this.sel = (this.sel + 3) % 4; else if (dir === 'right') this.sel = (this.sel + 1) % 4; else this.spin(dir === 'up' ? 1 : -1); audio.tick(); this.draw(); },
  key(k) { if (k === '⌫') { this.sel = (this.sel + 3) % 4; this.draw(); return; } if (!/^\d$/.test(k)) return; this.d[this.sel] = +k; this.sel = (this.sel + 1) % 4; this.msg = ''; audio.lockClick(); this.draw(); },
  text(v) { const s = String(v).replace(/\D/g, '').slice(0, 4); if (s.length === 4) { this.d = s.split('').map(Number); this.ok(); } },
  ok() {
    if (this.d.join('') === H.lock) {
      this.msg = 'Clique! A gaveta destravou.'; this.draw(); audio.ok(); G.f.open = 1;
      setTimeout(() => { closeUI(); G.dynTo.gaveta = 1; audio.drawer(); setTimeout(() => openUI(DocView('envelope', finish)), 1500); }, 800);
    } else { this.msg = 'A gaveta não abre.'; audio.bad(); this.draw(); }
  },
  back() { closeUI(); }
};
