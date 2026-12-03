// ---------- 章 ----------
// 視点が変わる章："freshNotebook": true で、証言カード・もちもの・資料を空にする（会話ログとメモは残す）
function resetFor(C) { if (C.freshNotebook) { S.cards = []; S.items = []; S.docs = []; S.seenCards = 0; } }
function startChapter(id) {
  S.chapter = id;
  const C = ch();
  S.loc = C.start.loc;
  resetFor(C);
  store.set('chap:' + id, snapshot((C.label ? C.label + ' ' : '') + (C.title || '') + 'のはじめ'));
  // start.do：章のはじめにすぐ行う効果（解決編の場面を始める など）
  const go = () => { bgmHeld = false; if (C.audio && C.audio.hush) snd.hush(); snd.bgm(chapterBgm()); renderScene(); say(C.start.text); autosave(); main(); if (C.recap) showRecap(); if (C.start.do) { pending = {}; openBefore = openLocs(); run(C.start.do); actSaid = true; after(); } };
  if (C.card === false) return go();
  const card = document.createElement('div'); card.id = 'card';
  card.innerHTML = `<div class="n">${C.label || ''}</div><div class="t">${C.title || ''}</div><div class="tap">タップしてすすむ</div>`;
  card.onclick = () => { card.remove(); go(); };
  document.body.appendChild(card);
}

// ---------- エンディング ----------
function ending(id) {
  const E = D.endings[id];
  S.done = true; if (E.clear !== false) markCleared(); autosave();
  snd.deduce(false); snd.amb(E.amb || null); snd.bgm(E.bgm || (D.audio && D.audio.ending) || null);
  setScene(E.bg, E.place, E.small);
  $('here').innerHTML = '';
  let k = 0;
  const next = () => {
    if (k < E.pages.length) { say(E.pages[k++]); nextBtn(next); return; }
    setScene(E.finalBg || E.bg, E.finalPlace || '', E.finalSmall || '');
    const rank = ((E.ranks || []).find(r => cond(r.if)) || {}).label || '';
    say(fmt(E.result, { ...S.v, turns: S.v.turns, miss: S.v.miss || 0, rank, time: hm(S.v.playSec), hints: S.v.hints || 0, notes: (S.notes || []).length }));
    // クリアしたら作品選択へ（新しく開いた作品は、作品選択で知らせる）
    btns([D.hub ? ['作品選択へ', e => leave(D.hub, e.currentTarget), 'primary'] : ['タイトルへ', toTitle, 'primary']], null, 'one');
  };
  next();
}

// ---------- メニュー（セーブ・ロード） ----------
function modal(title, rows) {
  closeModal();
  const m = document.createElement('div'); m.id = 'modal';
  m.innerHTML = `<div class="sheet"><h3>${title}</h3></div>`;
  const sh = m.firstChild;
  rows.forEach(r => {
    const b = document.createElement('button'); b.className = 'row';
    b.innerHTML = `<span class="t">${r.t}<small>${r.s || ''}</small></span>`;
    if (r.off) b.setAttribute('disabled', ''); else b.onclick = r.fn;
    sh.appendChild(b);
  });
  const c = document.createElement('button'); c.className = 'close'; c.textContent = 'とじる'; c.onclick = closeModal; sh.appendChild(c);
  m.onclick = e => { if (e.target === m) closeModal(); };
  document.body.appendChild(m);
}
const closeModal = () => { const m = $('modal'); if (m) m.remove(); };
const when = t => { const d = new Date(t); return `${d.getMonth() + 1}/${d.getDate()} ${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`; };
const desc = s => s ? `${s.label}・${when(s.at)}` : 'からっぽ';
function saveMenu() {
  modal('セーブ', [...Array(SLOTS)].map((_, i) => {
    const s = store.get('slot' + i);
    return { t: 'スロット' + (i + 1), s: desc(s), fn: () => { store.set('slot' + i, snapshot()); closeModal(); toast('スロット' + (i + 1) + 'にセーブした'); } };
  }));
}
function loadList() {
  const rows = [];
  const a = store.get('auto');
  rows.push({ t: 'オートセーブ', s: desc(a), off: !a || a.state.done, fn: () => resume(a) });
  for (const id of Object.keys(D.chapters)) {
    const c = store.get('chap:' + id);
    if (c) rows.push({ t: c.label, s: when(c.at), fn: () => resume(c) });
  }
  for (let i = 0; i < SLOTS; i++) { const s = store.get('slot' + i); rows.push({ t: 'スロット' + (i + 1), s: desc(s), off: !s, fn: () => resume(s) }); }
  return rows;
}
function hasAnySave() { return loadList().some(r => !r.off); }
soundBtn($('snd'));
if (DEBUG) { const fb = document.createElement('button'); fb.className = 'pill dbg'; fb.textContent = '進み具合'; fb.onclick = () => openFlow(); $('hdr-r').prepend(fb); }
$('menu').onclick = () => {
  if (!S) return;
  modal('メニュー', [
    { t: 'セーブ', s: '今の状態をスロットに保存', off: S.done, fn: saveMenu },
    { t: 'ロード', s: 'オートセーブ・章のはじめ・スロットから', fn: () => modal('ロード', loadList()) },
    { t: 'プレイ時間', s: hm(S.v.playSec) + '（操作のない時間は数えません）', off: true },
    { t: 'タイトルへ', s: '進み具合はオートセーブされています', fn: () => { closeModal(); toTitle(); } },
  ]);
};

function resume(snap) {
  closeModal();
  S = JSON.parse(JSON.stringify(snap.state));
  $('title').classList.add('hide'); $('prologue').classList.add('hide'); $('wrap').classList.remove('hide');
  if (S.done) { toTitle(); return; }
  for (const k of ['log', 'cards']) if (!S[k]) S[k] = [];
  S.log = S.log.map(e => Array.isArray(e) ? { c: e[0], l: e[1], p: null, t: e[2] } : e);
  if (S.memo == null) S.memo = '';
  snd.bgm(chapterBgm()); renderScene(); say(D.resumeText || '捜査を再開した。', { nolog: true }); autosave(); main(); updateNbBadge();
  if (ch().recap) showRecap();
}

// ---------- ほかのページへ移る ----------
// 押したことが分かるように、ボタンと画面に「開いています…」を出してから移る
function leave(url, btn) {
  if (btn) { btn.classList.add('going'); btn.textContent = '開いています…'; }
  document.body.classList.add('leaving');
  setTimeout(() => { location.href = url + (DEBUG && !/[?&]debug/.test(url) ? (url.includes('?') ? '&' : '?') + 'debug' : ''); }, 150);
}

