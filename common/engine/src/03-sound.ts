// ---------- 音 ----------
// game.json の audio: {base, title, bgm, deduce, ending, step, amb: {場所id: 環境音}}。章は audio: {bgm, amb, hush, deduce}（deduce はその章の推理の曲）
// イベントは "bgm"（そのイベントのあいだ流す。"bgmKeep": true でそのまま）と "hush"（いったん無音にする）
// ブラウザは最初のタップまで音を出せないので、タップされるまでは「何を流すか」だけ覚えておく
const snd = (() => {
  const A = D.audio || null;
  let ctx = null, want = { bgm: null, amb: null }, cur = { bgm: null, amb: null }, deduce = false, hushT = null, noteT = 0;
  // 音量（0〜100）。はじめは、音は出るが小さめ
  const DEF = { bgm: 30, amb: 30, se: 30 };
  let vol = Object.assign({}, DEF);
  const tracks: Record<string, any> = {}, ses: Record<string, any> = {};
  try {
    const v = localStorage.getItem('mg:sound');
    if (v === 'off') vol = { bgm: 0, amb: 0, se: 0 };
    else if (v && v[0] === '{') { const o = JSON.parse(v); for (const k in DEF) if (typeof o[k] === 'number') vol[k] = Math.max(0, Math.min(100, o[k])); }
  } catch (e) {}
  const save = () => { try { localStorage.setItem('mg:sound', JSON.stringify(vol)); } catch (e) {} };
  const anyOn = () => vol.bgm + vol.amb + vol.se > 0;
  const VOL = { bgm: 0.5, bgmUnder: 0.38, amb: 0.85, se: 0.45 };   // 効果音は全体に小さめ（2026-12-01）
  const url = n => A.base + n + '.m4a' + (A.v ? '?v=' + A.v : '');
  function track(n, loop) {
    if (tracks[n]) return tracks[n];
    const el = new Audio(url(n)); el.loop = loop; el.preload = 'auto';
    const t = { el, g: null, v: 0 };
    if (ctx && !ctx.none) { try { const s = ctx.createMediaElementSource(el); t.g = ctx.createGain(); t.g.gain.value = 0; s.connect(t.g).connect(ctx.destination); } catch (e) { t.g = null; } }
    if (!t.g) el.volume = 0;
    return (tracks[n] = t);
  }
  function setVol(t, v, sec) {
    t.v = v;
    if (t.g) { const g = t.g.gain, now = ctx.currentTime; g.cancelScheduledValues(now); g.setValueAtTime(g.value, now); g.linearRampToValueAtTime(v, now + sec); }
    else { const from = t.el.volume, t0 = performance.now(); const step = () => { const k = Math.min(1, (performance.now() - t0) / (sec * 1000 || 1)); try { t.el.volume = Math.max(0, Math.min(1, from + (v - from) * k)); } catch (e) {} if (k < 1) requestAnimationFrame(step); }; step(); }
    if (v > 0 && t.el.paused) t.el.play().catch(() => {});
    if (v === 0) setTimeout(() => { if (t.v === 0 && !t.hold) t.el.pause(); }, sec * 1000 + 50);
  }
  const dd = () => { const C = S && D.chapters[S.chapter]; return (C && C.audio && C.audio.deduce) || A.deduce; };
  const level = kind => kind === 'amb' ? (deduce ? 0 : VOL.amb * vol.amb / 100) : (cur.amb && !deduce ? VOL.bgmUnder : VOL.bgm) * vol.bgm / 100;
  function apply(kind, sec = 1.2) {
    if (!A || !ctx) return;
    const n = kind === 'bgm' && deduce && dd() ? dd() : want[kind];
    if (cur[kind] && cur[kind] !== n) setVol(track(cur[kind], true), 0, sec);
    cur[kind] = n;
    if (n) { const t = track(n, !/_ending$/.test(n)); if (t.el.ended) t.el.currentTime = 0; setVol(t, level(kind), sec); }
  }
  const refresh = (sec) => { apply('amb', sec); apply('bgm', sec); };
  function unlock() {
    if (ctx || !A) return;
    try { ctx = new (window.AudioContext || window.webkitAudioContext)(); if (ctx.state === 'suspended') ctx.resume(); } catch (e) { ctx = null; }
    if (!ctx) ctx = { currentTime: 0, none: true };  // Web Audio が無い環境では、要素の音量で鳴らす
    refresh(0.6);
  }
  if (A && !SIM) ['pointerdown', 'keydown'].forEach(ev => document.addEventListener(ev, unlock, { capture: true }));
  return {
    get state() { return { on: anyOn(), vol: Object.assign({}, vol), bgm: cur.bgm || (deduce && dd() ? dd() : want.bgm), amb: cur.amb || want.amb, deduce, playing: Object.entries(tracks).filter(([, t]) => !t.el.paused && t.v > 0).map(([n, t]) => n + '@' + t.el.currentTime.toFixed(1)) }; },
    bgm(n) { if (SIM || !A || want.bgm === (n || null)) return; want.bgm = n || null; if (!hushT) apply('bgm'); },
    amb(n) { if (SIM || !A || want.amb === (n || null)) return; want.amb = n || null; if (!hushT) { apply('amb'); apply('bgm', 1.5); } },
    // 推理の場面：環境音を止め、推理の曲にする
    deduce(v) { if (SIM || !A || deduce === !!v) return; deduce = !!v; if (!hushT) refresh(0.8); },
    // 対峙の前など：すべての音を止め、間をおいてから次の曲
    hush(ms = 1800) {
      if (SIM || !A) return;
      clearTimeout(hushT);
      if (!ctx) return;
      Object.values(tracks).forEach(t => setVol(t, 0, 0.6));
      cur = { bgm: null, amb: null };
      // 次の曲はタップの最中に鳴らしはじめておく（iPhone はタップの外では新しく鳴らせない）
      const nb = deduce && dd() ? dd() : want.bgm, pre = [nb, want.amb].filter(Boolean).map(n => track(n, !/_ending$/.test(n)));
      pre.forEach(t => { t.hold = true; t.el.play().catch(() => {}); });
      hushT = setTimeout(() => { hushT = null; pre.forEach(t => { t.hold = false; }); refresh(1.5); }, ms);
    },
    se(n) {
      if (SIM || !A || !vol.se || !ctx) return;
      if (n === 'note') { const now = Date.now(); if (now - noteT < 400) return; noteT = now; }
      const key = 'se_' + (n === 'step' ? 'step_' + (A.step || 'asphalt') : n);
      const el = ses[key] || (ses[key] = new Audio(url(key)));
      el.volume = VOL.se * vol.se / 100; el.currentTime = 0; el.play().catch(() => {});
    },
    // 音量バー：kind は bgm / amb / se、v は 0〜100
    setVol(kind, v) { vol[kind] = Math.max(0, Math.min(100, Math.round(v))); save(); unlock(); refresh(0.2); },
    get vol() { return Object.assign({}, vol); },
    mute() { vol = { bgm: 0, amb: 0, se: 0 }; save(); refresh(0.3); },
    unlock() { unlock(); },
    get on() { return anyOn(); },
    get enabled() { return !!A; },
  };
})();
// 章の audio.bgm は曲名か、条件つきのリスト [{"if": 条件, "bgm": 曲名}, {"bgm": 曲名}]（上から最初に当てはまったもの）
function chapterBgm() {
  const b = ch().audio && ch().audio.bgm;
  if (Array.isArray(b)) {
    const f = b.find(x => !x.if || cond(x.if));
    if (f && 'bgm' in f) return f.bgm || null;   // "bgm": null は、その間わざと無音（作品の基本の曲に戻さない）
  } else if (b) return b;
  return (D.audio && D.audio.bgm) || null;
}
let bgmHeld = false;   // "bgmKeep" のイベントで変えた曲を、章の曲で上書きしない（章が変わると解ける）
const locAmb = () => { const C = ch().audio && ch().audio.amb, G = D.audio && D.audio.amb; return (C && S.loc in C ? C[S.loc] : G && G[S.loc]) || null; };
function soundBtn(el) {
  if (!snd.enabled) { el.remove(); return; }
  // 音なしのときの消し線は♪にだけ引く（文字に線がかからないように）
  const draw = () => { el.innerHTML = `<span class="ic">♪</span>${snd.on ? '音' : '音なし'}`; el.classList.toggle('off', !snd.on); };
  el.onclick = e => { e.stopPropagation(); soundPanel(draw); };
  el._draw = draw;
  draw();
}
// 音の設定：BGM・環境音・効果音のバー。タイトルを開いたときにも出す（このタップで音が鳴りはじめる）
function soundPanel(onClose, first?) {
  if (!snd.enabled || $('sndpop')) return;
  const m = document.createElement('div'); m.id = 'sndpop';
  const rows = [['bgm', 'BGM'], ['amb', '環境音'], ['se', '効果音']];
  m.innerHTML = `<div class="sheet" role="dialog" aria-label="音の設定"><h3>音の設定</h3>
    <p class="lead">${first ? 'このゲームは音が出ます。はじめは小さめの音量です。' : ''}あとから画面の上の「♪ 音」で変えられます。</p>
    ${rows.map(([k, n]) => `<label class="row"><span class="n">${n}</span><input type="range" min="0" max="100" step="5" data-k="${k}" value="${snd.vol[k]}" aria-label="${n}の音量"><span class="v" data-v="${k}">${snd.vol[k]}</span></label>`).join('')}
    <div class="btns"><button class="big back" data-a="mute">音を出さない</button><button class="big primary" data-a="ok">${first ? 'この音量にする' : 'とじる'}</button></div></div>`;
  const close = () => { m.remove(); document.querySelectorAll<HTMLInputElement>('#snd,.sndt').forEach(b => (b as any)._draw && (b as any)._draw()); if (onClose) onClose(); };
  m.querySelectorAll<HTMLInputElement>('input[type=range]').forEach(r => {
    r.oninput = () => { snd.setVol(r.dataset.k, +r.value); m.querySelector<HTMLInputElement>(`[data-v="${r.dataset.k}"]`).textContent = r.value; };
    if (r.dataset.k === 'se') r.onchange = () => snd.se('select');
  });
  m.querySelector<HTMLInputElement>('[data-a=mute]').onclick = () => { snd.mute(); close(); };
  m.querySelector<HTMLInputElement>('[data-a=ok]').onclick = () => { snd.unlock(); close(); };
  m.onclick = e => { if (e.target === m) close(); };
  document.body.appendChild(m);
}

