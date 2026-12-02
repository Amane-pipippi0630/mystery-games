// ---------- デバッグ：進み具合のフローチャート ----------
// URL に ?debug をつけたときだけ。章のデータから「何をすると → 何が手に入り → 何が開くか」を段階に分けて描く
const DEBUG = /[?&]debug\b/.test(location.search);
function flowGraph(cid) {
  const C = D.chapters[cid], cur = !!S && cid === S.chapter;
  const nodes = [], res = {};   // res: 資源（フラグ・もちもの・証言カード・場所）→ それを生む行動
  const locOf = o => Object.entries(C.locations).find(([, L]) => L.objs && o in L.objs);
  const pick = (r, v) => (r && r[v]) || [];
  // 条件のうち「そろうと進む」もの（! のついていないもの）
  const needs = src => {
    const out = [];
    if (!src) return out;
    const re = /(!?)\s*([a-z]+):([A-Za-z0-9_\-]+)(?:\s*(>=|<=|==|!=|>|<)\s*(-?\d+))?/g; let m;
    while ((m = re.exec(src))) {
      const [, neg, k, n, op, num] = m;
      if (neg || !['flag', 'has', 'var'].includes(k)) continue;
      if (k !== 'var') { out.push((k === 'has' ? 'item' : k) + ':' + n); continue; }
      // 数（何日目など）は「その値まで進んだか」で見る。小さいほう・ちがう値の条件は進みではないので数えない
      if (!op) out.push('var:' + n);
      else if (op === '==' || op === '>=') { if (+num > 0) out.push('var:' + n + '=' + num); }
      else if (op === '>') out.push('var:' + n + '=' + (+num + 1));
    }
    return out;
  };
  const gives = r => {
    const g = [];
    for (const e of (r && r.do) || []) {
      const i = e.indexOf(':'), k = e.slice(0, i), a = e.slice(i + 1);
      if (k === 'flag') g.push('flag:' + a);
      else if (k === 'give') g.push('item:' + a);
      else if (k === 'set') { const [n, v] = a.split('='); if (+v > 0) g.push('var:' + n + '=' + v); }
      else if (k === 'inc') g.push('var:' + a);
      else if (k === 'doc') g.push('doc:' + a);
      else if (['event', 'puzzle', 'choice', 'search', 'board'].includes(k)) g.push('go:' + k + ':' + a);
      else if (k === 'chapter' || k === 'ending') g.push(k + ':' + a);
    }
    if (r && r.cardId) g.push('card:' + r.cardId);
    return g;
  };
  const add = (kind, label, r?, extra: any = {}) => {
    const g = (extra.gives || []).concat(gives(r));
    if (!g.length && !extra.keep) return;
    const n = { id: nodes.length, kind, label, text: (r && (r.text || r.card)) || '', need: needs(r && r.if).concat(extra.need || []), gives: g, rule: r, loc: extra.loc, p: extra.p, target: extra.target };
    nodes.push(n);
    g.forEach(x => { (res[x] = res[x] || []).push(n.id); });
  };
  // ルールの配列は、前のルールに当てはまらなかったときだけ次へ進む。
  // 前に「var:day==1」「var:day==2」だけのルールがあれば、後ろのルールは「3日目から」と読む
  const implied = (arr, i) => {
    const ex = {}, out = [];
    arr.slice(0, i).forEach(r => {
      const m = r && r.if && r.if.trim().match(/^var:([A-Za-z0-9_\-]+)\s*(==|<=|<)\s*(\d+)$/);
      if (!m) return;
      const [, n, op, v] = m; (ex[n] = ex[n] || new Set());
      if (op === '==') ex[n].add(+v); else for (let k = 0; k <= (op === '<=' ? +v : +v - 1); k++) ex[n].add(k);
    });
    for (const n in ex) { let L = 1; while (ex[n].has(L)) L++; if (L > 1) out.push('var:' + n + '=' + L); }
    return out;
  };
  const each = (e, fn) => { if (e == null || typeof e === 'string') return; if (Array.isArray(e)) e.forEach((r, i) => fn(r, implied(e, i))); else if (e.seq) e.seq.forEach(r => fn(r, [])); else fn(e, []); };
  const locNeed = l => (C.locations[l] && C.locations[l].unlock ? needs(C.locations[l].unlock) : []);
  const whereP = p => Object.keys(C.locations).filter(l => (C.locations[l].people || []).some(x => (typeof x === 'string' ? x : x.id) === p));
  // 章のはじめ・きっかけ・移動したとき
  if (C.start && C.start.do) add('start', '章のはじめ', C.start);
  (C.triggers || []).forEach(r => add('trigger', '条件がそろうと', r));
  (C.onMove || []).forEach(r => add('trigger', '移動したとき', r));
  // 聞く
  // その場所にその人がいる条件（"people": [{"id": ..., "if": ...}]）
  // （どこかに条件なしでいる人は、条件なしとみなす）
  const presentIf = p => {
    let c = null;
    for (const L of Object.values(C.locations)) for (const x of L.people || []) {
      if (x === p || (typeof x !== 'string' && x.id === p && !x.if)) return null;
      if (typeof x !== 'string' && x.id === p && !c) c = x.if;
    }
    return c;
  };
  // 今できるか：「ここにいる（here:）」は、行けば満たせるので満たしているとみなす
  const condAny = src => { try { return cond(String(src).replace(/here:[A-Za-z0-9_\-]+/g, 'true')); } catch (e) { return false; } };
  Object.entries(C.talk || {}).forEach(([p, e]) => {
    const ls = whereP(p), pi = presentIf(p), ln = (ls.length === 1 ? locNeed(ls[0]) : []).concat(needs(pi));
    if (e && e.topics) Object.entries(e.topics).forEach(([t, te]) => each(te, (r, im) => add('talk', `聞く：${short(p)}（${(D.topics && D.topics[t]) || t}）`, r, { need: ln.concat(im), loc: ls[0], p })));
    else each(e, (r, im) => add('talk', `聞く：${short(p)}`, r, { need: ln.concat(im), loc: ls[0], p }));
  });
  // 調べる
  Object.entries(C.look || {}).forEach(([o, e]) => {
    const L = locOf(o), name = L ? objName(L[1].objs[o]) : o;
    each(e, (r, im) => add('look', `調べる：${name}${L ? '（' + L[1].name + '）' : ''}`, r, { need: (L ? locNeed(L[0]) : []).concat(im), loc: L && L[0] }));
  });
  // 見せる
  Object.entries(C.show || {}).forEach(([it, byP]) => Object.entries(byP || {}).forEach(([p, e]) => each(e, (r, im) => add('show', `見せる：${(D.items && D.items[it]) || it} → ${short(p)}`, r, { need: ['item:' + it].concat(im), p }))));
  // 矛盾
  (C.contradictions || []).forEach(x => add('contra', `矛盾をつく：${x.p ? short(x.p) : ''}`, x, { need: (x.pairs || [])[0] ? x.pairs[0].map(c => 'card:' + c) : [], gives: ['flag:contra_' + x.id], keep: true }));
  // 謎・問い・検索・推理ボード・イベント（ほかの行動から開く）
  Object.entries<any>(C.puzzles || {}).forEach(([id, P]) => add('puzzle', `謎：${P.label || id}`, P.success, { target: 'go:puzzle:' + id, keep: true }));
  Object.entries(C.choices || {}).forEach(([id, Q]) => (Q.options || []).filter(o => !(o.do || []).some(d => d === 'miss' || d.startsWith('choice:'))).forEach(o => add('choice', `選ぶ：${Q.label || id}「${o.label}」`, o, { target: 'go:choice:' + id, keep: true })));
  Object.entries<any>(C.searches || {}).forEach(([id, Q]) => (Q.entries || []).forEach(en => add('search', `検索：${Q.label || id}「${(en.keys || [])[0] || ''}」`, en, { target: 'go:search:' + id, keep: true })));
  Object.entries<any>(C.boards || {}).forEach(([id, B]) => add('board', `推理ボード：${B.title || id}`, B.success, { target: 'go:board:' + id, keep: true }));
  Object.entries(C.events || {}).forEach(([id, E]) => add('event', `イベント：${(E.pages[0] || '').replace(/\s+/g, ' ').slice(0, 18)}…`, E, { target: 'go:event:' + id, keep: true }));
  // 開くもの（go:）は、それを開く行動を「必要」にする
  nodes.forEach(n => { if (n.target) n.need.push(n.target); });
  // 段階：必要なものを生む行動の、いちばん深い段階 + 1
  const lv = {};
  const level = (n, stack = new Set()) => {
    if (n.id in lv) return lv[n.id];
    if (stack.has(n.id)) return 0;
    stack.add(n.id);
    let L = 0;
    n.need.forEach(x => (res[x] || []).forEach(j => { if (j !== n.id) L = Math.max(L, level(nodes[j], stack) + 1); }));
    stack.delete(n.id);
    return (lv[n.id] = L);
  };
  nodes.forEach(n => level(n));
  // いまの章なら、済んだ・今できる・まだ を決める
  const have = x => {
    const [k, a] = [x.slice(0, x.indexOf(':')), x.slice(x.indexOf(':') + 1)];
    if (k === 'flag') return !!S.f[a];
    if (k === 'item') return S.items.includes(a);
    if (k === 'var') { const [n, v] = a.split('='); return (S.v[n] || 0) >= (v === undefined ? 1 : +v); }
    if (k === 'card') return S.cards.some(c => c.id === a);
    if (k === 'doc') return (S.docs || []).includes(a);
    if (k === 'go') return (res[x] || []).some(j => done(nodes[j]));
    return false;
  };
  const doneMemo = {};
  const done = n => {
    if (n.id in doneMemo) return doneMemo[n.id];
    doneMemo[n.id] = false;
    const real = n.gives.filter(g => !g.startsWith('chapter:') && !g.startsWith('ending:'));
    return (doneMemo[n.id] = real.length > 0 && real.every(have));
  };
  nodes.forEach(n => {
    n.level = lv[n.id];
    if (!cur) { n.st = ''; return; }
    if (done(n)) n.st = 'done';
    else {
      let ok = n.need.every(have);
      if (ok && n.rule && n.rule.if) ok = condAny(n.rule.if);
      if (ok && n.kind === 'talk' && n.p) ok = Object.entries(C.locations).some(([l, L]) => (L.people || []).some(x => x === n.p || (typeof x !== 'string' && x.id === n.p && (!x.if || condAny(x.if)))) && condAny(L.unlock));
      else if (ok && n.loc && C.locations[n.loc].unlock) ok = condAny(C.locations[n.loc].unlock);
      n.st = ok ? 'now' : 'wait';
    }
  });
  return { nodes, res };
}
const flowWord = x => {
  const i = x.indexOf(':'), k = x.slice(0, i), a = x.slice(i + 1);
  if (k === 'flag') return a.startsWith('contra_') ? '矛盾' : 'フラグ ' + a;
  if (k === 'item') return 'もちもの「' + ((D.items && D.items[a]) || a) + '」';
  if (k === 'card') return '証言カード ' + a;
  if (k === 'doc') return '資料「' + ((D.docs && D.docs[a] && D.docs[a].title) || a) + '」';
  if (k === 'var') { const [n, v] = a.split('='); return v === undefined ? '数 ' + n : n + ' が ' + v + ' に'; }
  if (k === 'chapter') return '次の章へ';
  if (k === 'ending') return 'エンディング';
  if (k === 'go') return ({ event: 'イベント', puzzle: '謎', choice: '問い', search: '検索', board: '推理ボード' })[a.split(':')[0]] + 'が開く';
  return x;
};
function openFlow(cid = S.chapter) {
  const old = $('flow'); if (old) old.remove();
  const { nodes, res } = flowGraph(cid);
  const m = document.createElement('div'); m.id = 'flow';
  const lvls = [...new Set(nodes.map(n => n.level))].sort((a, b) => a - b);
  const count = st => nodes.filter(n => n.st === st).length;
  const cur = cid === S.chapter;
  m.innerHTML = `<div class="fl-head"><b>進み具合</b><select aria-label="章">${Object.entries(D.chapters).map(([k, C]) => `<option value="${k}"${k === cid ? ' selected' : ''}>${esc(C.label || k)} ${esc(C.title || '')}${k === S.chapter ? '（いま）' : ''}</option>`).join('')}</select><button class="fl-x" aria-label="とじる">×</button></div>
    <div class="fl-legend">${cur ? `<span class="done">済 ${count('done')}</span><span class="now">今できる ${count('now')}</span><span class="wait">まだ ${count('wait')}</span><label><input type="checkbox" class="fl-hide"> 済を隠す</label>` : '<span>いまの章ではないので、進み具合の色分けはありません</span>'}</div>
    <p class="fl-tip">上の段階から下へ進みます。押すと、その行動に必要なもの（上流）と、それで開くもの（下流）が光ります。</p>
    <div class="fl-cols">${lvls.map(L => `<div class="fl-col"><div class="fl-lv">段階 ${L + 1}</div>${nodes.filter(n => n.level === L).map(n => `<button class="fl-n ${n.st}" data-id="${n.id}"><span class="k">${esc(n.label)}</span>${n.text ? `<span class="t">${esc(n.text.replace(/\s+/g, ' ').slice(0, 40))}${n.text.length > 40 ? '…' : ''}</span>` : ''}<span class="g">→ ${esc([...new Set(n.gives.map(flowWord))].join('、'))}</span></button>`).join('')}</div>`).join('')}</div>`;
  document.body.appendChild(m);
  m.querySelector<HTMLInputElement>('.fl-x').onclick = () => m.remove();
  m.querySelector<HTMLInputElement>('select').onchange = e => openFlow((e.target as HTMLSelectElement).value);
  const hide = m.querySelector<HTMLInputElement>('.fl-hide');
  if (hide) hide.onchange = () => m.classList.toggle('hide-done', hide.checked);
  // 押した行動の上流・下流を光らせる
  const up = id => { const s = new Set(), go = i => nodes[i].need.forEach(x => (res[x] || []).forEach(j => { if (!s.has(j)) { s.add(j); go(j); } })); go(id); return s; };
  const down = id => { const s = new Set(), go = i => nodes[i].gives.forEach(x => nodes.forEach(n => { if (n.need.includes(x) && !s.has(n.id)) { s.add(n.id); go(n.id); } })); go(id); return s; };
  m.querySelectorAll<HTMLInputElement>('.fl-n').forEach(b => b.onclick = () => {
    const id = +b.dataset.id, u = up(id), d = down(id), on = b.classList.contains('sel');
    m.querySelectorAll<HTMLInputElement>('.fl-n').forEach(x => x.classList.remove('sel', 'up', 'down', 'dim'));
    if (on) return;
    m.querySelectorAll<HTMLInputElement>('.fl-n').forEach(x => { const i = +x.dataset.id; x.classList.add(i === id ? 'sel' : u.has(i) ? 'up' : d.has(i) ? 'down' : 'dim'); });
  });
}

