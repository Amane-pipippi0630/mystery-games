// ---------- 表示 ----------
let typer = null, full = '', toastT;
const toastLog = [];
function toast(t) { toastLog.push(t); if (SIM) return; const e = $('toast'); e.textContent = t; e.classList.remove('multi'); e.classList.add('on'); if (e.offsetHeight > 48) e.classList.add('multi'); clearTimeout(toastT); toastT = setTimeout(() => e.classList.remove('on'), 2200); }
// 文の頭の「名前「…」」から話す人を取る。地の文の頭（「岸壁から、「しらなみ」の甲板に…」など）を名前と取り違えないよう、
// 名前に読点・句点・空白がなく、最初のかぎかっこが行の終わりで閉じるときだけ、話す人とみなす
function speakerName(t) {
  const m = t.match(/^([^「\n]{1,10})「/);
  if (!m || /[、。，．\s]/.test(m[1])) return null;
  let d = 0;
  for (let i = m[0].length - 1; i < t.length; i++) {
    const c = t[i];
    if (c === '「') d++;
    else if (c === '」' && --d === 0) { const n = t[i + 1]; return n === undefined || n === '\n' ? m[1] : null; }
  }
  return m[1];
}
function say(t, meta?) {
  if (t == null) return;
  if (S && !(meta && meta.nolog)) S.log.push({ c: S.chapter, l: S.loc, p: (meta && meta.p) || null, t });
  if (SIM) { simSeen.add(t); return; }
  const sp = speakerName(t) && t.match(/^([^「\n]{1,10})「([\s\S]*)」$/);
  const w = $('who');
  if (sp) { w.textContent = sp[1]; w.classList.add('on'); t = '「' + sp[2] + '」'; } else w.classList.remove('on');
  $('msgbox').classList.remove('rest');
  said = t; pages = paginate(t); pageI = 0;
  typeOut(pages[0]);
}
// 文を1ページずつ打ち出す。続きのページがあるあいだは、枠の右下に印を出す
let pages = [], pageI = 0, said = null;   // said：いま出している文の全体（ページに分ける前）
function typeOut(t) {
  full = t; const m = $('msg'); m.textContent = '';
  $('msgbox').classList.toggle('more', pageI < pages.length - 1);
  clearInterval(typer); let i = 0;
  typer = setInterval(() => { i++; m.textContent = full.slice(0, i); if (i >= full.length) { clearInterval(typer); typer = null; } }, 28);
}
// 続きのページがあれば出して true を返す
function nextPage() {
  if (pageI >= pages.length - 1) return false;
  pageI++; typeOut(pages[pageI]); return true;
}
// fixedLayout のとき、枠（4行）に入りきらない文を、改行・句点のところで区切ってページに分ける
// 話す人がちがう台詞は、同じページに入れない（地の文はどちらにも付けてよい）
function paginate(t) {
  if (!D.fixedLayout) return [t];
  const m = $('msg'), maxH = m.clientHeight;
  if (!maxH) return [t];
  const fits = x => { m.textContent = x; return m.scrollHeight <= maxH + 1; };
  const who = p => speakerName(p);
  const chunks = []; let cur = [], spk = null;
  t.split(/\n\n/).forEach(p => {
    const w = who(p);
    if (w && spk && w !== spk && cur.length) { chunks.push(cur.join('\n\n')); cur = []; spk = null; }
    if (w) spk = w;
    cur.push(p);
  });
  if (cur.length) chunks.push(cur.join('\n\n'));
  const out = [];
  chunks.forEach(c => {
    let rest = c;
    for (let guard = 0; rest && guard < 50; guard++) {
      if (fits(rest)) { out.push(rest); break; }
      let lo = 1, hi = rest.length - 1;
      while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (fits(rest.slice(0, mid))) lo = mid; else hi = mid - 1; }
      // 切れ目は、段落 → 文の終わり（。」）→ 読点 の順で探す。文の途中では切らない
      const head = rest.slice(0, lo);
      const at = [head.lastIndexOf('\n'), Math.max(head.lastIndexOf('。'), head.lastIndexOf('」'), head.lastIndexOf('？'), head.lastIndexOf('！')) + 1, head.lastIndexOf('、') + 1];
      const cut = at.find(x => x > lo / 3) || lo;
      out.push(rest.slice(0, cut).replace(/\n+$/, ''));
      rest = rest.slice(cut).replace(/^\n+/, '');
    }
  });
  m.textContent = '';
  return out.length ? out : [t];
}
$('msgbox').onclick = () => { if (typer) { clearInterval(typer); typer = null; $('msg').textContent = full; } else nextPage(); };

// 背景が変わるときは暗転をはさむ（0.25秒で黒へ → 差し替え → 0.25秒で戻す）。同じ背景なら何もしない
let bgNow = null, bgTimer = null;
const BG_FADE = 250;
function setScene(bgKey, place, small) {
  if (SIM) return;
  const src = (bgKey && D.assets && D.assets.bg && D.assets.bg[bgKey]) || '';
  $('locname').innerHTML = `<small>${small || ''}</small><span class="nm">${place || ''}</span>`;
  fitLocName();
  if (src === bgNow) return;
  const el = $('bg'), first = bgNow === null;
  bgNow = src;
  const swap = () => { el.innerHTML = src ? `<img src="${src}" alt="">` : ''; el.classList.remove('dark'); bgTimer = null; const bd = $('backdrop'); if (bd) bd.style.setProperty('--scene', src ? `url("${src}")` : 'none'); };   // #backdrop：見た目の型が画面の奥に敷く絵（body に置くと全部の要素の計算し直しになるので、専用の要素に）
  clearTimeout(bgTimer);
  if (first || matchMedia('(prefers-reduced-motion: reduce)').matches) return swap();
  el.classList.add('dark');
  bgTimer = setTimeout(swap, BG_FADE);
}
// 場所の bg は名前か、条件つきのリスト [{if, bg}]（最初に合うもの）
const bgOf = b => Array.isArray(b) ? ((b.find(r => cond(r.if)) || {}).bg) : b;
// keepBg：このあとすぐ別の絵に変わる（終わり・次の章・絵のあるイベント）ときは、場所の絵に戻さない
function renderScene(keepBg = false) {
  if (SIM) return;
  const L = loc();
  updateNbBadge();
  snd.amb(locAmb());
  if (!bgmHeld) snd.bgm(chapterBgm());   // 条件つきの章の曲は、進み具合で切り替わる
  if (!keepBg) setScene(bgOf(L.bg), L.name, ch().label || '現在地');
  $('here').innerHTML = here(L).map(p => `<span>${person(p).name}</span>`).join('');
  const fb = document.querySelector('.pill.dbg'); if (fb) fb.textContent = '進み具合' + (curStepId() ? '・' + curStepId() : '');   // デバッグのときだけ、いまのステップを「進み具合」のボタンに出す（人の名札には混ぜない）
}

// アイコン：移動・聞く・調べる・見せる・電話・手帳は Lucide（https://lucide.dev 、lucide-static 1.87.0、ISC License。common/engine/LICENSE-lucide.txt）の原画。ほかは自作
const IC = {
  '移動': '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
  '聞く': '<path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z"/>',
  '調べる': '<path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/>',
  '電話': '<path d="M13.832 16.568a1 1 0 0 0 1.213-.303l.355-.465A2 2 0 0 1 17 15h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2A18 18 0 0 1 2 4a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-.8 1.6l-.468.351a1 1 0 0 0-.292 1.233 14 14 0 0 0 6.392 6.384"/>',
  '見せる': '<path d="M18 11V6a2 2 0 0 0-2-2 2 2 0 0 0-2 2"/><path d="M14 10V4a2 2 0 0 0-2-2 2 2 0 0 0-2 2v2"/><path d="M10 10.5V6a2 2 0 0 0-2-2 2 2 0 0 0-2 2v8"/><path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15"/>',
  '推理': '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.5"/><path d="M12 1v4M12 19v4M1 12h4M19 12h4"/>',
  '考える': '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z"/>',
  '手帳': '<path d="M13.4 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7.4"/><path d="M2 6h4"/><path d="M2 10h4"/><path d="M2 14h4"/><path d="M2 18h4"/><path d="M21.378 5.626a1 1 0 1 0-3.004-3.004l-5.01 5.012a2 2 0 0 0-.506.854l-.837 2.87a.5.5 0 0 0 .62.62l2.87-.837a2 2 0 0 0 .854-.506z"/>',
};
// ボタンは2種類：中身が変わるもの（人・物・話題・場所・選択肢）と、いつも同じもの（記録・もどる）。
// 一覧では、いつも同じもの（cls が nb / back）を線の下にまとめて、別の形で出す
const SYS = cls => /\b(nb|back)\b/.test(cls || '');
function btn(t, fn, cls, icon?) {
  const b = document.createElement('button');
  const nb = /\bnb\b/.test(cls || '');
  const ic = icon ? IC[t] : nb ? IC['手帳'] : null;
  b.innerHTML = (ic ? `<svg viewBox="0 0 24 24">${ic}</svg>` : '') + `<span>${t}</span>` + (nb ? '<b id="nbn" class="badge"></b>' : '');
  if (cls) b.className = cls;
  b.onclick = t === 'つぎへ' ? fn : e => { snd.se('select'); fn(e); };
  return b;
}
function btns(list, label?, mode?) {
  if (SIM) return;
  const c = $('cmd'); c.innerHTML = ''; c.className = mode || (label ? 'list' : '');
  const fx = D.fixedLayout;   // 固定の並び：見出しの行をいつも置き、ボタンは同じ位置から、記録ともどるはいちばん下に
  if (label || fx) { const d = document.createElement('div'); d.className = 'label'; d.textContent = label || ''; c.appendChild(d); }
  const foot = label || fx || mode === 'pad' ? list.filter(x => SYS(x[2])) : [];
  const g = fx ? c.appendChild(Object.assign(document.createElement('div'), { className: 'grid' })) : c;
  list.filter(x => !foot.includes(x)).forEach(([t, fn, cls]) => g.appendChild(btn(t, fn, cls, !label && IC[t])));
  if (foot.length) { const f = document.createElement('div'); f.className = 'foot'; foot.forEach(([t, fn, cls]) => f.appendChild(btn(t, fn, cls))); c.appendChild(f); }
}
// 記録（証言カード・もちもの・会話ログ）を開くボタン。名前は章ごと（nbLabel）。物語の「手帳」と混ざらないように、ことばに「手帳」は使わない
const nbLabel = () => (S && ch().nbLabel) || D.nbLabel || 'メモ';
const nbB = () => [nbLabel(), () => openNotebook(), 'nb'];
const back = ['もどる', () => main(), 'back'];
const nextBtn = fn => btns([['つぎへ', () => { if (!nextPage()) flushDocs(fn); }, 'primary']], null, 'one');
// docView（game.json）：記録（docs）を手に入れたら、会話の文を読み終えたところで、文書を読む専用の画面を開く
let docQueue = [];
function flushDocs(cb) {
  const d = docQueue.shift();
  if (!d) return cb();
  openDoc(d, () => flushDocs(cb));
}
function openDoc(id, onClose?) {
  const d = D.docs && D.docs[id];
  if (!d) return onClose && onClose();
  const v = document.createElement('div'); v.id = 'docview';
  v.innerHTML = `<div class="paper"><div class="eyebrow">記録</div><h3>${esc(d.title)}</h3><div class="body">${esc(d.text)}</div></div>`;
  const b = document.createElement('button'); b.className = 'big primary'; b.textContent = '閉じる';
  b.onclick = () => { v.remove(); if (onClose) onClose(); };
  v.appendChild(b);
  document.body.appendChild(v);
  snd.se('select');
}   // 文の続きのページがあれば、先にそれを出す


// fixedLayout：場所名は見出しの2段目に1行で出す。省かずに、入らないときだけ文字を 0.85 倍 → 0.75 倍に縮める
function fitLocName() {
  const nm = document.querySelector<HTMLElement>('#locname .nm');
  if (!nm || !document.body.classList.contains('fixed')) return;
  nm.style.fontSize = '';
  for (const f of ['0.85em', '0.75em']) { if (nm.scrollWidth <= nm.clientWidth) break; nm.style.fontSize = f; }
}
window.addEventListener('resize', () => fitLocName());
