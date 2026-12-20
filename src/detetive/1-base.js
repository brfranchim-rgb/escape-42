/* Escape 42 · Caso 0317 (sala do detetive)
   Base: qualidade, sala compartilhada TV <-> celular (Supabase Realtime), rotas e áudio. */
const BASE = () => location.origin + location.pathname;
const $ = s => document.querySelector(s);
const D2R = Math.PI / 180;
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
const Q = (() => {
  const ua = navigator.userAgent || '';
  const tv = /Tizen|Web0S|webOS|SMART-TV|SmartTV|HbbTV|NetCast|BRAVIA|AFT[A-Z]|Android TV|GoogleTV|CrKey|Roku|VIDAA|NETTV|Philips/i.test(ua) || /[?&]tv=1/.test(location.search);
  return { tv };
})();
const SCENE = 'cena-detetive/';

/* ---------------- sala compartilhada (cliente leve do Supabase Realtime: WebSocket + protocolo Phoenix) ---------------- */
let rm = null;
function connect(code) {
  return rtRoom(code).then(r => (rm = r), e => { console.warn('Sala online indisponível', e); return (rm = localRoom(code)); });
}
function rtRoom(code) {
  const cfg = window.E42_CONFIG;
  if (!cfg || !cfg.url || !cfg.key || !('WebSocket' in window)) return Promise.reject('sem config');
  const url = cfg.url.replace(/^http/, 'ws') + '/realtime/v1/websocket?apikey=' + encodeURIComponent(cfg.key) + '&vsn=1.0.0';
  const topic = 'realtime:e42d-' + code, me = Math.random().toString(36).slice(2);
  const hs = {}, peers = {};
  let ws = null, ref = 0, joinRef = null, joined = false, myState = null, peerCb = null, hb = null, closedByUs = false;
  const fire = () => { if (peerCb) peerCb(Object.keys(peers).map(k => ({ state: peers[k].state }))); };
  const raw = (event, payload) => {
    if (!ws || ws.readyState !== 1) return;
    ref++; try { ws.send(JSON.stringify({ topic, event, payload, ref: String(ref), join_ref: joinRef })); } catch (e) {}
  };
  const bcast = (ev, data) => { if (joined) raw('broadcast', { type: 'broadcast', event: ev, payload: data }); };
  const announce = () => { if (myState) bcast('pres', { id: me, state: myState }); };
  return new Promise((resolve, reject) => {
    let first = true;
    const to = setTimeout(() => { if (first) { first = false; reject('timeout'); } }, 10000);
    function open() {
      ws = new WebSocket(url); joined = false;
      ws.onopen = () => {
        ref++; joinRef = String(ref);
        ws.send(JSON.stringify({ topic, event: 'phx_join', ref: joinRef, join_ref: joinRef,
          payload: { config: { broadcast: { self: false, ack: false }, presence: { key: '' }, private: false }, access_token: cfg.key } }));
        clearInterval(hb); hb = setInterval(() => { ref++; try { ws.send(JSON.stringify({ topic: 'phoenix', event: 'heartbeat', payload: {}, ref: String(ref) })); } catch (e) {} }, 25000);
      };
      ws.onmessage = m => {
        let j; try { j = JSON.parse(m.data); } catch (e) { return; }
        if (j.topic !== topic) return;
        if (j.event === 'phx_reply' && j.ref === joinRef) {
          if (j.payload && j.payload.status === 'ok') {
            joined = true; announce(); bcast('who', { id: me });
            if (first) { first = false; clearTimeout(to); resolve(api); }
          } else if (first) { first = false; clearTimeout(to); reject('join'); }
          return;
        }
        if (j.event !== 'broadcast' || !j.payload) return;
        const ev = j.payload.event, p = j.payload.payload || {};
        if (ev === 'ev') (hs[p.t] || []).forEach(f => f(p.d));
        else if (ev === 'pres' && p.id !== me) { peers[p.id] = { state: p.state || {}, seen: Date.now() }; fire(); }
        else if (ev === 'bye' && peers[p.id]) { delete peers[p.id]; fire(); }
        else if (ev === 'who' && p.id !== me) announce();
      };
      ws.onclose = () => { joined = false; clearInterval(hb); if (!closedByUs) setTimeout(open, 1500); };
      ws.onerror = () => {};
    }
    open();
    setInterval(() => {
      announce();
      let ch = false; for (const k in peers) if (Date.now() - peers[k].seen > 6000) { delete peers[k]; ch = true; }
      if (ch) fire();
    }, 2000);
    addEventListener('beforeunload', () => { bcast('bye', { id: me }); closedByUs = true; });
    const api = {
      on(t, f) { (hs[t] = hs[t] || []).push(f); },
      emit(t, d) { bcast('ev', { t, d }); },
      presence(st) { myState = st; announce(); },
      onPeers(f) { peerCb = f; fire(); }
    };
  });
}
function localRoom(code) {
  if (!('BroadcastChannel' in window)) return null;
  const bc = new BroadcastChannel('e42d-' + code), me = Math.random().toString(36).slice(2);
  const hs = {}, peers = {}; let myState = null, peerCb = null;
  const fire = () => peerCb && peerCb(Object.keys(peers).map(k => ({ state: peers[k].state })));
  const post = m => { try { bc.postMessage(Object.assign({ from: me }, m)); } catch (e) {} };
  bc.onmessage = ev => {
    const m = ev.data; if (!m || m.from === me) return;
    if (m.k === 'ev') (hs[m.t] || []).forEach(f => f(m.d, m.from));
    else if (m.k === 'pres') { peers[m.from] = { state: m.state || {}, seen: Date.now() }; fire(); }
    else if (m.k === 'bye') { delete peers[m.from]; fire(); }
    else if (m.k === 'who' && myState) post({ k: 'pres', state: myState });
  };
  setInterval(() => {
    if (myState) post({ k: 'pres', state: myState });
    let ch = false; for (const k in peers) if (Date.now() - peers[k].seen > 4000) { delete peers[k]; ch = true; }
    if (ch) fire();
  }, 1500);
  addEventListener('beforeunload', () => post({ k: 'bye' }));
  post({ k: 'who' });
  return {
    local: true,
    on(t, f) { (hs[t] = hs[t] || []).push(f); },
    emit(t, d) { post({ k: 'ev', t, d }); },
    presence(st) { myState = st; post({ k: 'pres', state: st }); },
    onPeers(f) { peerCb = f; fire(); }
  };
}
const safeEmit = (t, d) => { try { rm && rm.emit(t, d); } catch (e) {} };

/* ---------------- áudio (sintetizado: nada para baixar) ---------------- */
const audio = (() => {
  let ac = null, master = null, nb = null, loop = null;
  function ctx() {
    if (ac) return ac;
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return null;
    ac = new AC(); master = ac.createGain(); master.gain.value = .7; master.connect(ac.destination); return ac;
  }
  function noiseBuf() { if (!nb) { nb = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate); const d = nb.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; } return nb; }
  function tone(freqs, dur, vol, type, at) {
    if (!ctx()) return; const t0 = (at || ac.currentTime) + .005;
    const g = ac.createGain(); g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(vol, t0 + .01); g.gain.setValueAtTime(vol, t0 + dur - .02); g.gain.linearRampToValueAtTime(0, t0 + dur);
    g.connect(master);
    freqs.forEach(f => { const o = ac.createOscillator(); o.type = type || 'sine'; o.frequency.value = f; o.connect(g); o.start(t0); o.stop(t0 + dur + .02); });
  }
  function noise(dur, vol, f0, f1, q) {
    if (!ctx()) return; const t0 = ac.currentTime;
    const s = ac.createBufferSource(); s.buffer = noiseBuf(); const bf = ac.createBiquadFilter(); bf.type = 'bandpass'; bf.Q.value = q || 1;
    bf.frequency.setValueAtTime(f0, t0); bf.frequency.linearRampToValueAtTime(f1 || f0, t0 + dur);
    const g = ac.createGain(); g.gain.setValueAtTime(vol, t0); g.gain.exponentialRampToValueAtTime(.001, t0 + dur);
    s.connect(bf); bf.connect(g); g.connect(master); s.start(t0); s.stop(t0 + dur);
  }
  const DTMF = { 1: [697, 1209], 2: [697, 1336], 3: [697, 1477], 4: [770, 1209], 5: [770, 1336], 6: [770, 1477], 7: [852, 1209], 8: [852, 1336], 9: [852, 1477], '*': [941, 1209], 0: [941, 1336], '#': [941, 1477] };
  function stopLoop() { if (loop) { clearInterval(loop); loop = null; } }
  return {
    start() { const c = ctx(); if (c && c.resume) try { c.resume(); } catch (e) {} },
    tick() { noise(.03, .25, 2500); },
    click() { noise(.05, .5, 1200, 600, 2); },
    paper() { noise(.25, .35, 3000, 1500, .7); },
    key(k) { tone(DTMF[k] || [900], .12, .12); },
    beep() { tone([1000], .35, .14); },
    ok() { tone([523], .12, .12); setTimeout(() => tone([659], .12, .12), 120); setTimeout(() => tone([784], .3, .12), 240); },
    bad() { tone([196], .25, .14, 'square'); },
    drawer() { noise(.6, .5, 400, 150, 1.5); setTimeout(() => noise(.12, .6, 900, 300, 2), 560); },
    lockClick() { noise(.04, .5, 3500, 2000, 3); },
    pcOn() { noise(1.2, .08, 200, 180, .5); setTimeout(() => tone([880], .12, .08), 900); },
    hang() { stopLoop(); noise(.08, .5, 800, 300, 2); },
    dial() { stopLoop(); tone([425], 1.6, .06); },
    ringBack(n, done) { // chamando (425 Hz, 1 s ligado / 4 s desligado), n toques
      stopLoop(); let i = 0; const one = () => { tone([425], 1, .07); if (++i >= n) { stopLoop(); setTimeout(done, 1300); } };
      one(); loop = setInterval(one, 2600);
    },
    busy(done) { stopLoop(); let i = 0; loop = setInterval(() => { tone([425], .25, .07); if (++i >= 6) { stopLoop(); done && done(); } }, 500); },
    invalid(done) { stopLoop(); [950, 1400, 1800].forEach((f, k) => setTimeout(() => tone([f], .33, .08), k * 340)); setTimeout(() => done && done(), 1200); },
    ring() { if (!ctx()) return; for (let k = 0; k < 8; k++) tone([440, 480], .05, .07, 'square', ac.currentTime + k * .06); },
    stopLoop
  };
})();

/* voz (quando o aparelho tiver voz em português) + legenda sempre */
const voice = (() => {
  let v = null;
  function pick() { try { const vs = speechSynthesis.getVoices() || []; v = vs.filter(x => /^pt(-|_)BR/i.test(x.lang))[0] || vs.filter(x => /^pt/i.test(x.lang))[0] || null; } catch (e) { v = null; } }
  try { pick(); speechSynthesis.onvoiceschanged = pick; } catch (e) {}
  return {
    say(text, opt, done) {
      opt = opt || {};
      if (!v || !window.SpeechSynthesisUtterance) { setTimeout(done || (() => {}), Math.max(2500, text.length * 62)); return false; }
      try {
        speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.voice = v; u.lang = v.lang; u.rate = opt.rate || 1.02; u.pitch = opt.pitch || 1;
        let fired = false; const fin = () => { if (!fired) { fired = true; done && done(); } };
        u.onend = fin; u.onerror = fin; setTimeout(fin, text.length * 110 + 4000); speechSynthesis.speak(u); return true;
      } catch (e) { setTimeout(done || (() => {}), text.length * 62); return false; }
    },
    stop() { try { speechSynthesis.cancel(); } catch (e) {} }
  };
})();
