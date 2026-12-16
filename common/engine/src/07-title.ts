// ---------- タイトル ----------
function toTitle() {
  closeModal();
  const T = D.titleScreen, t = $('title');
  $('wrap').classList.add('hide'); $('prologue').classList.add('hide');
  const a = store.get('auto');
  t.innerHTML = `<div class="eyebrow">${T.eyebrow || ''}</div><h1>${T.title}</h1><p>${T.lead || ''}</p>`;
  titleBg(t, T);
  snd.deduce(false); snd.amb(null); snd.bgm(D.audio && D.audio.title);
  const add = (label, fn, cls?) => { const b = document.createElement('button'); b.className = 'big' + (cls ? ' ' + cls : ''); b.textContent = label; b.onclick = fn; t.appendChild(b); };
  // 前の作品をクリアしていないと遊べない（game.json の requires: [{id, title}]）。URL を直接開いたとき用
  let cl = []; try { cl = JSON.parse(localStorage.getItem('mg:cleared') || '[]'); } catch (e) {}
  const need = (D.requires || []).filter(r => !cl.includes(r.id));
  if (need.length && !DEBUG) {   // デバッグ（?debug）では鍵をかけない
    t.insertAdjacentHTML('beforeend', `<p class="lock">${need.map(r => '『' + r.title + '』').join('・')}をクリアすると遊べます。</p>`);
    if (D.hub) add('作品選択へ', e => leave(D.hub, e.currentTarget), 'primary');
    t.classList.remove('hide');
    return;
  }
  add('はじめから', newGame, 'primary');
  if (snd.enabled) { const sb = document.createElement('button'); sb.className = 'pill sndt'; t.appendChild(sb); soundBtn(sb); }
  if (a && !a.state.done) add('つづきから', () => resume(a));
  if (hasAnySave()) add('ロード', () => modal('ロード', loadList()));
  if (D.hub) add('作品選択へ', e => leave(D.hub, e.currentTarget));
  if (DEBUG) debugJumpUI(t);
  if (D.audio && D.audio.credit) t.insertAdjacentHTML('beforeend', `<p class="credit">${esc(D.audio.credit)}</p>`);
  t.classList.remove('hide');
}
// タイトル画面の背景（titleScreen.bg・bgDim）。絵は雰囲気で、題とボタンが主役。
// 絵は #title の ::before に敷く（スクロールしても動かない・読み上げない・タップを邪魔しない）。絵がなければ無地のまま
function titleBg(t, T) {
  const src = T && T.bg && D.assets && D.assets.bg && D.assets.bg[T.bg];
  t.classList.toggle('has-bg', !!src);
  if (!src) { t.style.removeProperty('--tbg'); return; }
  const d = Array.isArray(T.bgDim) && T.bgDim.length === 2 ? T.bgDim : [0.41, 0.80];
  t.style.setProperty('--tbg', `url("${src}")`);
  t.style.setProperty('--tdim1', String(d[0])); t.style.setProperty('--tdim2', String(d[1]));
}
function newGame() {
  S = fresh();
  const P = D.prologue;
  $('title').classList.add('hide');
  if (!P) return begin();
  const pr = $('prologue');
  pr.innerHTML = `<div class="card"><div class="eyebrow" style="text-align:center">${P.eyebrow || 'PROLOGUE'}</div><h2>${P.title || 'あらすじ'}</h2>`
    + P.paragraphs.map((x, i) => `<p${i ? ' style="margin-top:10px"' : ''}>${x}</p>`).join('')
    + (P.cast ? `<div class="cast">${P.cast.map(([n, d]) => `<div><span>${n}</span>${d}</div>`).join('')}</div>` : '')
    + `<div style="text-align:center;margin-top:22px"><button class="big primary" id="bGo">${P.button || 'はじめる'}</button></div></div>`;
  pr.classList.remove('hide');
  $('bGo').onclick = () => { pr.classList.add('hide'); begin(); };
}
function begin() { $('wrap').classList.remove('hide'); startChapter(D.start); }

// デバッグ：好きな章から始める。前の章は、いちばん近い道筋で自動で遊んで終わりまで進め、
// 手に入れたもの（もちもの・カード・フラグ）を持ったまま、その章のはじめに立つ
async function debugReach(target, onStep) {
  let cur = D.start, prev = null;
  try {
    while (cur !== target) {
      onStep && onStep(cur);
      await new Promise<void>(r => setTimeout(r, 0));
      // 手当たり次第に遊ぶ（common/tools/verify.py のランダムプレイと同じ）。章の終わりに着くまで何度かやり直す
      let end = null;
      for (let run = 0; run < 40 && !end; run++) {
        sim.begin(cur, prev);
        for (let n = 0; n < 6000 && !S.simEnd; n++) {
          const acts = sim.actions(); if (!acts.length) break;
          const keep = sim.get();
          try { sim.apply(acts[Math.floor(Math.random() * acts.length)]); } catch (e) { sim.set(keep); continue; }
          S.log = [];
          if (n % 400 === 399) await new Promise<void>(r => setTimeout(r, 0));
        }
        if (String(S.simEnd).startsWith('chapter:')) end = sim.get();
      }
      if (!end) throw new Error(cur + ' の終わりまで進めませんでした');
      prev = end; cur = end.simEnd.slice(8);
    }
  } finally { SIM = false; }
  return prev;
}
function debugJumpUI(t) {
  const box = document.createElement('div'); box.className = 'dbg-jump';
  box.innerHTML = `<div class="lb">デバッグ：章を選んで始める</div><select>${Object.entries(D.chapters).map(([k, C]) => `<option value="${k}">${esc(C.label || k)} ${esc(C.title || '')}</option>`).join('')}</select><button class="big">この章から始める</button><p class="st">前の章は自動で遊んで進めます（つづきのデータは上書きされます）</p>`;
  const sel = box.querySelector<HTMLInputElement>('select'), btn = box.querySelector<HTMLInputElement>('button'), st = box.querySelector<HTMLInputElement>('.st');
  btn.onclick = async () => {
    btn.disabled = true;
    try {
      const id = sel.value;
      const prev = id === D.start ? null : await debugReach(id, c => { st.textContent = `${D.chapters[c].label || c} を自動で進めています…`; });
      S = prev ? JSON.parse(JSON.stringify(prev)) : fresh();
      delete S.simEnd; delete S.simPuzzle; delete S.simBoard; delete S.simChoice; delete S.simSearch;
      $('title').classList.add('hide'); $('wrap').classList.remove('hide');
      startChapter(id);
    } catch (e) { st.textContent = String(e.message || e); btn.disabled = false; }
  };
  t.appendChild(box);
}



// ---------- 矛盾をつく ----------
// 章の contradictions: [{id, pairs: [[カードid, カードid], ...], if, text, do}]
function contradict(ids) {
  const same = (p) => (p[0] === ids[0] && p[1] === ids[1]) || (p[0] === ids[1] && p[1] === ids[0]);
  const list = ch().contradictions || [];
  const hit = list.find(x => x.pairs.some(same));
  if (hit && S.f['contra_' + hit.id]) return act({ text: hit.doneText || 'その食い違いは、もう明らかにした。' });
  if (hit && cond(hit.if)) {
    // 使ったカードに印を付け（このあと使う矛盾がなければ「済」になる）、認めた内容を新しいカードにする
    S.cards.forEach(c => { if (c.id && ids.includes(c.id)) { c.used = true; if (hit.broken !== false && (hit.breaks || [ids[0], ids[1]]).includes(c.id)) c.broken = true; } });
    return act({ text: hit.text, do: [...(hit.do || []), 'flag:contra_' + hit.id], card: hit.card, cardId: hit.cardId }, { p: hit.p || null });
  }
  if (hit) return act({ text: hit.notYet || 'いまは、それをつきつける相手がいない。' });
  act({ text: ch().contradictWrong || D.contradictWrong || 'その2つは、食い違っていないようだ…。', do: ['miss'] });
}

