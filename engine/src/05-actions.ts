// ---------- 行動 ----------
function main() {
  if (S.done || SIM) return;
  if (docQueue.length) return flushDocs(main);
  snd.deduce(false);
  const cmds = [['移動', moveMenu], ['聞く', askMenu], ['調べる', lookMenu], ['見せる', showMenu]];
  if (usesPhone()) cmds.push(['電話', phoneMenu]);   // 電話を使う作品では、ボタンの位置が変わらないよう、どの場面でも出す
  if (ch().think) cmds.push(['考える', think]);
  if (ch().accuse) cmds.push(['推理', accuseMenu]);
  cmds.push([nbLabel(), () => openNotebook(), 'nb main']);
  btns(cmds);
  updateNbBadge();
}
// 行けるようになった場所は、エンジンが自動で知らせる（シナリオに toast を書かなくてよい）
const openLocs = () => Object.keys(ch().locations).filter(k => avail(k));
let openBefore = null;
function act(rule, meta?) {
  S.v.turns = (S.v.turns || 0) + 1;
  pending = {};
  openBefore = openLocs();
  actSaid = !!(rule && rule.text);
  if (rule) { run(rule.do); if (rule.text) say(rule.text, meta); if (rule.card) addCard(rule, meta); if (rule.note) addNote(rule, meta); }
  after();
}
// 取材ノート：ルールに "note": "要約" を付けると、伝記の取材メモとして残る
function addNote(rule, meta) {
  if (!S.notes) S.notes = [];
  if (S.notes.some(n => n.t === rule.note)) return;
  S.notes.push({ c: S.chapter, p: (meta && meta.p) || null, t: rule.note });
  S.v.notes = S.notes.length;
  toast('取材ノートに書き留めた'); snd.se('note');
}
// 証言カード：ルールに "card": true（その文をそのまま）か "card": "要約" を付けると記録される
function addCard(rule, meta?) {
  const t = typeof rule.card === 'string' ? rule.card : rule.text;
  if (S.cards.some(c => c.t === t)) return;
  S.cards.push({ id: rule.cardId || null, c: S.chapter, l: S.loc, p: (meta && meta.p) || null, t, pin: false });
  toast('証言カードに記録した'); snd.se('note');
  updateNbBadge();
}
// 文を出した直後に場面・問い・謎へ移るときは、「つぎへ」をはさんで文を読めるようにする
// （まちがえて選び直すときは、返事と選択肢を一緒に出したいので、はさまない）
let actSaid = false;
// 聞いたあとは同じ人の話題（話題のない人なら「だれに聞く？」）に、調べたあとは「何を調べる？」に戻る。毎回押し直さなくてよい
let backTo = null;
function resumeMenu(rs) {
  if (!rs || SIM || S.done) return main();
  snd.deduce(false);
  if (rs === 'look') return objsHere().length ? lookMenu() : main();
  const ps = talkFrom === 'phone' ? callable() : here();
  if (rs.startsWith('topic:')) {
    const who = rs.slice(6);
    if (ps.includes(who) && (topicsOf(who) || []).length) return talk(who);
  }
  if (ps.length) return talkFrom === 'phone' ? phoneMenu() : askMenu();
  main();
}
function after() {
  const p = pending; pending = {};
  const rs = backTo; backTo = null;
  const said = actSaid && !SIM; actSaid = false;
  const gate = (id, fn) => (said && (id === null || reask !== id)) ? nextBtn(fn) : fn();
  if (openBefore) {
    const now = openLocs().filter(k => !openBefore.includes(k) && k !== p.goto);   // 連れていかれた場所は知らせない
    if (now.length) toast(now.map(k => ch().locations[k].name).join('・') + 'に行けるようになった');
    openBefore = null;
  }
  if (p.goto) { S.loc = p.goto; renderScene(); }
  // 自動の進行：条件がそろったトリガーを1つだけ動かす（トリガーには once 用のフラグを do に入れておく）
  if (!p.event && !p.ending && !p.chapter && !p.puzzle && !p.choice && !p.search) {
    const t = (ch().triggers || []).find(r => cond(r.if));
    if (t) { pending = {}; run(t.do); Object.assign(p, pending); pending = {}; }
  }
  // ステップ制：必須がそろって、決めた場所へ移ったら（場所の指定がなければ、そろった時点で）次のステップへ
  const moved = justMoved; justMoved = false;
  if (!p.event && !p.ending && !p.chapter && !p.puzzle && !p.choice && !p.search) {
    const st = curStep();
    if (st && cond(st.need) && (!st.at || (moved && S.loc === st.at))) {
      const sk = 'semiask:' + S.chapter + ':' + st.id;
      if (!SIM && st.semi && !cond(st.semi) && !S.seq[sk]) {
        S.seq[sk] = 1; autosave();
        // 「もう少し聞く」：場所の指定がないステップは、準必須がそろうか、助手に相談するまで待つ（2）。指定があれば、もう一度その場所へ移れば進む
        const ask = () => { say(st.semiAsk || ch().semiAsk || D.semiAsk || 'まだ聞けそうな話がありそうだ。…先へ進む？', { p: AS() || null }); btns([['進む', () => { pending = {}; nextStep(st); actSaid = false; after(); }, 'primary'], ['もう少し聞く', () => { if (!st.at) S.seq[sk] = 2; autosave(); main(); }]], null, 'list'); };
        return said ? nextBtn(ask) : ask();
      }
      if (SIM || !(S.seq[sk] === 2 && st.semi && !cond(st.semi))) { pending = {}; nextStep(st); Object.assign(p, pending); pending = {}; }
    }
  }
  autosave();
  if (p.event) return gate(null, () => playEvent(p.event));
  if (SIM && p.puzzle) { S.simPuzzle = p.puzzle; return; }
  if (SIM && p.board) { S.simBoard = p.board; return; }
  if (!p.choice && !p.search) reask = null;
  if (SIM && p.search) { S.simSearch = p.search; return; }
  if (p.search) return gate(p.search, () => openSearch(p.search));
  if (SIM && p.choice) { S.simChoice = p.choice; return; }
  if (p.choice) return gate(p.choice, () => openChoice(p.choice));
  if (p.board) return gate(null, () => openBoard(p.board));
  if (SIM && (p.ending || p.chapter)) { S.simEnd = p.ending ? 'ending:' + p.ending : 'chapter:' + p.chapter; return; }
  if (p.puzzle) return gate(null, () => openPuzzle(p.puzzle));
  if (p.ending) return nextBtn(() => ending(p.ending));
  if (p.chapter) return nextBtn(() => startChapter(p.chapter));
  // talkPause：聞く・調べる・見せるの返事のあとは、イベントと同じ「文＋つぎへ」で読ませてから元のボタンに戻す（長い台詞でボタンが押し出されないように）
  if (said && D.talkPause) return nextBtn(() => { $('msgbox').classList.add('rest'); resumeMenu(rs); });   // 読み終えたら文の枠を閉じ、ボタンを元の位置に
  resumeMenu(rs);
}
const avail = id => cond(ch().locations[id].unlock);
function moveMenu() {
  const ids = Object.keys(ch().locations).filter(k => k !== S.loc && avail(k));
  btns([...ids.map(k => [ch().locations[k].name, () => moveTo(k)]), back], 'どこへ行く？');
}
let justMoved = false;   // ステップ制：場所への移動をきっかけにステップが進む
function moveTo(id) {
  snd.se('step'); justMoved = true;
  S.loc = id; S.v.turns = (S.v.turns || 0) + 1; pending = {}; openBefore = openLocs();
  runAll(ch().onMove);
  renderScene();
  const r = resolve(loc().arrive, 'arrive:' + id);
  if (r) { run(r.do); say(r.text); if (r.card) addCard(r); }   // 着いたときの文でも証言カードを残せる
  // カードが出る到着の文や "pause": true の到着の文は、読み終えるまでほかのボタンを出さない（話を聞いたときと同じ「文＋つぎへ」）
  if (r && (r.card || r.pause)) actSaid = true;
  after();
}
// 話した回数：talk:人物 は全章の合計（推理で選べる人に使う）、talkc:章:人物 はその章の回数（talked: 条件に使う）
function bumpTalk(p) {
  S.seq['talk:' + p] = (S.seq['talk:' + p] || 0) + 1;
  const k = 'talkc:' + S.chapter + ':' + p; S.seq[k] = (S.seq[k] || 0) + 1;
}
// まだ聞いていない大事な話があるか（次に返ってくる文が証言カードになるもので、まだ一度も表示されていなければ「ある」）
function peekEntry(e, key) {
  if (e == null) return null;
  if (typeof e === 'string') return { text: e };
  if (Array.isArray(e)) return e.find(r => cond(r.if)) || null;
  if (e.seq) return e.seq[Math.min(S.seq[S.chapter + '|' + key] || 0, e.seq.length - 1)];
  return cond(e.if) ? e : null;
}
const peekTalk = p => peekEntry((ch().talk || {})[p], 'talk:' + p);
// 話題ごとの会話：talk の値を {"topics": {話題id: 返事}} にすると、聞くときに話題を選べる
const topicsOf = p => { const e = (ch().talk || {})[p]; return e && e.topics ? Object.keys(e.topics).filter(t => peekEntry(e.topics[t], 'talk:' + p + ':' + t)) : null; };
function hasNewTalk(p, heard) {
  const e = (ch().talk || {})[p];
  const rs = e && e.topics ? Object.keys(e.topics).map(t => peekEntry(e.topics[t], 'talk:' + p + ':' + t)) : [peekTalk(p)];
  return rs.some(r => r && r.text && r.card && !heard.has(r.text));
}
const heardSet = () => new Set(S.log.map(e => e.t));
// 聞いている途中でも手帳を開けるようにする（増えた証言カードの数も見える）
// 電話：章の "phone": {人: 条件} に書いた人は、その場にいなくても「電話」から話せる（名前の札には出さない）
const usesPhone = () => Object.values(D.chapters).some(C => C && C.phone);
const callable = () => Object.entries(ch().phone || {}).filter(([, c]) => cond(c)).map(([p]) => p);
let talkFrom = 'ask';
function phoneMenu() {
  talkFrom = 'phone';
  const ps = callable();
  if (!ps.length) { say('いまは、電話をかける用事がない。'); return main(); }
  btns([...ps.map(p => [person(p).name, () => talk(p)]), nbB(), back], 'だれに電話する？'); updateNbBadge();
}
function askMenu() { talkFrom = 'ask'; btns([...here().map(p => [person(p).name, () => talk(p)]), nbB(), back], 'だれに聞く？'); updateNbBadge(); }
// 助手（game.json の assistant）に聞くと、この場所でまだ大事な話を聞いていない人を教えてくれる
function assistantHint(tmpl?) {
  const sh = stepHint();
  if (sh) return sh;
  const heard = heardSet();
  // 同じ人の聞き残しを教えるのは、その章で1回だけ（2回目からはふだんのヒントに進む）
  const q = here().find(p => p !== AS() && hasNewTalk(p, heard) && !S.seq['ahint:' + S.chapter + ':' + p]);
  if (!q) return lookHint(heard);
  S.seq['ahint:' + S.chapter + ':' + q] = 1;
  return { text: fmt(tmpl || ch().assistantHint || D.assistantHint || '{name}さん、まだ何か知っていそうですよ。', { name: short(q) }) };
}
// lookHint（game.json）：この場所で、まだ読んでいない「調べる」の文がある物を教える（"optional": true の物は除く）。同じ物は章で1回だけ
function lookHint(heard) {
  const tmpl = ch().lookHint || D.lookHint;
  if (!tmpl) return null;
  const peek = v => Array.isArray(v) ? v.find(r => cond(r.if)) : (v && v.seq ? v.seq[0] : v);
  const hit = objsHere().find(([o]) => {
    const v = (ch().look || {})[o], r = peek(v);
    return r && r.text && !(v.optional || r.optional) && !heard.has(r.text) && !S.seq['lhint:' + S.chapter + ':' + o];
  });
  if (!hit) return null;
  S.seq['lhint:' + S.chapter + ':' + hit[0]] = 1;
  return { text: fmt(tmpl, { name: objName(hit[1]) }) };
}
function talk(p) {
  const e = (ch().talk || {})[p], key = 'talk:' + p;
  const hint = p === AS() && !(e && e.topics) ? assistantHint() : null;
  if (hint) { bumpTalk(p); S.v.hints = (S.v.hints || 0) + 1; backTo = 'ask'; return act(hint, { p }); }
  if (e && e.topics) {
    const ts = topicsOf(p);
    btns([...ts.map(t => [(D.topics && D.topics[t]) || t, () => talkTopic(p, t), doneCls(p === AS() && t === HT() ? null : peekEntry(e.topics[t], 'talk:' + p + ':' + t))]), nbB(), ['もどる', talkFrom === 'phone' ? phoneMenu : askMenu, 'back']], person(p).name + (talkFrom === 'phone' ? 'と、何を話す？' : 'に、何を聞く？'));
    return updateNbBadge();
  }
  backTo = 'ask';
  if (tieredHint(e, p, key)) return;
  const r = resolve(e, key);
  bumpTalk(p);
  act(r || { text: fmt(ch().talkDefault || D.talkDefault || '{name}は、何も話してくれない。', { name: short(p) }) }, { p });
}
// 段階式のヒント：ルールに "hints": [ぼかした文, …, はっきりした文] を書くと、同じ段階で聞くたびに次の文になる
function tieredHint(e, p, key) {
  if (!Array.isArray(e)) return false;
  const i = e.findIndex(r => cond(r.if)), r = e[i];
  if (!r || !r.hints) return false;
  const hk = 'hint:' + S.chapter + ':' + key + ':' + i, lv = S.seq[hk] || 0;
  S.seq[hk] = lv + 1; bumpTalk(p);
  S.v.hints = (S.v.hints || 0) + 1;
  act({ text: r.hints[Math.min(lv, r.hints.length - 1)], do: r.do }, { p });
  return true;
}
function talkTopic(p, t) {
  const e = ch().talk[p].topics[t], key = 'talk:' + p + ':' + t;
  backTo = 'topic:' + p;
  if (p === AS() && t === HT()) {
    const h = assistantHint();
    if (h) { bumpTalk(p); S.v.hints = (S.v.hints || 0) + 1; return act(h, { p }); }
  }
  if (tieredHint(e, p, key)) return;
  const r = resolve(e, key);
  bumpTalk(p);
  act(r || { text: fmt(ch().talkDefault || D.talkDefault || '{name}は、何も話してくれない。', { name: short(p) }) }, { p });
}
// 調べられる物。"objs" の値は名前か {"name": ..., "if": 条件}（条件が合わないあいだは一覧に出さない。運び出した遺体など）
const objName = v => (typeof v === 'string' ? v : v.name);
const objsHere = () => Object.entries(loc().objs || {}).filter(([, v]) => typeof v === 'string' || !v.if || cond(v.if));
function lookMenu() { btns([...objsHere().map(([o, v]) => [objName(v), () => look(o), doneCls(peekEntry((ch().look || {})[o], 'look:' + S.loc + ':' + o))]), nbB(), back], '何を調べる？'); updateNbBadge(); }
// doneMarks（game.json）：次に出る文をもう読んだ話題・調べ物に「済」を付けて淡くする（押せる。中身が変われば外れる）
function doneCls(r) { return D.doneMarks && r && r.text && heardSet().has(r.text) ? 'done' : undefined; }
// 調べたあとも「何を調べる？」に残る
function look(o) {
  backTo = 'look';
  const r = resolve((ch().look || {})[o], 'look:' + S.loc + ':' + o);
  act(r || { text: '特に変わったところはない。' });
}
function showMenu() {
  if (!S.items.length) { say('見せるものを何も持っていない。'); return; }
  btns([...S.items.map(i => [D.items[i], () => {
    btns([...here().map(p => [person(p).name, () => showTo(i, p)]), ['もどる', showMenu, 'back']], D.items[i] + 'をだれに見せる？');
  }]), back], '何を見せる？');
}
function showTo(i, p) {
  const r = resolve(((ch().show || {})[p] || {})[i], 'show:' + p + ':' + i);
  act(r || { text: fmt(ch().showDefault || D.showDefault || '{name}は、特に心当たりがないようだ。', { name: short(p) }) }, { p });
}
const accusable = () => ch().accuse.suspects.filter(p => (S.seq['talk:' + p] || 0) > 0);
function accuseMenu() {
  snd.deduce(true);
  const A = ch().accuse;
  // 一度でも話を聞いた人だけが選べる
  const list = accusable();
  if (!list.length) { say(A.noneText || 'まだ、だれにも話を聞いていない。'); return; }
  btns([...list.map(p => [short(p), () => accuse(p)]), back], A.prompt || '犯人はだれだ？');
}
function accuse(p) {
  const A = ch().accuse;
  if (p === A.culprit) {
    const miss = (A.required || []).filter(x => !cond(x.if)).map(x => '・' + x.label);
    if (miss.length) return act({ text: fmt(A.missingText, { missing: miss.join('\n'), name: short(p) }) });
    autosave();
    if (A.do) return act({ text: A.successText, do: A.do });   // 例：第8章の解決編へ（chapter:ch8）
    if (SIM) { S.simEnd = 'ending:' + A.ending; return; }
    return ending(A.ending);
  }
  act(resolve((A.wrong || {})[p], 'accuse:' + p) || { text: A.wrongDefault || 'ちがうようだ。', do: ['miss'] });
}

// ---------- イベント（何ページか続けて見せる場面） ----------
// 章の events: {id: {bg, place, pages: [文...], do: [最後に行う効果]}}
function playEvent(id) {
  const E = ch().events[id];
  if (SIM) { E.pages.forEach(t => say(t)); pending = {}; openBefore = openLocs(); run(E.do); return after(); }
  if (E.bg || E.place) setScene('bg' in E ? E.bg : bgOf(loc().bg), E.place || loc().name, ch().label || '現在地');   // "bg": null で絵なし（暗い画面）
  if (E.place && E.place !== loc().name) $('here').innerHTML = '';   // ほかの場所の場面では、いまの場所の人の名札を出さない
  if (E.hush) snd.hush(typeof E.hush === 'number' ? E.hush : undefined);
  if ('bgm' in E) snd.bgm(E.bgm);   // null なら、そのイベントのあいだ曲を止める
  if ('amb' in E) snd.amb(E.amb);
  let k = 0;
  const next = () => {
    if (k < E.pages.length) { say(E.pages[k++]); nextBtn(next); return; }
    if ('bgm' in E && !E.bgmKeep) snd.bgm(chapterBgm());
    if (E.bgmKeep) bgmHeld = true;
    pending = {}; openBefore = openLocs(); run(E.do);
    // 次に終わり・章・絵のあるイベントが来るなら、場所の絵に一度戻さない（戻すと、つぎへを待つあいだ前の場所の絵が見える）
    const nx = pending.event && ch().events[pending.event];
    renderScene(!!(pending.ending || pending.chapter || (nx && 'bg' in nx))); after();
  };
  next();
}

// ---------- 考える（助手のいない章のヒント） ----------
// 章の think：ルール（hints も使える）。まず「まだ話を聞いていない人」を thinkHint の文で教え、なければ think の文
function think() {
  const h = assistantHint(ch().thinkHint);
  if (h) { S.v.hints = (S.v.hints || 0) + 1; return act(h); }
  const e = ch().think;
  if (Array.isArray(e)) {
    const i = e.findIndex(r => cond(r.if)), r = e[i];
    if (r && r.hints) {
      const hk = 'hint:' + S.chapter + ':think:' + i, lv = S.seq[hk] || 0;
      S.seq[hk] = lv + 1; S.v.hints = (S.v.hints || 0) + 1;
      return act({ text: r.hints[Math.min(lv, r.hints.length - 1)], do: r.do });
    }
  }
  act(resolve(e, 'think') || { text: '…いまは、考えがまとまらない。' });
}

// ---------- 選択式の問い ----------
// 章の choices: {id: {prompt, label, options: [{label, text, do, ...ルール}]}}。選んだ選択肢のルールを行う
// まちがいの選択肢は do に "miss" と "choice:同じid" を入れると、もう一度選び直しになる
function openChoice(id) {
  snd.deduce(true);
  const Q = ch().choices[id];
  // 選び直しのときは、まちがいの返事を残したまま選択肢だけ出す
  if (Q.prompt && reask !== id) say(Q.prompt, { nolog: true });
  reask = null;
  // 選ぶ前に手帳（資料・証言カード）を見返せる
  btns([...Q.options.map((o, i) => [o.label, () => choose(id, i)]), nbB()], Q.label || '選ぶ');
}
let reask = null;
function choose(id, i) {
  S.simChoice = null; reask = id;
  const o = ch().choices[id].options[i];
  act(o);
}

// ---------- 記事の検索 ----------
// 章の searches: {id: {label, prompt, placeholder, entries: [{keys: [ことば...], ...ルール}], none}}。効果 search:id で出す
// 入力した言葉に keys のどれかが含まれていれば、そのルールを行う（最初に当たったもの。if も使える）
// 空白を無視し、全角を半角にそろえ、数字の頭の0を取る（「10月08日」→「10月8日」）
const norm = t => String(t).normalize('NFKC').replace(/\s/g, '').replace(/(^|\D)0+(?=\d)/g, '$1');
function searchAnswer(id, q) {
  const Q = ch().searches[id]; S.simSearch = null;
  // 見つからないときは、その返事を残したまま入力欄を出し直す
  if (!norm(q)) { reask = id; return act({ text: Q.empty || '何も入力していない。', do: ['search:' + id] }); }
  S.v.searches = (S.v.searches || 0) + 1;
  const hit = Q.entries.find(e => cond(e.if) && e.keys.some(k => norm(q).includes(norm(k))));
  if (hit) return act(hit);
  reask = id; act({ text: fmt(Q.none || '「{q}」の記事は見つからなかった。', { q }), do: ['search:' + id] });
}
function openSearch(id) {
  snd.deduce(true);
  const Q = ch().searches[id];
  if (Q.prompt && reask !== id) say(Q.prompt, { nolog: true });
  reask = null;
  const c = $('cmd'); c.innerHTML = ''; c.className = 'list';
  c.insertAdjacentHTML('beforeend', `<div class="label">${esc(Q.label || 'ことばで探す')}</div><input id="sq" type="search" enterkeyhint="search" placeholder="${esc(Q.placeholder || '例：会社の名前')}" autocomplete="off">`);
  const go = () => searchAnswer(id, $('sq').value);
  $('sq').onkeydown = e => { if (e.key === 'Enter') go(); };
  const sb = btn('探す', go, 'primary'); sb.onclick = go; c.appendChild(sb);
  const f = document.createElement('div'); f.className = 'foot';
  f.appendChild(btn(...(nbB() as [string, () => void, string]))); f.appendChild(btn('やめる', () => main(), 'back')); c.appendChild(f);
}

// ---------- 謎解き（番号入力） ----------
function openPuzzle(id) {
  snd.deduce(true);
  const P = ch().puzzles[id]; let code = '';
  const disp = () => fmt(P.display, { code: code.padEnd(P.length, '＊') });
  say(P.prompt + '\n' + disp());
  const draw = () => btns([...'1234567890'.split('').map(d => [d, () => {
    code += d;
    if (code.length < P.length) { say(disp()); draw(); }
    else puzzleAnswer(id, code);
  }]), nbB(), ['やめる', () => { say(P.cancel || 'やめた。'); main(); }, 'back']], P.label, 'pad');
  draw();
}

function puzzleAnswer(id, code) {
  const P = ch().puzzles[id];
  S.simPuzzle = null;
  // answers：計算の答えで、少しの丸めの違いも正解にしたいとき（例：["1740", "1745", "1750"]）
  if (code === P.answer || (P.answers || []).includes(code)) act(P.success); else act({ text: fmt(P.fail, { code }) });
}

// ---------- 推理ボード（消去法） ----------
// 章の boards: {id: {suspects: [人物id], conditions: [{id, label, keeps: [条件に合う人物id], correct}], culprit,
//   success: ルール, wrong: {none, many, decoy}}}
// 条件を選ぶたびに、合わない人が外れる。正しい条件をすべて選んで犯人ひとりが残れば成功
const boardLeft = (B, sel) => B.suspects.filter(p => sel.every(cid => B.conditions.find(c => c.id === cid).keeps.includes(p)));
function boardSubmit(id, sel) {
  const B = ch().boards[id];
  S.simBoard = null;
  const left = boardLeft(B, sel);
  // 正しい条件だけで犯人ひとりが残れば成功（犯人に合わない「まちがった条件」を選ぶと、犯人は必ず外れる）
  const ok = left.length === 1 && left[0] === B.culprit && sel.every(cid => B.conditions.find(c => c.id === cid).correct);
  if (ok) return act(B.success);
  const why = !left.length ? B.wrong.none : left.length > 1 ? B.wrong.many : B.wrong.decoy;
  act({ text: why, do: ['miss'] });
}
function openBoard(id) {
  snd.deduce(true);
  const B = ch().boards[id];
  let sel = [];
  const draw = () => {
    closeModal();
    const left = boardLeft(B, sel);
    const m = document.createElement('div'); m.id = 'modal';
    m.innerHTML = `<div class="sheet board"><div class="eyebrow">推理ボード</div><h3>${esc(B.title || '犯人の条件')}</h3><p class="nb-note">${esc(B.lead || '')}</p>
      <div class="b-sus">${B.suspects.map(p => `<span class="${left.includes(p) ? '' : 'out'}">${esc(short(p))}</span>`).join('')}</div>
      <div class="b-con"></div><div class="row2"></div></div>`;
    const box = m.querySelector<HTMLInputElement>('.b-con');
    B.conditions.forEach(c => {
      const b = document.createElement('button'); b.className = 'row' + (sel.includes(c.id) ? ' on' : '');
      b.innerHTML = `<span class="t">${sel.includes(c.id) ? '☑' : '☐'} ${esc(c.label)}</span>`;
      b.onclick = () => { sel = sel.includes(c.id) ? sel.filter(x => x !== c.id) : [...sel, c.id]; draw(); };
      box.appendChild(b);
    });
    const r2 = m.querySelector<HTMLInputElement>('.row2');
    const go = document.createElement('button'); go.className = 'big primary'; go.textContent = `この条件で推理する（${sel.length}つ）`;
    go.disabled = !sel.length; go.onclick = () => { closeModal(); boardSubmit(id, sel); };
    const no = document.createElement('button'); no.className = 'big'; no.textContent = 'あとで';
    no.onclick = () => { closeModal(); main(); };
    // 推理ボードのまま記録を見返せる（とじるとボードに戻る）
    const nb = document.createElement('button'); nb.className = 'big nbk'; nb.textContent = nbLabel() + 'を見る';
    nb.onclick = () => { nbAfter = () => draw(); openNotebook(); };
    r2.append(no, nb, go);
    document.body.appendChild(m);
  };
  draw();
}


// ---------- ステップ制 ----------
// 章の "steps": [{ id, need（必須の条件）, semi（準必須の条件）, at（移行のきっかけの場所）, do（移行のときの効果）, ready（必須がそろったあとの相談の台詞）, semiAsk }]
// いまのステップは S.f['__step_<章>'] に置く（セーブの形は変えない）。最後のステップを終えると '__done'
const stepKey = () => '__step_' + S.chapter;
function curStepId() {
  const st = ch().steps;
  if (!st || !st.length) return null;
  return S.f[stepKey()] || st[0].id;
}
function curStep() {
  const id = curStepId();
  return id ? (ch().steps.find(x => x.id === id) || null) : null;
}
function nextStep(st) {
  const L = ch().steps, i = L.indexOf(st);
  S.f[stepKey()] = i + 1 < L.length ? L[i + 1].id : '__done';
  run(st.do);
}
// 相談したとき：必須がそろっていれば ready の台詞、まだなら、残っている必須の話題・調べ物がどこにあるかを教える
function stepHint() {
  const st = curStep();
  if (!st) return null;
  if (cond(st.need)) {
    const sk = 'semiask:' + S.chapter + ':' + st.id;
    if (S.seq[sk] === 2) S.seq[sk] = 3;   // 「もう少し聞く」で待っていたステップは、相談したら次へ進む
    return st.ready ? { text: st.ready } : null;
  }
  const unmet = ((st.need || '').match(/flag:[A-Za-z0-9_\-]+/g) || []).map(x => x.slice(5)).filter(f => !S.f[f]);
  for (const f of unmet) {
    const hit = findSource(f);
    if (hit) return { text: fmt(hit.kind === 'look' ? (ch().needLookHint || D.needLookHint || '{place}の{name}を、まだ調べていない。') : (ch().needTalkHint || D.needTalkHint || '{place}で、{name}さんにまだ聞けることがありそうだ。'), hit) };
  }
  return null;
}
const setsFlag = (e, f) => JSON.stringify(e || '').includes('"flag:' + f + '"');
// フラグ f を立てる話題・調べ物が、いま行ける場所のどこにあるか
function findSource(f) {
  const C = ch();
  for (const [lid, L] of Object.entries(C.locations)) {
    if (!cond(L.unlock) && S.loc !== lid) continue;
    for (const [o, v] of Object.entries(L.objs || {})) {
      if (typeof v !== 'string' && v.if && !cond(v.if)) continue;
      if (setsFlag((C.look || {})[o], f)) return { kind: 'look', place: L.name, name: objName(v) };
    }
    for (const x of L.people || []) {
      const p = typeof x === 'string' ? x : x.id;
      if (typeof x !== 'string' && x.if && !cond(x.if)) continue;
      if (p !== AS() && setsFlag((C.talk || {})[p], f)) return { kind: 'talk', place: L.name, name: short(p) };
    }
  }
  return null;
}
