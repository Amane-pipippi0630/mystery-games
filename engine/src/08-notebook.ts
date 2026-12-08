// ---------- 捜査手帳 ----------
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const placeName = (c, l) => { const C = D.chapters[c]; return (C && C.locations[l] && C.locations[l].name) || ''; };
const speaker = e => e.p ? person(e.p).name : (speakerName(e.t) || '');
function updateNbBadge() {
  if (SIM) return;
  const e = $('nbn'); if (!e) return;
  const n = S ? S.cards.length - (S.seenCards || 0) : 0;
  e.textContent = n > 0 ? n : '';
  e.style.display = n > 0 ? '' : 'none';
}
let nbTab = 'cards', nbQ: Record<string, any> = { who: '', place: '', ch: '', pin: false, q: '' };
// 記録をとじたあとに戻す画面（推理ボードから開いたとき）
let nbAfter = null;
function openNotebook(tab?) {
  if (tab) nbTab = tab;
  closeModal();
  const old = $('nbook');
  // 同じタブを描き直すとき（カードを選んだ、ピン留めした）は、読んでいた位置を保つ
  const keep = old && old.dataset.tab === nbTab ? old.querySelector('.nb-body').scrollTop : 0;
  if (old) old.remove();
  const m = document.createElement('div'); m.id = 'nbook'; m.dataset.tab = nbTab;
  const tabs = [['cards', '証言カード'], ...(D.notes ? [['notes', D.notes.tab || '取材ノート']] : []), ['log', '会話ログ'], ...(D.docs ? [['docs', '資料']] : []), ['items', 'もちもの'], ['memo', 'メモ'], ['story', 'これまで']];
  m.innerHTML = `<div class="nb-head"><h3>${esc(ch().nbTitle || D.nbTitle || '捜査メモ')}</h3><button class="nb-x" aria-label="とじる">とじる</button></div>
    <div class="nb-tabs">${tabs.map(([k, n]) => `<button data-k="${k}" class="${k === nbTab ? 'on' : ''}">${n}</button>`).join('')}</div>
    <div class="nb-body"></div>`;
  m.querySelector<HTMLInputElement>('.nb-x').onclick = () => { if (nbSel) snd.deduce(false); nbSel = null; m.remove(); const f = nbAfter; nbAfter = null; if (f) f(); };
  m.querySelectorAll<HTMLInputElement>('.nb-tabs button').forEach(b => b.onclick = () => { nbTab = b.dataset.k; nbSel = null; openNotebook(); });
  document.body.appendChild(m);
  const body = m.querySelector<HTMLInputElement>('.nb-body');
  if (nbTab === 'docs' && !D.docs) nbTab = 'cards';
  ({ cards: nbCards, notes: nbNotes, log: nbLog, docs: nbDocs, items: nbItems, memo: nbMemo, story: nbStory })[nbTab](body);
  if (keep) body.scrollTop = keep;
}
const pinBtn = (on, fn) => { const b = document.createElement('button'); b.className = 'pin' + (on ? ' on' : ''); b.textContent = on ? '★' : '☆'; b.title = 'ピン留め'; b.onclick = e => { e.stopPropagation(); fn(); }; return b; };
// 「済」のカード：矛盾に使ったカードで、まだ解いていない矛盾（全章）の組にもう出てこないもの
function cardDone(e) {
  if (!e.id || !(e.used || e.broken)) return false;
  return !Object.values(D.chapters).some(C => (C.contradictions || []).some(x => !S.f['contra_' + x.id] && x.pairs.some(p => p.includes(e.id))));
}
function entryEl(e, onPin, isCard?) {
  const done = isCard && cardDone(e);
  const d = document.createElement('div'); d.className = 'nb-entry' + (e.pin ? ' pinned' : '') + (done ? ' is-done' : '');
  const who = speaker(e), where = placeName(e.c, e.l);
  d.innerHTML = `<div class="meta">${done ? '<span class="done">済</span>' : ''}${esc(who || (isCard ? '調べたこと' : '（地の文）'))}${where ? '・' + esc(where) : ''}${D.chapters[e.c] && D.chapters[e.c].label ? '・' + esc(D.chapters[e.c].label) : ''}</div><div class="txt">${esc(e.t)}</div>`;
  d.prepend(pinBtn(e.pin, onPin));
  return d;
}
let nbSel = null; // 矛盾をつくときに選んだカードの番号
function nbCards(body) {
  S.seenCards = S.cards.length; updateNbBadge(); autosave();
  const only = nbQ.pinCards && !nbSel;
  if ((ch().contradictions || []).length && S.cards.length >= 2 && !S.done) {
    const box = document.createElement('div'); box.className = 'nb-contra';
    if (!nbSel) {
      box.innerHTML = '<button class="big primary">矛盾をつく</button><small>食い違っている証言カードを2枚選んで、つきつける</small>';
      box.querySelector<HTMLInputElement>('button').onclick = () => { nbSel = []; snd.deduce(true); openNotebook(); };
    } else {
      box.innerHTML = `<div class="sel">食い違うカードを2枚選ぶ（${nbSel.length}/2）</div><div class="row2"><button class="big back">やめる</button><button class="big primary" ${nbSel.length === 2 ? '' : 'disabled'}>つきつける</button></div>`;
      const [cancel, go] = box.querySelectorAll<HTMLInputElement>('button');
      cancel.onclick = () => { nbSel = null; snd.deduce(false); openNotebook(); };
      go.onclick = () => {
        const ids = nbSel.map(i => S.cards[i].id || ('#' + i)); nbSel = null;
        $('nbook').remove(); contradict(ids);
        $('msgbox').scrollIntoView({ block: 'nearest' }); // つきつけた結果の文を、すぐ読める位置に
      };
    }
    body.appendChild(box);
  }
  const bar = document.createElement('div'); bar.className = 'nb-bar';
  bar.innerHTML = `<label><input type="checkbox" ${only ? 'checked' : ''}> ピン留めだけ</label><span class="cnt">${S.cards.length}枚</span>`;
  bar.querySelector<HTMLInputElement>('input').onchange = e => { nbQ.pinCards = (e.target as HTMLInputElement).checked; openNotebook(); };
  body.appendChild(bar);
  // 章ごとに見出しを付けて並べる（章の順、同じ章の中は手に入れた順）
  const order = Object.keys(D.chapters), rank = c => { const i = order.indexOf(c.c); return i < 0 ? order.length : i; };
  const list = S.cards.filter(c => !only || c.pin).map((c, i) => [c, i]).sort((a, b) => rank(a[0]) - rank(b[0]) || a[1] - b[1]).map(x => x[0]);
  if (!list.length) body.insertAdjacentHTML('beforeend', '<p class="nb-empty">まだ証言カードはありません。大事な証言を聞くと、ここに記録されます。</p>');
  const many = new Set(list.map(c => c.c)).size > 1;
  let lastCh;
  list.forEach(c => {
    if (many && c.c !== lastCh) {
      lastCh = c.c; const C: Partial<ChapterDef> = D.chapters[c.c] || {};
      body.insertAdjacentHTML('beforeend', `<h4 class="nb-ch">${esc([C.label, C.title].filter(Boolean).join('　') || 'そのほか')}</h4>`);
    }
    const el = entryEl(c, () => { c.pin = !c.pin; autosave(); openNotebook(); }, true);
    if (nbSel) {
      const i = S.cards.indexOf(c);
      el.classList.add('selectable'); if (nbSel.includes(i)) el.classList.add('chosen');
      el.onclick = () => {
        const k = nbSel.indexOf(i);
        if (k >= 0) nbSel.splice(k, 1); else if (nbSel.length < 2) nbSel.push(i);
        openNotebook();
      };
    }
    body.appendChild(el);
  });
}
function nbLog(body) {
  const whoSet = [...new Set(S.log.map(speaker).filter(Boolean))];
  const placeSet = [...new Set(S.log.map(e => e.c + '|' + e.l).filter(k => !k.endsWith('|null')))];
  const chSet = [...new Set(S.log.map(e => e.c))];
  const sel = (key, opts, label) => `<select data-k="${key}"><option value="">${label}</option>${opts.map(([v, n]) => `<option value="${esc(v)}" ${nbQ[key] === v ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select>`;
  const bar = document.createElement('div'); bar.className = 'nb-filter';
  bar.innerHTML = `<input type="search" placeholder="ことばで探す" value="${esc(nbQ.q)}">`
    + sel('who', whoSet.map(w => [w, w]), '話した人：すべて')
    + sel('place', placeSet.map(k => { const [c, l] = k.split('|'); return [k, placeName(c, l)]; }), '場所：すべて')
    + (chSet.length > 1 ? sel('ch', chSet.map(c => [c, D.chapters[c].label || D.chapters[c].title || c]), '章：すべて') : '')
    + `<label><input type="checkbox" class="pinonly" ${nbQ.pin ? 'checked' : ''}> ピン留めだけ</label>`;
  body.appendChild(bar);
  const list = document.createElement('div'); body.appendChild(list);
  const draw = () => {
    const q = nbQ.q.trim();
    const hits = [];
    for (let i = S.log.length - 1; i >= 0 && hits.length < 300; i--) {
      const e = S.log[i];
      if (nbQ.who && speaker(e) !== nbQ.who) continue;
      if (nbQ.place && e.c + '|' + e.l !== nbQ.place) continue;
      if (nbQ.ch && e.c !== nbQ.ch) continue;
      if (nbQ.pin && !e.pin) continue;
      if (q && !e.t.includes(q)) continue;
      hits.push(e);
    }
    list.innerHTML = hits.length ? `<div class="cnt">${hits.length}件（新しい順）</div>` : '<p class="nb-empty">見つかりませんでした。</p>';
    hits.forEach(e => list.appendChild(entryEl(e, () => { e.pin = !e.pin; autosave(); draw(); })));
  };
  const s = bar.querySelector<HTMLInputElement>('input[type=search]');
  s.oninput = () => { nbQ.q = s.value; draw(); };
  bar.querySelectorAll<HTMLInputElement>('select').forEach(x => x.onchange = () => { nbQ[x.dataset.k] = x.value; draw(); });
  bar.querySelector<HTMLInputElement>('.pinonly').onchange = e => { nbQ.pin = (e.target as HTMLInputElement).checked; draw(); };
  draw();
}
function nbNotes(body) {
  const ns = S.notes || [];
  body.innerHTML = `<p class="nb-note">${esc(D.notes.lead || '')}（${ns.length}件）</p>` + (ns.length ? '' : '<p class="nb-empty">まだ何も書き留めていない。</p>');
  ns.forEach(n => body.appendChild(entryEl({ ...n, l: null }, () => { n.pin = !n.pin; autosave(); openNotebook(); }, true)));
}
// 資料：doc:id で増える。表や数字を見ながら推理するためのもの（game.json の docs: {id: {title, text}}）
function nbDocs(body) {
  const ds = S.docs || [];
  body.innerHTML = ds.length ? ds.map(k => `<div class="nb-entry doc" data-doc="${k}"><div class="meta">${esc(D.docs[k].title)}</div><div class="txt">${esc(D.docs[k].text)}</div></div>`).join('') : '<p class="nb-empty">まだ資料はありません。</p>';
  if (D.docView) body.querySelectorAll('[data-doc]').forEach(e => e.onclick = () => openDoc(e.dataset.doc));
}
// もちものの説明：game.json の itemInfo: {id: "説明" | [{"if": "条件", "text": "説明"}, …]}（上から最初に合うもの。調べが進むと説明を変えられる）
function itemInfo(i) {
  const v = D.itemInfo && D.itemInfo[i];
  if (!v) return '';
  if (typeof v === 'string') return v;
  const r = v.find(r => cond(r.if)); return r ? r.text : '';
}
// もちものの画像：game.json の itemImg: {アイテムid: "画像名"}（実体は src/item/<画像名>）。無い物は文字だけ
function itemImgSrc(i) {
  const name = D.itemImg && D.itemImg[i];
  return name && D.assets && D.assets.item ? D.assets.item[name] || null : null;
}
function nbItems(body) {
  // 押すと説明が開く（開いたものは、タブを切り替えても開いたまま）
  body.innerHTML = S.items.length ? S.items.map(i => { const t = itemInfo(i), img = itemImgSrc(i);
    const thumb = img ? `<img class="item-thumb" src="${img}" alt="">` : '';
    // 同じ id の資料を持っていれば「全文を読む」（もちもの＝見せる物、資料＝読む文。同じ物が二か所にある理由を、ここでつなぐ）
    const doc = D.docs && D.docs[i] && (S.docs || []).includes(i) ? `<button class="item-doc" data-doc="${esc(i)}">全文を読む</button>` : '';
    return (t || img) ? `<details class="nb-entry item" data-i="${esc(i)}"${nbOpenItems.has(i) ? ' open' : ''}><summary class="txt">${thumb}${esc(D.items[i])}</summary><div class="desc">${img ? `<img class="item-img" src="${img}" alt="">` : ''}${esc(t)}${doc}</div></details>`
             : `<div class="nb-entry"><div class="txt">${esc(D.items[i])}</div></div>`; }).join('') : '<p class="nb-empty">まだ何も持っていない。</p>';
  body.querySelectorAll('details.item').forEach(d => d.addEventListener('toggle', () => { d.open ? nbOpenItems.add(d.dataset.i) : nbOpenItems.delete(d.dataset.i); }));
  body.querySelectorAll('.item-doc').forEach((btn: HTMLElement) => btn.onclick = e => {
    e.preventDefault(); const id = btn.dataset.doc;
    if (D.docView) return openDoc(id);
    openNotebook('docs');                                   // 資料を一覧で見せる作品は、資料のタブの該当の場所へ
    const el = document.querySelector<HTMLElement>(`#nbook [data-doc="${id}"]`);
    if (el) { el.scrollIntoView({ block: 'start' }); el.classList.add('flash'); }
  });
}
const nbOpenItems = new Set();
function nbMemo(body) {
  body.innerHTML = '<p class="nb-note">自分用のメモです。ゲームの進み方には関係しません。</p><textarea id="memo" placeholder="気づいたことを書いておこう"></textarea>';
  const t = body.querySelector('textarea'); t.value = S.memo || '';
  let timer; t.oninput = () => { S.memo = t.value; clearTimeout(timer); timer = setTimeout(autosave, 400); };
}
function nbStory(body) {
  const ids = Object.keys(D.chapters), upto = ids.indexOf(S.chapter);
  const parts = ids.slice(0, upto + 1).map(id => D.chapters[id]).filter(C => C.recap);
  body.innerHTML = parts.length ? parts.map(C => `<div class="nb-entry"><div class="meta">${esc((C.label || '') + ' ' + (C.title || ''))}</div><div class="txt">${esc(C.recap)}</div></div>`).join('') : '<p class="nb-empty">まだ記録はありません。</p>';
}
// 章のはじめと「つづきから」で、その章の「これまでの話」を出す
function showRecap() {
  const C = ch();
  closeModal();
  const m = document.createElement('div'); m.id = 'modal';
  m.innerHTML = `<div class="sheet"><div class="eyebrow">これまでの話</div><h3>${esc((C.label || '') + ' ' + (C.title || ''))}</h3><p class="recap">${esc(C.recap)}</p></div>`;
  const b = document.createElement('button'); b.className = 'big primary'; b.textContent = 'つづける'; b.style.width = '100%';
  b.onclick = closeModal; m.firstChild.appendChild(b);
  document.body.appendChild(m);
}

