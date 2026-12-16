#!/usr/bin/env python3
"""エンジンとゲームの動作テスト（Playwright）。

  python3 common/tools/build.py shiomi-port && python3 common/tools/build.py common/tests/fixtures/mini && python3 common/tools/build.py common/tests/fixtures/steps
  python3 common/tests/run.py
"""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
SHIOMI = (ROOT / "games/shiomi-port/index.html").as_uri()
MINI = (ROOT / "common/tests/fixtures/mini/index.html").as_uri()
EXTRAS = (ROOT / "common/tests/fixtures/extras/index.html").as_uri()
HUB = (ROOT / "index.html").as_uri()
KAMO = (ROOT / "games/kamomejima/index.html").as_uri()
FURI = (ROOT / "games/furiko/index.html").as_uri()
FUYU = (ROOT / "games/fuyu-shiomi/index.html").as_uri()
EPI = (ROOT / "games/epilogue/index.html").as_uri()
YOU1 = (ROOT / "games/you-shomei/index.html").as_uri()
TEN = (ROOT / "games/you-tenraku/index.html").as_uri()
TEI = (ROOT / "games/you-teisei/index.html").as_uri()
YEPI = (ROOT / "games/you-epilogue/index.html").as_uri()
results = []


def test(fn):
    results.append(fn)
    return fn


def page(b, url, cleared=None):
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    if cleared is None and any(k in url for k in ("games/furiko/", "games/fuyu-shiomi/", "games/epilogue/")):
        cleared = ["kamomejima", "furiko", "fuyu-shiomi"]   # 前の作品をクリアした状態で遊ぶ
    if cleared:
        ctx.add_init_script(f"if (!localStorage.getItem('mg:cleared')) localStorage.setItem('mg:cleared', '{json.dumps(cleared)}')")
    pg = ctx.new_page()
    errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("request", lambda r: reqs.append(r.url))
    pg.goto(url)
    pg.wait_for_selector("#title:not(.hide)")
    if pg.locator("#sndpop").count():
        pg.locator("#sndpop [data-a=ok]").click()   # 起動時の音の設定
    pg.errs, pg.reqs = errs, reqs
    return pg


def dismiss(pg):
    """タイトルを開いたときに出る音の設定を閉じる"""
    pg.wait_for_selector("#title:not(.hide)")
    if pg.locator("#sndpop").count():
        pg.locator("#sndpop [data-a=ok]").click()


def click(pg, *names):
    if pg.locator("#docview").count(): pg.click("#docview button")   # 記録の画面が開いていたら閉じる
    # 「手帳」「手帳を見る」は、記録を開くボタン（名前は章ごとに変わる）
    pick = lambda n: pg.locator("#cmd button.nb") if n in ("手帳", "手帳を見る") else pg.locator("#cmd button", has_text=n)
    for n in names:
        if n == "つぎへ" and (overlay(pg) or not pg.locator("#cmd button", has_text="つぎへ").count()):
            continue  # 章の扉や結果が出ているとき、つぎへが無いときは何もしない
        # 文のあとに「つぎへ」がはさまっていたら、目当てのボタンが出るまで進める
        for _ in range(30):
            if n == "つぎへ" or pick(n).count():
                break
            if pg.locator("#cmd button", has_text="つぎへ").count():
                pg.locator("#cmd button", has_text="つぎへ").first.click()
            elif pg.locator("#cmd button", has_text="もどる").count():
                # 聞いたあとは話題や「だれに聞く？」に残るので、もどってから押す
                pg.locator("#cmd button", has_text="もどる").first.click()
            else:
                break
        pick(n).first.click()


def overlay(pg):
    return pg.locator("#card").is_visible() or pg.locator("#modal").is_visible()


def advance(pg):
    """「つぎへ」が出ているあいだ進める"""
    for _ in range(30):
        if pg.locator("#docview").count():                   # 記録の画面（docView）は閉じて進む
            pg.click("#docview button"); continue
        if overlay(pg) or not pg.locator("#cmd button", has_text="つぎへ").count():
            return
        pg.locator("#cmd button", has_text="つぎへ").first.click()


def msg(pg):
    pg.locator("#msgbox").click()  # 文字送りを終わらせる
    s = pg.evaluate("window.__mg.said")   # 4行ずつに区切る作品（fixedLayout）でも、文の全体を返す
    return s if s is not None else pg.locator("#msg").inner_text()


def contra(pg, a, b):
    """手帳を開き、文に a・b を含むカードを選んでつきつける"""
    click(pg, "手帳"); pg.click("#nbook .nb-tabs >> text=証言カード")
    pg.click("#nbook .nb-contra >> text=矛盾をつく")
    for t in (a, b):
        pg.locator("#nbook .nb-entry", has_text=t).first.click()
    pg.click("#nbook .nb-contra >> text=つきつける")


def state(pg):
    return pg.evaluate("window.__mg.state")


def new_shiomi(b):
    pg = page(b, SHIOMI)
    pg.click("text=はじめから")
    pg.click("#bGo")
    return pg


@test
def shiomi_clear(b):
    """汐見港殺人事件を最短手順でクリアできる"""
    pg = new_shiomi(b)
    click(pg, "調べる", "薬瓶"); click(pg, "調べる", "机")
    click(pg, "移動", "居間"); click(pg, "聞く", "沙織"); click(pg, "聞く", "沙織"); click(pg, "調べる", "写真立て")
    click(pg, "見せる", "カプセル", "ハル")
    click(pg, "移動", "汐見警察署"); click(pg, "見せる", "カプセル", "大場")
    click(pg, "移動", "書斎"); click(pg, "調べる", "金庫")
    for d in "0714":
        click(pg, d)
    assert "帳簿" in msg(pg)
    click(pg, "移動", "汐見水産"); click(pg, "見せる", "帳簿", "野村")
    click(pg, "移動", "汐見病院"); click(pg, "見せる", "カプセル", "薬剤師")
    click(pg, "移動", "汐見警察署"); click(pg, "聞く", "大場")
    assert "report" in state(pg)["items"]
    click(pg, "移動", "片桐法律事務所")
    for _ in range(3):
        click(pg, "聞く", "片桐")
    contra(pg, "何も関わっていない", "病院からもらってきた")
    assert state(pg)["f"].get("contra_lie") == 1
    st = state(pg)
    assert any("認めた" in c["t"] for c in st["cards"]), st["cards"]          # 新しい証言カード
    assert [c for c in st["cards"] if c.get("id") == "katagiri_lie"][0].get("broken")  # 崩したカード
    pg.evaluate("window.__mg.openNotebook('cards')")                                 # 使い終わったカードは「済」で沈む。線は引かない
    done = pg.locator("#nbook .nb-entry.is-done")
    assert done.count() >= 1 and "済" in done.first.inner_text() and "何も関わっていない" in " ".join(done.all_inner_texts()), done.all_inner_texts()
    assert pg.locator("#nbook .nb-ch").count() == 0                                   # 1章だけの作品は見出しなし
    pg.click("#nbook .nb-x")
    click(pg, "推理", "片桐")
    for _ in range(7):
        click(pg, "つぎへ")
    m = msg(pg)
    assert "評価：名警部" in m, m
    assert "shiomi-port" in pg.evaluate("JSON.parse(localStorage.getItem('mg:cleared'))")
    return pg.errs


@test
def no_network_while_playing(b):
    """背景は起動時に読み込み済みで、遊んでいる間は通信しない"""
    pg = page(b, SHIOMI)
    assert sum(".webp" in u for u in pg.reqs) == 8, pg.reqs
    assert pg.evaluate("[...document.querySelectorAll('#loading')].every(e => e.classList.contains('hide'))")
    before = len(pg.reqs)
    pg.click("text=はじめから"); pg.click("#bGo")
    for place in ["居間", "汐見警察署", "汐見水産", "書斎"]:
        click(pg, "移動", place)
        pg.wait_for_function("document.querySelector('#bg img') && document.querySelector('#bg img').complete")
    # 音（assets/audio/）は鳴らすときに読み込む。読めなくても遊べる（音が出ないだけ）
    after = [u for u in pg.reqs[before:] if not u.startswith("data:") and "/audio/" not in u]
    assert after == [], after
    return pg.errs


def move_options(pg):
    click(pg, "移動")
    opts = pg.locator("#cmd button").all_inner_texts()
    click(pg, "もどる")
    return opts


@test
def unlock_once(b):
    """片桐法律事務所は汐見水産で知るまで行けず、「行けるようになった」は1回だけ出る"""
    pg = new_shiomi(b)
    click(pg, "調べる", "薬瓶"); click(pg, "移動", "居間"); click(pg, "見せる", "カプセル", "ハル")
    opts = move_options(pg)
    assert "汐見病院・薬局" in opts and "片桐法律事務所" not in opts, opts
    click(pg, "調べる", "写真立て")  # 何も開かない行動
    click(pg, "移動", "汐見水産")
    for _ in range(5):
        click(pg, "聞く", "秘書の野村")
    click(pg, "調べる", "社長室")
    assert "片桐法律事務所" in move_options(pg)
    log = pg.evaluate("window.__mg.toastLog")
    assert log.count("片桐法律事務所に行けるようになった") == 1, log
    assert log.count("汐見病院・薬局に行けるようになった") == 1, log
    return pg.errs


@test
def contradiction(b):
    """矛盾をつく：まちがえるとミス、相手がいない場所では使えず、片桐の前でつきつけると崩せる"""
    pg = new_shiomi(b)
    click(pg, "調べる", "薬瓶"); click(pg, "調べる", "遺体の跡")
    click(pg, "移動", "居間"); click(pg, "見せる", "カプセル", "ハル")
    click(pg, "移動", "汐見水産"); click(pg, "調べる", "社長室")
    click(pg, "移動", "片桐法律事務所")
    for _ in range(3):
        click(pg, "聞く", "片桐")
    contra(pg, "胸をおさえて", "金曜の欄")
    assert state(pg)["v"]["miss"] == 1
    click(pg, "移動", "書斎")
    contra(pg, "何も関わっていない", "病院からもらってきた")
    assert "法律事務所へ" in msg(pg) and state(pg)["v"]["miss"] == 1
    assert not state(pg)["f"].get("contra_lie")
    click(pg, "移動", "片桐法律事務所")
    contra(pg, "病院からもらってきた", "何も関わっていない")
    assert state(pg)["f"].get("contra_lie") == 1
    contra(pg, "病院からもらってきた", "何も関わっていない")
    assert "もう崩しました" in msg(pg) and state(pg)["v"]["miss"] == 1
    return pg.errs


@test
def assistant_points_to_unheard(b):
    """マコトに聞くと、この場所でまだ大事な話を聞いていない人を教えてくれる"""
    pg = new_shiomi(b)
    click(pg, "移動", "居間")
    click(pg, "聞く", "マコト")
    m = msg(pg)
    assert "沙織さんはまだ何か知っていそう" in m, m
    for _ in range(2):
        click(pg, "聞く", "沙織")
    click(pg, "聞く", "マコト")
    assert "ハルさんはまだ何か知っていそう" in msg(pg)
    for _ in range(4):
        click(pg, "聞く", "ハル")
    click(pg, "聞く", "マコト")
    m = msg(pg)
    assert "知っていそう" not in m, m  # 残っていなければ、ふだんのヒントに戻る
    assert pg.locator("#cmd button.new, #here span.new").count() == 0
    return pg.errs


@test
def hint_hospital(b):
    """先に汐見水産で片桐の名前を知っても、マコトは病院より先に「ハルに薬を見せる」よう言う"""
    pg = new_shiomi(b)
    click(pg, "調べる", "薬瓶"); click(pg, "移動", "汐見警察署"); click(pg, "見せる", "カプセル", "大場")
    click(pg, "移動", "居間")
    for _ in range(4):
        click(pg, "聞く", "ハル")
    for _ in range(3):
        click(pg, "聞く", "沙織")
    click(pg, "移動", "書斎"); click(pg, "調べる", "金庫")
    for d in "0714":
        click(pg, d)
    click(pg, "移動", "汐見水産"); click(pg, "調べる", "社長室")
    for _ in range(3):
        click(pg, "聞く", "秘書の野村")
    assert state(pg)["f"].get("know_katagiri") and not state(pg)["f"].get("katagiri_med")
    click(pg, "聞く", "マコト")
    m = msg(pg)
    assert "ハルさんに見せて" in m, m
    assert "汐見病院・薬局" not in move_options(pg)
    return pg.errs


@test
def shiomi_wrong_and_missing(b):
    """推理には話を聞いた人だけが出る。証拠が足りないときは足りないものを明かさない。疑いの晴れた人を選ぶとミス"""
    pg = new_shiomi(b)
    click(pg, "推理")
    assert "だれにも話を聞いていない" in msg(pg)
    click(pg, "移動", "居間"); click(pg, "聞く", "沙織"); click(pg, "聞く", "沙織")
    click(pg, "推理")
    opts = pg.locator("#cmd button").all_inner_texts()
    assert "沙織" in opts and "片桐" not in opts and "ハル" not in opts, opts
    click(pg, "もどる")
    click(pg, "移動", "汐見水産")
    for _ in range(3):
        click(pg, "聞く", "秘書の野村")
    click(pg, "移動", "片桐法律事務所"); click(pg, "聞く", "片桐")
    click(pg, "移動", "雀荘"); click(pg, "聞く", "隆")
    click(pg, "推理", "片桐")
    m1 = msg(pg)
    assert "まだそろっていません" in m1 and "動機" not in m1 and "鑑定" not in m1, m1
    click(pg, "推理", "隆")
    m2 = msg(pg)
    assert m2.replace("隆", "片桐") == m1, (m1, m2)  # 片桐だけ反応が違うと犯人が分かってしまう
    assert state(pg)["v"]["miss"] == 0
    click(pg, "推理", "沙織")
    assert state(pg)["v"]["miss"] == 1
    return pg.errs


@test
def save_and_load(b):
    """スロットにセーブしてロードすると、その時点に戻る"""
    pg = new_shiomi(b)
    click(pg, "調べる", "机")
    pg.click("#menu"); pg.click("#modal .row:has-text('セーブ')"); pg.click("#modal .row:has-text('スロット1')")
    click(pg, "調べる", "薬瓶")
    assert len(state(pg)["items"]) == 2
    pg.click("#menu"); pg.click("#modal .row:has-text('ロード')"); pg.click("#modal .row:has-text('スロット1')")
    assert state(pg)["items"] == ["memo"]
    return pg.errs


@test
def autosave_resume(b):
    """ページを開き直すと「つづきから」で再開できる"""
    pg = new_shiomi(b)
    click(pg, "移動", "居間")
    pg.reload(); dismiss(pg)
    pg.click("text=つづきから")
    assert state(pg)["loc"] == "living"
    return pg.errs


@test
def chapters(b):
    """章が切り替わり、章のはじめが保存される"""
    pg = page(b, MINI)
    pg.click("text=はじめから")
    assert (advance(pg), pg.locator("#card").inner_text())[1].startswith("第一章")
    advance(pg); pg.click("#card")
    click(pg, "聞く", "助手A"); click(pg, "聞く", "助手A"); click(pg, "聞く", "助手A")
    assert "二回目以降" in msg(pg)
    click(pg, "調べる", "箱"); click(pg, "つぎへ")
    assert "第二章" in (advance(pg), pg.locator("#card").inner_text())[1]
    advance(pg); pg.click("#card")
    assert "箱から鍵" in pg.locator("#modal .recap").inner_text()  # これまでの話
    pg.click("#modal >> text=つづける")
    assert state(pg)["chapter"] == "ch2"
    assert pg.evaluate("!!localStorage.getItem('mg:test-mini:chap:ch2')")
    click(pg, "聞く", "犯人X")
    click(pg, "推理", "A")
    assert state(pg)["v"]["miss"] == 1
    click(pg, "推理", "X"); click(pg, "つぎへ")
    assert "完 OK" in msg(pg)
    return pg.errs


@test
def notebook(b):
    """捜査手帳：証言カード、ピン留め、会話ログの絞り込みと検索、メモ"""
    pg = new_shiomi(b)
    click(pg, "聞く", "マコト")
    click(pg, "移動", "居間"); click(pg, "聞く", "ハル"); click(pg, "聞く", "ハル"); click(pg, "聞く", "沙織")
    st = state(pg)
    assert len(st["cards"]) == 3, st["cards"]
    assert pg.locator("#nbn").inner_text() == "3"
    click(pg, "手帳")
    assert pg.locator("#nbook .nb-entry").count() == 3
    assert pg.locator("#nbn").inner_text() == ""  # 見たらバッジが消える
    pg.locator("#nbook .nb-entry .pin").first.click()
    assert state(pg)["cards"][0]["pin"] is True
    pg.click("#nbook .nb-tabs >> text=会話ログ")
    pg.select_option("#nbook select[data-k=who]", "ハル")
    assert pg.locator("#nbook .nb-entry").count() == 2
    pg.select_option("#nbook select[data-k=who]", "")
    pg.fill("#nbook input[type=search]", "書斎")
    n = pg.locator("#nbook .nb-entry").count()
    assert n >= 1 and all("書斎" in t for t in pg.locator("#nbook .nb-entry .txt").all_inner_texts())
    pg.click("#nbook .nb-tabs >> text=メモ")
    pg.fill("#memo", "Kは誰？")
    pg.wait_for_timeout(600)
    pg.click("#nbook .nb-x")
    pg.reload(); dismiss(pg); pg.click("text=つづきから")
    assert state(pg)["memo"] == "Kは誰？"
    assert state(pg)["cards"][0]["pin"] is True
    return pg.errs


def hub_page(b, s=None, q=""):
    """作品選択を開く。s にシリーズのid（shiomi・you）を渡すと、そのシリーズの作品選択から始める"""
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page(); pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    qs = "&".join(x for x in ([f"s={s}"] if s else []) + ([q] if q else []))
    pg.goto(HUB + ("?" + qs if qs else ""))
    return pg


@test
def hub(b):
    """作品選択：シリーズを選んで作品へ移動し、クリア後はそのシリーズの作品選択に戻る。クリアで⭐️、続きがあれば「つづきあり」"""
    pg = hub_page(b)
    # トップはシリーズの選択だけ。題字（全体の名前）は置かず、クリア数は遊べる作品だけで数える
    assert pg.locator(".series-card").count() == 2 and pg.locator(".game[data-id]").count() == 0
    assert pg.locator("h1").count() == 0
    assert pg.title() == "汐見ミステリー・陽の名で"
    assert "0 / 9" in pg.locator(".stat").inner_text()   # 汐見の4作＋エピローグ、陽の名での3作＋エピローグ（すべて公開）
    pg.click(".series-card:has-text('汐見ミステリー')")
    assert pg.title() == "汐見ミステリー" and pg.locator("h1").inner_text() == "汐見ミステリー"
    assert pg.locator(".game[data-id]").count() == 4
    assert pg.locator(".game[data-id=epilogue]").count() == 0
    assert pg.locator(".game.soon").count() == 0  # すべて公開
    pg.click(".game[data-id=shiomi-port]")
    dismiss(pg)
    pg.click("text=はじめから"); pg.click("#bGo"); click(pg, "移動", "居間")
    pg.click("#menu"); pg.click("#modal .row:has-text('タイトルへ')")
    pg.click("text=作品選択へ")
    pg.wait_for_selector(".game[data-id=shiomi-port]")       # シリーズ選択ではなく、汐見の作品選択に戻る
    assert "s=shiomi" in pg.url and pg.locator("h1").inner_text() == "汐見ミステリー"
    assert "つづきあり" in pg.locator(".game[data-id=shiomi-port]").inner_text()
    assert pg.locator(".game[data-id=shiomi-port] .clear").count() == 0
    pg.evaluate("localStorage.setItem('mg:cleared', JSON.stringify(['shiomi-port']))"); pg.reload()
    assert pg.locator(".game[data-id=shiomi-port] .clear").count() == 1
    assert "1 / 5" in pg.locator(".stat").inner_text()
    pg.click(".back"); assert "1 / 9" in pg.locator(".stat").inner_text()
    return pg.errs


@test
def hub_you(b):
    """『陽の名で』：どちらのシリーズも遊んだ記録がない人にだけ案内を出す。作品は前作のクリアで順に開く"""
    pg = hub_page(b)
    pg.click(".series-card:has-text('陽の名で')")
    assert "単独でも遊べます" in pg.inner_text("#openpop")
    pg.click("#openpop .sub-btn")                            # 「汐見ミステリーへ」
    assert pg.locator("h1").inner_text() == "汐見ミステリー"
    pg.click(".back"); pg.click(".series-card:has-text('陽の名で')")
    assert pg.locator("#openpop").count() == 1               # 記録がない間は、選ぶたびに出る
    pg.click("#openpop .ok")                                 # 「このまま遊ぶ」
    assert pg.locator("h1").inner_text() == "陽の名で"
    assert pg.locator(".game[data-id]").count() == 3
    assert "locked" not in pg.locator(".game[data-id=you-shomei]").get_attribute("class")
    t = pg.locator(".game[data-id=you-tenraku]")
    assert "locked" in t.get_attribute("class") and "署名のない記事』をクリア" in t.inner_text()
    assert "転落の重心』をクリア" in pg.locator(".game[data-id=you-teisei]").inner_text()
    assert "20年前の火災" in pg.locator(".game[data-id=you-shomei]").inner_text()
    assert "廃止が決まったフェリー航路" in t.inner_text()              # 鍵がかかっていても紹介文は見せる
    assert "0 / 4" in pg.locator(".stat").inner_text()                # 3作＋隠しエピローグ（公開済み）
    # 汐見を1作でもクリアしていれば、案内は出ない
    pg.evaluate("localStorage.setItem('mg:cleared', JSON.stringify(['shiomi-port']))"); pg.goto(HUB)
    pg.click(".series-card:has-text('陽の名で')")
    assert pg.locator("#openpop").count() == 0 and pg.locator("h1").inner_text() == "陽の名で"
    # 第一作をクリアすると第二作が開く
    pg.evaluate("localStorage.setItem('mg:cleared', JSON.stringify(['you-shomei']))"); pg.goto(HUB + "?s=you")
    assert "locked" not in pg.locator(".game[data-id=you-tenraku]").get_attribute("class")
    assert "locked" in pg.locator(".game[data-id=you-teisei]").get_attribute("class")
    # 3作とも公開（準備中の札は出ない）
    assert pg.locator(".game.soon").count() == 0
    # 公開した作品には、作品選択の絵（hub.json の thumb）がある
    for gid in ("you-shomei", "you-tenraku", "you-teisei"):
        assert "background-image" in (pg.locator(f".game[data-id={gid}] .img").get_attribute("style") or ""), gid
    if pg.locator("#openpop .ok").count(): pg.click("#openpop .ok")   # 第二作が開いた知らせを閉じる
    pg.click(".game[data-id=you-shomei]"); pg.wait_for_url("**/you-shomei/index.html")
    return pg.errs


@test
def hub_epilogue(b):
    """三部作を1つクリアすると隠しエピローグが「？？？」で見え、全部クリアで開く"""
    pg = hub_page(b, "shiomi")
    pg.evaluate("localStorage.setItem('mg:cleared', JSON.stringify(['kamomejima']))"); pg.reload()
    e = pg.locator(".game[data-id=epilogue]")
    assert e.count() == 1 and "locked" in e.get_attribute("class") and "1/3" in e.inner_text()
    assert "？？？" in e.inner_text() and e.locator(".lockmsg").count() == 0   # 隠しエピローグは伏せたまま
    pg.evaluate("localStorage.setItem('mg:cleared', JSON.stringify(['kamomejima','furiko','fuyu-shiomi']))"); pg.reload()
    e = pg.locator(".game[data-id=epilogue]")
    assert "locked" not in e.get_attribute("class") and "最後のページ" in e.inner_text()
    return pg.errs


def buttons(pg):
    return pg.locator("#cmd button").all_inner_texts()


@test
def ask_stays_in_menu(b):
    """聞いたあとは「だれに聞く？」や同じ人の話題に、調べたあとは「何を調べる？」に残り、もどるで上に戻れる"""
    pg = new_shiomi(b)
    click(pg, "移動", "居間"); click(pg, "聞く", "沙織"); advance(pg)
    bs = buttons(pg)
    assert any("沙織" in t for t in bs) and any("ハル" in t for t in bs) and "移動" not in " ".join(bs), bs
    click(pg, "もどる"); assert any("移動" in t for t in buttons(pg))
    click(pg, "調べる", "写真立て"); advance(pg)                     # 調べたあとも「何を調べる？」に残る
    bs = buttons(pg)
    assert any("写真立て" in t for t in bs) and "移動" not in " ".join(bs), bs
    pg = page(b, FURI)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("() => window.__mg.startChapter('ch8')")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "聞く", "宮下千鶴", "事件のこと"); advance(pg)
    bs = buttons(pg)
    assert any("事件のこと" in t for t in bs) and any("もどる" in t for t in bs), bs
    return pg.errs


@test
def sound_switches(b):
    """音：章・場所で曲と環境音が切り替わる。起動時に音の設定が出て、バーで音量を変えられ、設定が残る"""
    pg = page(b, KAMO)
    snd = lambda: pg.evaluate("window.__mg.sound")
    assert snd()["bgm"] == "kamomejima_daily"           # タイトル
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    s = snd(); assert s["bgm"] == "kamomejima_daily" and s["amb"] == "amb_calm_sea", s
    pg.evaluate("window.__mg.openNotebook()")
    assert snd()["deduce"] is False
    pg.locator("#nbook .nb-x").click()
    pg.evaluate("window.__mg.startChapter('ch8')")
    if pg.locator("#card").is_visible(): pg.click("#card")
    s = snd(); assert s["bgm"] == "kamomejima_confront" and s["amb"] == "amb_room", s
    assert "音" in pg.locator("#snd").inner_text()
    pg.evaluate("document.getElementById('modal') && document.getElementById('modal').remove()")
    assert snd()["vol"] == {"bgm": 30, "amb": 30, "se": 30}   # はじめは小さめ
    pg.click("#snd"); pg.locator("#sndpop input[data-k=bgm]").fill("70")
    assert snd()["vol"]["bgm"] == 70
    pg.locator("#sndpop [data-a=mute]").click(); assert snd()["on"] is False and "音なし" in pg.locator("#snd").inner_text()
    pg.reload(); pg.wait_for_selector("#title:not(.hide)")
    assert pg.locator("#sndpop").is_visible()                   # タイトルを開くと音の設定が出る
    assert pg.evaluate("window.__mg.sound")["on"] is False      # 設定は残る
    return pg.errs


def ask(pg, who, topic="いまのこと", n=1):
    for _ in range(n):
        click(pg, "聞く", who, topic)


@test
def kamomejima_ch1(b):
    """鴎島館 第1章：話題を選んで聞き、取材ノートが5件たまると宴、港から停電まで通して遊べる"""
    pg = page(b, KAMO)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    ask(pg, "鷹宮", "相談する")
    assert "三島さん、まだ何か話してくれそう" in msg(pg)  # 聞き残しがあれば先に教える
    ask(pg, "三島", n=3); ask(pg, "三島", "創業者のこと", 3)
    assert len(state(pg)["notes"]) == 3
    click(pg, "移動", "連絡船の上"); click(pg, "調べる", "鴎島")
    click(pg, "移動", "久我館・正面"); ask(pg, "磯村")
    ask(pg, "鷹宮", "相談する")
    assert "磯村さん、まだ何か話してくれそう" in msg(pg)  # 聞き残しの案内は1人1回
    ask(pg, "鷹宮", "相談する")
    m0 = msg(pg); assert "雨が降ってきた" in m0, m0  # その次はぼかしたヒント
    ask(pg, "鷹宮", "相談する", 2)
    assert "『移動』で玄関ホールへ" in msg(pg)       # 3回目ではっきり
    click(pg, "移動", "玄関ホール")
    ask(pg, "磯村", n=3); ask(pg, "磯村", "創業者のこと", 2); ask(pg, "沙耶", n=3)
    click(pg, "調べる", "肖像画の銘板")
    click(pg, "移動", "客室"); click(pg, "調べる", "旅行かばん")
    click(pg, "移動", "談話室")
    for p in ["康彦", "圭", "玲子"]:
        ask(pg, p)
    assert state(pg)["f"].get("dinner_called"), (state(pg)["f"], state(pg)["notes"])
    click(pg, "つぎへ"); click(pg, "つぎへ")
    click(pg, "移動", "大食堂")
    for _ in range(11):
        click(pg, "つぎへ")
    assert state(pg)["f"].get("dinner_done")
    ask(pg, "タキ"); ask(pg, "浅見", n=2); ask(pg, "磯村", n=2)
    click(pg, "移動", "玄関ホール"); ask(pg, "沙耶")
    click(pg, "移動", "談話室"); ask(pg, "康彦"); ask(pg, "玲子"); ask(pg, "三島", n=2)
    assert state(pg)["f"].get("blackout_ready"), state(pg)["f"]
    ask(pg, "鷹宮", "ミステリー談義")
    for _ in range(11):
        click(pg, "つぎへ")
    assert "第二章" in (advance(pg), pg.locator("#card").inner_text())[1]   # 第2章へ続く
    st = state(pg)
    assert len(st["notes"]) == 5 and st["v"]["hints"] == 5, (st["notes"], st["v"])
    return pg.errs


@test
def kamomejima_ch2(b):
    """鴎島館 第2章：書庫を破り、島が孤立し、7人の停電中の居場所と現場を調べると章が終わる"""
    pg = page(b, KAMO)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("window.__mg.startChapter('ch2')"); advance(pg); pg.click("#card")
    assert "これまでの話" in pg.locator("#modal").inner_text()
    pg.click("#modal >> text=つづける")
    click(pg, "移動", "西棟の廊下"); ask(pg, "磯村")
    for _ in range(7):
        click(pg, "つぎへ")
    advance(pg)
    assert state(pg)["f"].get("found")
    click(pg, "調べる", "床のしみ")
    click(pg, "移動", "書庫"); click(pg, "調べる", "閂"); click(pg, "調べる", "革のファイル")
    click(pg, "移動", "玄関ホール"); click(pg, "調べる", "電話")
    click(pg, "移動", "執事室"); ask(pg, "磯村", "停電のあいだ")
    click(pg, "移動", "談話室")
    for p in ["タキ", "康彦", "玲子", "圭", "沙耶", "三島"]:
        ask(pg, p, "停電のあいだ")
    for _ in range(7):
        click(pg, "つぎへ")
    assert "第三章" in (advance(pg), pg.locator("#card").inner_text())[1]   # 第3章へ続く
    ids = [c.get("id") for c in state(pg)["cards"]]
    assert "kei_sleep" in ids and "mishima_stay" in ids   # 第3章・第6章の矛盾で使うカード
    assert not pg.evaluate("JSON.parse(localStorage.getItem('mg:cleared') || '[]')").count("kamomejima")
    return pg.errs


@test
def verify_finds_deadend(b):
    """検証ツールは、わざと詰むシナリオの詰みを見つけ、汐見港では問題なしと言う"""
    import subprocess
    v = lambda g: subprocess.run(["python3", str(ROOT / "common/tools/verify.py"), g], capture_output=True, text=True, timeout=600)
    r = v(str(ROOT / "common/tests/fixtures/deadend"))
    assert r.returncode == 1 and "✗ 詰み" in r.stdout and "vase" in r.stdout, r.stdout
    r = v("shiomi-port")
    assert r.returncode == 0 and "結果：問題なし" in r.stdout, r.stdout
    return []


@test
def kamomejima_ch3(b):
    """鴎島館 第3章：講義、浅見の客室、書庫が無人だったこと、三島のうそ（矛盾）、本棚の血で章が終わる"""
    pg = page(b, KAMO)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    # 第2章で手に入る三島のカードを持っている状態で、第3章を始める
    pg.evaluate("""() => { const S = window.__mg.state; S.cards.push({ id: 'mishima_stay', c: 'ch2', l: 'salon', p: 'mishima', t: '停電中は談話室から一歩も出ていない', pin: false });
      window.__mg.startChapter('ch3'); }""")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    ask(pg, "鷹宮")
    for _ in range(9):
        click(pg, "つぎへ")
    advance(pg)
    assert state(pg)["f"].get("lecture")
    click(pg, "移動", "浅見の客室"); click(pg, "調べる", "浅見のかばん")
    click(pg, "移動", "談話室"); ask(pg, "玲子"); ask(pg, "玲子", "停電のあいだ")
    contra(pg, "談話室から一歩も出ていない", "手洗いに")
    st = state(pg)
    assert st["f"].get("contra_m2") and any(c.get("id") == "mishima_confess" for c in st["cards"])
    click(pg, "移動", "書庫"); click(pg, "調べる", "右の本棚")
    for _ in range(7):
        click(pg, "つぎへ")
    assert "第四章" in (advance(pg), pg.locator("#card").inner_text())[1]   # 第4章へ続く
    return pg.errs


@test
def kamomejima_ch4(b):
    """鴎島館 第4章：図面・磯村のうそ（矛盾）・隠し金庫・小箱の番号（1946）・手帳・三島のメモ"""
    pg = page(b, KAMO)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("window.__mg.startChapter('ch4')"); advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "調べる", "右の本棚")
    click(pg, "移動", "玄関ホール"); ask(pg, "沙耶", "館と島のこと")
    click(pg, "移動", "執事室"); ask(pg, "磯村", "館と島のこと")
    contra(pg, "書庫には何もない", "空洞")
    assert state(pg)["f"].get("contra_m3")
    click(pg, "移動", "書庫"); click(pg, "調べる", "右の本棚")
    click(pg, "移動", "隠し金庫"); click(pg, "調べる", "隠し金庫")
    assert "will" in state(pg)["items"]
    click(pg, "調べる", "小箱")
    for d in "1950":
        click(pg, d)
    assert "開かない" in msg(pg)
    click(pg, "調べる", "小箱")
    for d in "1946":
        click(pg, d)
    assert "techou" in state(pg)["items"]
    click(pg, "調べる", "小箱")
    for _ in range(9):
        click(pg, "つぎへ")
    assert state(pg)["f"].get("techou_read")
    click(pg, "移動", "談話室"); ask(pg, "三島")
    for _ in range(9):
        click(pg, "つぎへ")
    assert "第五章" in (advance(pg), pg.locator("#card").inner_text())[1]   # 第5章へ続く
    return pg.errs


@test
def kamomejima_ch5(b):
    """鴎島館 第5章：崖で康彦を見つけ、メモ・濡れた雨具・通用口の鍵・6人の昨夜の居場所で章が終わる"""
    pg = page(b, KAMO)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("window.__mg.startChapter('ch5')"); advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "移動", "灯台の崖"); ask(pg, "磯村")
    for _ in range(6):
        click(pg, "つぎへ")
    advance(pg)
    assert state(pg)["f"].get("carried")
    click(pg, "調べる", "康彦の雨具")
    assert "memo2" in state(pg)["items"]
    click(pg, "移動", "乾燥室"); click(pg, "調べる", "雨具")
    click(pg, "移動", "執事室"); ask(pg, "磯村", "昨夜のこと")
    click(pg, "移動", "談話室")
    for p in ["タキ", "玲子", "圭", "沙耶", "三島"]:
        ask(pg, p, "昨夜のこと")
    for _ in range(7):
        click(pg, "つぎへ")
    assert "第六章" in (advance(pg), pg.locator("#card").inner_text())[1]   # 第6章へ続く
    return pg.errs


@test
def kamomejima_ch6_to_end(b):
    """鴎島館 第6〜8章：手帳の謎を切り分け、圭のうそ（矛盾）、内線の記録、推理ボード、指名、解決編、クリアで⭐️"""
    pg = page(b, KAMO)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    # 第2章で手に入る圭のカードを持って第6章を始める
    pg.evaluate("""() => { const S = window.__mg.state; S.cards.push({ id: 'kei_sleep', c: 'ch2', l: 'salon', p: 'kei', t: '停電中は本館2階の自室で寝ていた。停電にも気づかなかった', pin: false });
      ['taki','reiko','kei','saya','isomura','mishima'].forEach(p => S.seq['talk:' + p] = 1);
      window.__mg.startChapter('ch6'); }""")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    ask(pg, "鷹宮")
    for _ in range(4):
        click(pg, "つぎへ")
    ask(pg, "三島")
    click(pg, "移動", "執事室"); ask(pg, "磯村"); click(pg, "調べる", "内線の交換台")
    click(pg, "移動", "玄関ホール"); ask(pg, "沙耶"); ask(pg, "沙耶", "停電のあいだ")
    click(pg, "移動", "大食堂")
    contra(pg, "自室で寝ていた", "誰もいなかった")
    assert state(pg)["f"].get("contra_m1")
    click(pg, "移動", "談話室")
    for _ in range(5):
        click(pg, "つぎへ")
    # 第7章：読者への挑戦 → 推理ボード
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    for _ in range(5):
        click(pg, "つぎへ")
    advance(pg); pg.wait_for_selector("#modal .board")
    for label in ["手帳を探していた", "書庫の資料"]:              # まちがった条件 → 三島ひとり
        pg.click(f"#modal .board .row:has-text('{label}')")
    assert pg.locator("#modal .b-sus span:not(.out)").all_inner_texts() == ["三島"]
    pg.click("#modal >> text=この条件で推理する")
    assert "ほんまに犯人の条件か" in msg(pg) and state(pg)["v"]["miss"] == 1
    ask(pg, "鷹宮"); advance(pg); pg.wait_for_selector("#modal .board")
    for label in ["西棟にいることができた", "遺言書を持っていると知っていた", "存在を知らなかった", "アリバイがない"]:
        pg.click(f"#modal .board .row:has-text('{label}')")
    assert pg.locator("#modal .b-sus span:not(.out)").all_inner_texts() == ["圭"]
    pg.click("#modal >> text=この条件で推理する")
    assert state(pg)["f"].get("board_done")
    click(pg, "推理", "三島")
    assert state(pg)["v"]["miss"] == 2
    click(pg, "推理", "圭"); click(pg, "つぎへ")
    # 終章：解決編
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    for _ in range(15):
        click(pg, "つぎへ")
    advance(pg)
    assert state(pg)["f"].get("solved")
    click(pg, "移動", "客室"); click(pg, "調べる", "鞄")
    click(pg, "移動", "テラス")
    for _ in range(12):
        click(pg, "つぎへ")
    m = msg(pg)
    assert "鴎島館の論理 完" in m and "評価：鋭い推理作家" in m, m
    assert "kamomejima" in pg.evaluate("JSON.parse(localStorage.getItem('mg:cleared') || '[]')")
    return pg.errs


@test
def conditions(b):
    """条件式の評価"""
    pg = page(b, MINI)
    pg.click("text=はじめから"); advance(pg); pg.click("#card")
    r = pg.evaluate("""() => { const c = window.__mg.cond, S = window.__mg.state;
      S.f.a = 1; S.v.n = 3; S.items.push('key');
      return [c('flag:a'), c('!flag:b'), c('flag:a && has:key'), c('flag:b || var:n>=3'),
              c('!(flag:a && flag:b)'), c('var:n==2'), c('here:room'), c('')]; }""")
    assert r == [True, True, True, True, True, False, True, True], r
    bad = pg.evaluate("() => { try { window.__mg.cond('flag:a &&& x'); return false } catch (e) { return true } }")
    assert bad
    return pg.errs


@test
def extras_think_choice_doc(b):
    """考える・選択式の問い・資料タブ・章ごとの助手・記事の検索が動く"""
    pg = page(b, EXTRAS)
    pg.click("text=はじめから"); advance(pg); pg.click("#card")
    assert pg.locator("#cmd button", has_text="推理").count() == 0
    click(pg, "考える"); assert "Xさん" in msg(pg)          # 聞き残しを教える
    click(pg, "考える"); assert "何か足りない" in msg(pg)    # 段階式ヒント
    click(pg, "考える"); assert "Xに聞こう" in msg(pg)
    click(pg, "聞く", "人物X")
    advance(pg)
    assert "なぜだろう" in msg(pg)
    click(pg, "手帳を見る"); assert "千鶴の手帳" in pg.inner_text("#nbook h3")
    pg.click("#nbook .nb-tabs >> text=資料"); assert "0.4℃" in pg.inner_text("#nbook .nb-body")
    pg.click("#nbook .nb-x")
    click(pg, "まちがい"); assert "ちがう" in msg(pg)
    assert pg.locator("#cmd button", has_text="正解").count() == 1   # もう一度選び直せる
    click(pg, "正解"); click(pg, "つぎへ"); advance(pg); pg.click("#card")
    click(pg, "聞く", "助手A"); assert "Xに聞いてみて" in msg(pg)   # 章ごとの助手
    click(pg, "調べる", "縮刷版")
    advance(pg); pg.fill("#sq", "汐見"); click(pg, "探す"); assert "「汐見」の記事はない" in msg(pg)
    advance(pg); pg.fill("#sq", "久我 海運"); click(pg, "探す"); assert "新社屋" in msg(pg)   # 空白は無視
    assert state(pg)["f"].get("found")
    click(pg, "聞く", "人物X"); click(pg, "推理", "X")
    st = state(pg); assert st["v"]["miss"] == 1 and st["v"]["hints"] == 4, st["v"]
    return pg.errs


@test
def extras_verify(b):
    """検証ツールが考える・選択式の問いを扱える"""
    import subprocess
    r = subprocess.run(["python3", str(ROOT / "common/tools/verify.py"), str(ROOT / "common/tests/fixtures/extras")], capture_output=True, text=True)
    assert r.returncode == 0 and "詰みなし" in r.stdout, r.stdout[-800:]
    return []


@test
def furiko_ch1_open(b):
    """振り子 第1章：磯村が手帳を返し、千鶴の視点（考える・推理なし）で始まる"""
    pg = page(b, FURI)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    for _ in range(8):
        click(pg, "つぎへ")
    advance(pg)
    assert "techou" in state(pg)["items"]
    assert pg.locator("#cmd button", has_text="推理").count() == 0
    click(pg, "考える"); assert "手帳" in msg(pg)
    click(pg, "移動", "2階の居間"); click(pg, "調べる", "ちゃぶ台")
    assert "久我の名前で生きる" in msg(pg)
    return pg.errs


@test
def furiko_ch8_end(b):
    """振り子 第8章：指名→「なぜ」の選び直し→正解でクリア、⭐️が付く"""
    pg = page(b, FURI)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("""() => { const m = window.__mg; m.startChapter('ch8');
      const S = m.state; ['chizuru','ao','okuma','tachibana','komatsu'].forEach(p => S.seq['talk:' + p] = 1); }""")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "聞く", "宮下千鶴", "事件のこと"); click(pg, "聞く", "宮下蒼", "事件のこと")
    click(pg, "推理", "蒼"); assert "確かめておくこと" in msg(pg)   # 手帳を見ていない
    click(pg, "移動", "2階の居間"); click(pg, "調べる", "仏壇")
    click(pg, "推理", "千鶴"); assert "18時15分" in msg(pg)
    click(pg, "推理", "蒼")
    for _ in range(8):
        click(pg, "つぎへ")
    click(pg, "祖母を警察に"); assert "自首" in msg(pg)
    click(pg, "長尾を憎んで")
    click(pg, "手帳を最後まで読む")
    for _ in range(30):
        if pg.locator("#cmd button", has_text="作品選択へ").count():
            break
        click(pg, "つぎへ")
    assert "完" in msg(pg)
    assert state(pg)["v"]["miss"] == 2
    assert "furiko" in pg.evaluate("JSON.parse(localStorage.getItem('mg:cleared'))")
    return pg.errs


@test
def fuyu_ch2_search(b):
    """冬の汐見 第2章：切り抜きを三島に見せ、縮刷版を言葉で探すと記事が見つかる"""
    pg = page(b, FUYU)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("() => { const m = window.__mg; m.state.items.push('kirinuki', 'photo'); m.startChapter('ch2'); }")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "見せる", "新聞の切り抜き", "三島透"); assert "10月8日" in msg(pg)
    click(pg, "移動", "汐見日報"); click(pg, "調べる", "縮刷版")
    advance(pg); pg.fill("#sq", "東京"); click(pg, "探す"); assert "見つからなかった" in msg(pg)
    advance(pg); pg.fill("#sq", "１０月０８日"); click(pg, "探す"); assert "新社屋落成" in msg(pg)   # 全角・頭の0も同じ
    st = state(pg); assert st["f"].get("article") and st["v"]["searches"] == 2
    return pg.errs


@test
def fuyu_ch8_end(b):
    """冬の汐見 第8章：浜で佐伯と話し、指名→「名前」の問い→クリアで⭐️"""
    pg = page(b, FUYU)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("""() => { const m = window.__mg; m.startChapter('ch8');
      ['kuga','kuroda','nonomura','gondo','shujin'].forEach(p => m.state.seq['talk:' + p] = 1); }""")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    for _ in range(5):
        click(pg, "つぎへ")
    click(pg, "聞く", "佐伯修", "昭和16年の火事")
    click(pg, "推理", "佐伯"); assert "伝えなければ" in msg(pg) or "その前に" in msg(pg)
    click(pg, "聞く", "佐伯修", "引き揚げ船のこと"); click(pg, "聞く", "佐伯修", "2月10日の夜")
    click(pg, "推理", "黒田"); click(pg, "推理", "佐伯")
    click(pg, "つぎへ"); click(pg, "つぎへ")
    sd = pg.evaluate("window.__mg.sound"); assert sd["deduce"] and sd["bgm"] == "fuyu_final", sd   # 第8章の推理は専用の曲
    click(pg, "佐伯本人"); click(pg, "秘書の野々村"); click(pg, "つぎへ")
    click(pg, "ホテルの押し入れ"); click(pg, "つぎへ"); click(pg, "つぎへ")
    click(pg, "久我海運の荷札ひも")
    for _ in range(5):
        click(pg, "つぎへ")
    click(pg, "盗んだ"); click(pg, "託された")
    for _ in range(30):
        if pg.locator("#cmd button", has_text="作品選択へ").count():
            break
        click(pg, "つぎへ")
    assert "完" in msg(pg) and state(pg)["v"]["miss"] == 3
    assert pg.evaluate("window.__mg.sound")["bgm"] == "fuyu_ending"
    assert "fuyu-shiomi" in pg.evaluate("JSON.parse(localStorage.getItem('mg:cleared'))")
    return pg.errs


@test
def epilogue_clear(b):
    """隠しエピローグ：5章を回って封筒を汐見の浜で開け、志乃の手紙で終わる"""
    pg = page(b, EPI)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    click(pg, "調べる", "祖父の箱"); click(pg, "調べる", "新聞")
    click(pg, "移動", "宮下時計店")
    click(pg, "見せる", "佐伯修の封筒", "宮下千鶴"); assert "もう少し" in msg(pg)
    click(pg, "聞く", "宮下千鶴", "手帳のこと"); click(pg, "聞く", "宮下千鶴", "母のこと")
    assert len(state(pg)["docs"]) == 4                      # 取材メモ・手帳2つ・美代子への手紙
    click(pg, "見せる", "佐伯修の封筒", "宮下千鶴")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    # 第2章：黒田邸と川崎
    click(pg, "聞く", "黒田タキ", "黒田惣一郎のこと"); click(pg, "聞く", "黒田タキ", "黒田惣一郎のこと")
    assert "為替" in msg(pg)
    click(pg, "移動", "野々村家"); click(pg, "聞く", "野々村静", "野々村のこと")
    click(pg, "移動", "黒田邸"); click(pg, "調べる", "玄関")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    # 第3章：汐見
    click(pg, "聞く", "汐見署の警部", "沖田のこと"); click(pg, "聞く", "マコト", "沖田のこと")
    click(pg, "調べる", "沖田の遺品の箱")
    click(pg, "移動", "磯村の下宿"); click(pg, "聞く", "磯村", "1960年12月のこと"); click(pg, "聞く", "磯村", "六十年のこと")
    click(pg, "移動", "磯辺町"); click(pg, "聞く", "吾助の孫・健治", "昭和16年の火事")
    click(pg, "移動", "汐見署"); click(pg, "聞く", "マコト", "いまのこと")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    # 第4章：信州
    click(pg, "聞く", "信州の寺の住職", "本物の久我誠一郎"); click(pg, "聞く", "信州の寺の住職", "父のこと")
    click(pg, "移動", "寺の墓地"); click(pg, "調べる", "名前のない小さな石")
    click(pg, "移動", "寺の本堂"); click(pg, "調べる", "山門")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    # 終章
    click(pg, "調べる", "墓石"); click(pg, "聞く", "宮下千鶴", "これからのこと")
    click(pg, "移動", "汐見の浜"); click(pg, "調べる", "波打ちぎわ")
    texts = []
    for _ in range(80):
        if pg.locator("#cmd button", has_text="作品選択へ").count():
            break
        texts.append(msg(pg)); click(pg, "つぎへ")
    assert any("名前は、聞かないでおきます" in t for t in texts)
    assert any("毎月来てくれてありがとう" in t for t in texts)
    # エンディングの全ページが、欠けずに順番どおり出る
    flat = lambda s: "".join(s.split())
    shown = [flat(t) for t in texts]
    pages = json.loads((ROOT / "games/epilogue/src/game.json").read_text())["endings"]["main"]["pages"]
    at = [next(i for i, t in enumerate(shown) if flat(p) == t) for p in pages]
    assert at == sorted(at) and at[-1] - at[0] == len(pages) - 1, at
    assert len(state(pg)["docs"]) == 7
    assert "汐見ミステリー 完" in msg(pg)
    return pg.errs

@test
def you_shomei_ch1(b):
    """署名のない記事 第1章：全員と話し、手すりを調べ、大野と約束し、柏木の電話のあと客室に戻ると夜の場面で章が終わる"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    assert "現場ノート" in pg.locator("#cmd button.nb").inner_text()
    click(pg, "移動", "帳場"); advance(pg)
    click(pg, "聞く", "佳代子", "いまのこと"); advance(pg)
    click(pg, "聞く", "村瀬", "いまのこと"); advance(pg)
    goes = lambda: (click(pg, "移動"), pg.inner_text("#cmd"), pg.locator("#cmd button", has_text="もどる").first.click())[1]
    m = goes(); assert "客室" in m and "大浴場" not in m and "大野の部屋" not in m, m   # 場所は1つずつ開く
    click(pg, "移動", "客室"); advance(pg)
    click(pg, "聞く", "タエ", "いまのこと"); advance(pg)
    m = goes(); assert "大浴場" in m and "大野の部屋" not in m, m
    click(pg, "調べる", "スマホ"); advance(pg)
    click(pg, "移動", "大浴場"); advance(pg)
    click(pg, "調べる", "手すり"); assert "お待ちです" in msg(pg); advance(pg)
    click(pg, "聞く", "宗一", "いまのこと"); advance(pg)
    click(pg, "移動", "大野の部屋"); advance(pg)
    click(pg, "聞く", "大野", "いまのこと"); advance(pg)
    click(pg, "聞く", "大野", "2008年の火災"); advance(pg)
    click(pg, "調べる", "封筒"); assert "三島様" in msg(pg); advance(pg)
    click(pg, "移動", "客室"); advance(pg)
    assert not pg.evaluate("window.__mg.state.f.night_ready")           # タエの晩酌の話を聞くまでは日が暮れない
    assert "タエ" in pg.inner_text("#here")
    click(pg, "聞く", "タエ", "大野さんのこと"); advance(pg)               # 客室にいれば、蒼に話しかけなくても夜の場面へ
    S = pg.evaluate("window.__mg.state")
    assert S["f"].get("night") and {"ono_hiza", "ono_yakusoku", "ao_tesuri", "soichi_boiler", "tae_banshaku"} <= {c.get("id") for c in S["cards"]}, S["f"]
    pg.wait_for_function("window.__mg.state.chapter === 'ch2'", timeout=10000)   # 夜の場面のあと、第2章へ
    return pg.errs


@test
def you_shomei_ch1_night(b):
    """署名のない記事 第1章：客室の外で全部そろうと「客室に戻ろう」と出て、客室に入ると夜の場面"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("""() => { const S = window.__mg.state;
      ['k_ima', 't_ima', 's_ima', 'o_hiza', 'promise', 'tesuri', 'call'].forEach(k => S.f[k] = true); }""")
    click(pg, "移動", "帳場"); advance(pg)
    click(pg, "聞く", "村瀬", "いまのこと"); advance(pg)
    assert not pg.evaluate("window.__mg.state.f.night_ready")
    pg.evaluate("window.__mg.state.f.t_ono = true")
    click(pg, "聞く", "村瀬", "いまのこと"); advance(pg)
    assert pg.evaluate("window.__mg.state.f.night_ready") and not pg.evaluate("window.__mg.state.f.night")
    assert "客室に戻ろう" in " ".join(pg.evaluate("window.__mg.toastLog"))
    click(pg, "移動", "客室"); advance(pg)
    pg.wait_for_function("window.__mg.state.chapter === 'ch2'", timeout=10000)
    return pg.errs


@test
def talk_pause(b):
    """talkPause（陽の名で）：聞く・調べるの返事のあとは「つぎへ」1つだけになり、押すと元のボタンに戻る。汐見シリーズは今までどおり"""
    pg = page(b, TEN, cleared=["you-shomei"])
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    click(pg, "聞く", "根岸", "いまのこと"); msg(pg)
    labels = [x.strip() for x in pg.locator("#cmd button").all_inner_texts()]
    assert labels == ["つぎへ"], labels
    advance(pg)                                             # 長い文は4行ずつ。「つぎへ」で続きを読み終える
    assert "いまのこと" in pg.inner_text("#cmd")             # 同じ人の話題に戻る
    assert pg.locator("#msgbox").is_visible() and not pg.locator("#msg").is_visible()   # 枠は残したまま文を消す（ボタンの位置が動かない）
    click(pg, "もどる"); click(pg, "調べる", "かもめ"); msg(pg)
    assert pg.locator("#msg").is_visible()                  # 次の文で出る
    assert [x.strip() for x in pg.locator("#cmd button").all_inner_texts()] == ["つぎへ"]
    advance(pg)
    assert "何を調べる" in pg.inner_text("#cmd") or "かもめ" in pg.inner_text("#cmd")
    import json as J
    for g in ("shiomi-port", "kamomejima", "furiko", "fuyu-shiomi", "epilogue"):   # 汐見シリーズは入れない
        assert not J.loads((ROOT / f"games/{g}/src/game.json").read_text(encoding="utf-8")).get("talkPause"), g
    return pg.errs


@test
def fixed_layout(b):
    """fixedLayout（陽の名で）：文の枠は高さが変わらず、長い文は4行ずつ「つぎへ」で続きが出る。メニューと「だれに聞く？」でボタンの並びはじめと記録の位置が同じ"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch2"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch2' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    tops = lambda: pg.evaluate("[...document.querySelectorAll('#cmd .grid button')].map(b => Math.round(b.getBoundingClientRect().top))")
    nb = lambda: round(pg.locator("#cmd button.nb").bounding_box()["y"])
    box = lambda: round(pg.locator("#msgbox").bounding_box()["height"])
    t0, n0, h0 = tops()[0], nb(), box()
    click(pg, "聞く")
    assert tops()[0] == t0 and nb() == n0, (t0, tops(), n0, nb())
    pg.locator("#cmd button", has_text="もどる").first.click()
    click(pg, "調べる", "扉の外")                            # 長い文
    full = pg.evaluate("window.__mg.said")
    pg.locator("#msgbox").click()
    first = pg.locator("#msg").inner_text()
    assert len(first) < len(full) and box() == h0, (first, box(), h0)
    assert tops()[0] == t0                                  # 「つぎへ」も同じ位置
    pg.locator("#cmd button", has_text="つぎへ").click(); pg.locator("#msgbox").click()
    assert pg.locator("#msg").inner_text() != first and box() == h0
    advance(pg)
    assert tops()[0] == t0 and box() == h0
    return pg.errs


STEPS = (ROOT / "common/tests/fixtures/steps/index.html").as_uri()


@test
def fit_screen(b):
    """固定配置（fixedLayout）：縦の短い端末でも1画面に収まる（縮むのは場所の絵だけ）。場所名は見出しの2段目に1行で出し、省かず、長いときだけ文字を縮める。丸ボタンとは重ならない"""
    for w, h in [(375, 560), (402, 600), (402, 680)]:
        pg = page(b, STEPS)
        pg.set_viewport_size({"width": w, "height": h})
        pg.click("#title >> text=はじめから"); pg.wait_for_timeout(300)
        click(pg, "聞く")
        name = "「しらなみ」・整備区画のいちばん奥の通路"
        pg.evaluate(f"document.querySelector('#locname .nm').textContent='{name}'; window.dispatchEvent(new Event('resize'))")
        r = pg.evaluate("""(() => { const d = document.scrollingElement, nm = document.querySelector('#locname .nm'), N = nm.getBoundingClientRect(), R = document.querySelector('#hdr-r').getBoundingClientRect(),
            btn = document.querySelector('#cmd .grid button').getBoundingClientRect();
            return {over: d.scrollHeight - innerHeight, below: N.top >= R.bottom - 0.5, fits: nm.scrollWidth <= nm.clientWidth, h: N.height, fs: getComputedStyle(nm).fontSize, text: nm.textContent, bh: btn.height}; })()""")
        assert r["over"] <= 0, (w, h, r)                       # 縦にはみ出さない
        assert r["below"], (w, h, r)                           # 場所名は丸ボタンの下の段（重ならない）
        assert r["fits"] and r["h"] < 30 and r["text"] == name, (w, h, r)   # 1行・省かない（入らなければ縮む）
        assert r["bh"] >= 44, (w, h, r)                        # ボタンは 44px 以上
        bd = pg.evaluate("(() => { const b = document.querySelector('#nbn'); b.textContent = '1'; b.style.display = 'flex'; const r = b.getBoundingClientRect(); return [r.width, r.height]; })()")
        assert abs(bd[0] - bd[1]) < 0.5, bd                      # 新着の数のバッジは正円
        pg.context.close()
    return []


@test
def teisei_ch1(b):
    """第3作 第1章：部屋でニュース・コピー・蒼への電話がそろうと汐見へ。倉庫の表と裏・女将の話で支局が開き、榊原にコピーを見せると章の終わりの整理へ（準必須は一度だけ確かめる）"""
    pg = page(b, TEI, cleared=["you-shomei", "you-tenraku"])
    dismiss(pg); pg.click("text=はじめから"); pg.click("#bGo"); advance(pg)
    if overlay(pg): pg.click("#card")
    S = lambda: state(pg)
    bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
    assert bgm() is None                                       # 部屋は無音寄り
    assert "宮下蒼" not in pg.inner_text("#here") and "柏木" not in pg.inner_text("#here")   # 電話の相手は名前の札に出さない
    click(pg, "電話")
    assert "柏木礼子" not in pg.inner_text("#cmd")              # 柏木は蒼と話したあと
    click(pg, "宮下蒼")
    t = pg.inner_text("#cmd")
    assert "相談する" not in t and "3枚目の記事" not in t, t    # 電話がつながる前は、相談も先の話題も開かない
    click(pg, "いまのこと"); advance(pg)
    assert not S()["f"].get("t_ao_ima")                        # 先にニュースとコピーを見る
    click(pg, "調べる", "ノートパソコン"); advance(pg)
    click(pg, "調べる", "3枚目のコピー"); advance(pg)
    assert "kirinuki3" in S()["items"]
    click(pg, "電話", "宮下蒼", "いまのこと")
    advance(pg)
    assert "柏木さんに、まだ連絡" in msg(pg)                    # 準必須（柏木）の確かめ
    pg.locator("#cmd button", has_text="進む").click(); advance(pg)
    assert S()["f"].get("__step_ch1") == "s2" and S()["loc"] == "street", (S()["f"], S()["loc"])
    assert bgm() == "you_daily"                                # 汐見で町の昼の曲
    assert "支局" not in pg.inner_text("#cmd")                 # 支局はまだ開かない
    click(pg, "聞く", "干物屋の女将", "いまのこと"); advance(pg)
    click(pg, "移動", "港の倉庫の前"); advance(pg)
    click(pg, "調べる", "倉庫の表"); advance(pg)
    click(pg, "調べる", "倉庫の裏手"); advance(pg)
    click(pg, "移動", "汐見支局")
    assert "女将さんに、倉庫のこと" in msg(pg)
    pg.locator("#cmd button", has_text="進む").click(); advance(pg)
    assert S()["f"].get("__step_ch1") == "s3" and bgm() is None   # 支局は無音寄り
    click(pg, "聞く", "支局長の榊原", "いまのこと"); advance(pg)
    click(pg, "見せる", "3枚目", "支局長の榊原")
    advance(pg)
    assert "2023年の記事のこと" in msg(pg)
    pg.locator("#cmd button", has_text="進む").click()
    for _ in range(40):
        if S().get("chapter") == "ch2": break
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        elif overlay(pg): pg.locator("#card, #modal").first.click()
        pg.wait_for_timeout(100)
    assert S().get("chapter") == "ch2"                          # 章の終わりの整理のあと、第2章へ
    assert len(S()["cards"]) >= 5, S()["cards"]
    return []


@test
def teisei_ch2(b):
    """第3作 第2章：西岡の案内で倉庫に入り、なくなった品・破損の偏り・保管庫で営業所が開く。所長の話とデジタコで、駿の拒絶と章の終わりの整理へ"""
    pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    pg.select_option(".dbg-jump select", "ch2"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch2' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    S = lambda: state(pg)
    assert "倉庫の中" not in pg.inner_text("#cmd")              # 中に入るのは、西岡が通してから
    click(pg, "聞く", "西岡", "いまのこと"); advance(pg)
    assert S()["loc"] == "office"
    click(pg, "聞く", "西岡", "なくなった品"); advance(pg)
    click(pg, "聞く", "西岡", "破損のこと"); advance(pg)
    click(pg, "移動", "保管庫の前"); advance(pg)
    click(pg, "調べる", "鍵付きのケージ"); advance(pg)
    click(pg, "移動", "配送会社の営業所")
    assert "あの記事のこと" in msg(pg)                         # 準必須（杉本さんにコピーを見せる）の確かめ
    pg.locator("#cmd button", has_text="進む").click(); advance(pg)
    assert S()["f"].get("__step_ch2") == "s2"
    click(pg, "聞く", "営業所長", "いまのこと"); advance(pg)
    click(pg, "調べる", "事務所のモニター")
    advance(pg)
    assert "ドライバーの人の話" in msg(pg)
    pg.locator("#cmd button", has_text="進む").click()
    seen, here_in_lot = "", None
    for _ in range(60):
        if S().get("chapter") == "ch3": break
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        seen += msg(pg)
        if "駐車場" in pg.inner_text("#locname") and here_in_lot is None: here_in_lot = pg.inner_text("#here")
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        elif overlay(pg): pg.locator("#card, #modal").first.click()
        pg.wait_for_timeout(100)
    assert "前も、やってない" in seen, seen[-300:]              # 駿の拒絶（章のフック）
    assert here_in_lot == "", here_in_lot                      # 駐車場の場面に、営業所の人の名札を出さない
    assert S().get("chapter") == "ch3"                         # 第3章へ続く
    assert {"gaiyo", "hason", "cage", "shocho"} <= {c.get("id") for c in S()["cards"]}, S()["cards"]
    return []


@test
def no_double_tap_zoom(b):
    """ダブルタップで拡大しない：ゲームと作品選択の body・ボタンに touch-action: manipulation。ピンチ拡大（gesturestart）は止めない"""
    pg = page(b, TEI)
    ta = pg.evaluate("[getComputedStyle(document.body).touchAction, getComputedStyle(document.querySelector('button')).touchAction]")
    assert ta == ["manipulation", "manipulation"], ta
    stopped = pg.evaluate("(() => { const e = new Event('gesturestart', {cancelable: true}); dispatchEvent(e); return e.defaultPrevented; })()")
    assert not stopped   # 字や絵を大きくして見たい人のために、ピンチは止めない
    # 入力欄・選択は16px以上（iOSのフォーカス時の自動拡大を防ぐ）。手帳の検索欄と絞り込みで確かめる
    pg2 = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    small = pg2.evaluate("[...document.querySelectorAll('input, select, textarea')].filter(e => !['checkbox','range','radio'].includes(e.type) && parseFloat(getComputedStyle(e).fontSize) < 16).map(e => e.outerHTML.slice(0, 60))")
    assert not small, small
    pg.goto((ROOT / "index.html").as_uri())
    assert pg.evaluate("getComputedStyle(document.body).touchAction") == "manipulation"
    return []


@test
def step_semi_hold(b):
    """「もう少し聞く」を選ぶと、場所の指定のないステップは待つ。助手に相談すると次へ進む（第3作 第3章のステップ2で確かめる）"""
    pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    pg.select_option(".dbg-jump select", "ch3"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch3' && document.getElementById('title').classList.contains('hide')", timeout=90000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    S = lambda: state(pg)
    for a in [("聞く", "榊原", "いまのこと"), ("聞く", "榊原", "篠原梓のこと"), ("移動", "支局の資料室"), ("聞く", "篠原梓", "いまのこと"), ("調べる", "机の上の年表"), ("聞く", "篠原梓", "載り方のこと")]:
        if a[1] == "榊原" and a[2] == "篠原梓のこと": continue   # 梓に会う前は話題がない
        click(pg, *a); advance(pg)
    if pg.locator("#cmd button", has_text="進む").count(): pg.locator("#cmd button", has_text="進む").click(); advance(pg)
    assert S()["f"].get("__step_ch3") == "s2", S()["f"].get("__step_ch3")
    click(pg, "調べる", "篠原克己の記事の綴り"); advance(pg)
    click(pg, "聞く", "篠原梓", "克己さんの書き方"); advance(pg)
    pg.locator("#cmd button", has_text="もう少し聞く").click()
    click(pg, "調べる", "壁の棚"); advance(pg)
    assert S()["f"].get("__step_ch3") == "s2"
    click(pg, "電話", "宮下蒼", "相談する")
    for _ in range(20):
        if S()["f"].get("__step_ch3") == "s3": break
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert S()["f"].get("__step_ch3") == "s3"
    return []


@test
def teisei_ch3(b):
    """第3作 第3章：榊原の許しで資料室へ。梓の年表で「載り方」、克己の記事を並べて「書き方」、宇野の話（準必須）、夕方に検証の打ち切りと梓の頼み。資料室だけ専用の曲"""
    pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    pg.select_option(".dbg-jump select", "ch3"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch3' && document.getElementById('title').classList.contains('hide')", timeout=90000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    S = lambda: state(pg)
    bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
    assert bgm() is None                                       # 支局の編集部は無音寄り
    assert "支局の資料室" not in pg.inner_text("#cmd")          # 資料室は、榊原に申し込んでから
    click(pg, "聞く", "榊原", "いまのこと"); advance(pg)
    click(pg, "移動", "支局の資料室"); advance(pg)
    assert bgm() == "you_archive"                              # 資料室の曲
    click(pg, "聞く", "篠原梓", "いまのこと"); advance(pg)
    click(pg, "調べる", "机の上の年表"); advance(pg)
    click(pg, "聞く", "篠原梓", "載り方のこと")
    advance(pg)
    assert "梓さんのこと" in msg(pg)                            # 準必須（榊原に梓のことを聞く）の確かめ
    pg.locator("#cmd button", has_text="進む").click(); advance(pg)
    assert S()["f"].get("__step_ch3") == "s2"
    assert "宇野" in pg.inner_text("#here")                     # 元支局員が閲覧に来る
    click(pg, "調べる", "篠原克己の記事の綴り"); advance(pg)
    click(pg, "聞く", "篠原梓", "克己さんの書き方")
    advance(pg)
    assert "昔の支局の人" in msg(pg)                            # 準必須（宇野の話）の確かめ。ここでは聞いてから進む
    pg.locator("#cmd button", has_text="もう少し聞く").click()
    click(pg, "聞く", "宇野", "いまのこと"); advance(pg)
    assert S()["f"].get("__step_ch3") == "s2"                  # 「もう少し聞く」のあとは、準必須がそろうまで待つ（1手で進まない）
    if pg.locator("#cmd button", has_text="篠原克己のこと").count(): click(pg, "篠原克己のこと")
    else: click(pg, "聞く", "宇野", "篠原克己のこと")
    advance(pg)
    assert S()["f"].get("__step_ch3") == "s3" and bgm() is None   # 夕方は曲を止める
    assert "宇野" not in pg.inner_text("#here")
    click(pg, "聞く", "篠原梓", "検証のこと"); advance(pg)
    click(pg, "調べる", "社内通知の綴り"); advance(pg)
    click(pg, "聞く", "篠原梓", "検証の資料のこと")
    advance(pg)
    assert "検証のこと" in msg(pg)                              # 準必須（榊原に検証のことを聞く）の確かめ
    pg.locator("#cmd button", has_text="進む").click()
    seen, night_bg = "", None
    for _ in range(60):
        if S().get("chapter") == "ch4": break
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        seen += msg(pg)
        if "汐見の宿" in pg.inner_text("#locname"): night_bg = pg.evaluate("getComputedStyle(document.getElementById('backdrop')).backgroundImage")
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert "直さなかった間違い" in seen, seen[-300:]           # 章末の整理（誤りは2層）
    assert night_bg and "yado-night" in night_bg, night_bg     # 宿の夜は、夜の宿の絵
    assert S().get("chapter") == "ch4"
    assert {"norikata", "kakikata", "uno", "kensho", "tsuchi"} <= {c.get("id") for c in S()["cards"]}, S()["cards"]
    return []


@test
def teisei_ch10(b):
    """第3作 第10章：早苗の便りと4枚目。柏木の第4回の企画は、どちらを選んでも降りる。予告なしに資料室へ→新しい綴じ方。陽が手を引っこめたことを梓に話し、4枚目を見せて託す（話す前は渡さない）。梓は自分で決めていた。駅で「陽さんの分」。クリアで完結"""
    for pick in ("十日で、書きます", "この件は、書きません"):
        pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
        pg.select_option(".dbg-jump select", "ch10"); pg.click(".dbg-jump button")
        pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch10' && document.getElementById('title').classList.contains('hide')", timeout=300000)
        advance(pg)
        if pg.locator("#card").is_visible(): pg.click("#card")
        S = lambda: state(pg)
        def talk(person, topic):
            for _ in range(3):
                if pg.locator("#cmd button", has_text="聞く").count(): break
                if pg.locator("#cmd button", has_text="もどる").count(): pg.locator("#cmd button", has_text="もどる").first.click(); pg.wait_for_timeout(100)
            click(pg, "聞く", person, topic); advance(pg)
        def through(stop):
            for _ in range(80):
                if stop(): return
                if pg.locator("#docview").count(): pg.click("#docview button"); continue
                if overlay(pg): pg.locator("#card, #modal").first.click(); continue
                if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
                pg.wait_for_timeout(100)
        assert pg.evaluate("window.__mg.sound")["bgm"] == "you_ending"
        click(pg, "調べる", "早苗からの封筒"); advance(pg)
        assert "kirinuki4" in S()["items"]
        click(pg, "電話", "蒼", "いまのこと"); advance(pg)
        click(pg, "電話", "柏木", "次の企画"); advance(pg)
        pg.locator("#cmd button", has_text=pick).first.click(); advance(pg)
        through(lambda: S()["loc"] == "shiryo" and not pg.locator("#cmd button", has_text="つぎへ").count())
        log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
        assert "記者を辞めようと思います" in log and "裏は、載ってから取ればいい" in log, pick
        click(pg, "調べる", "机の上のファイル"); advance(pg)
        talk("篠原梓", "いまのこと")
        through(lambda: not pg.locator("#cmd button", has_text="つぎへ").count())
        assert S()["f"].get("__step_ch10") == "s3"
        click(pg, "見せる", "4枚目", "篠原梓"); advance(pg)
        assert "kirinuki4" in S()["items"] and not S()["f"].get("takushita")   # 話す前は渡さない
        talk("篠原梓", "話しておきたいこと")
        click(pg, "見せる", "4枚目", "篠原梓"); advance(pg)
        assert "kirinuki4" not in S()["items"] and S()["f"].get("takushita")
        talk("篠原梓", "これからのこと")
        through(lambda: S()["loc"] == "station" and not pg.locator("#cmd button", has_text="つぎへ").count())
        talk("篠原梓", "いまのこと")
        click(pg, "調べる", "梓の紙袋")
        through(lambda: "プレイ時間" in pg.inner_text("body"))
        log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
        assert "紙に手を伸ばしかけて、やめたんです" in log and "この件で、傷ついた人は、誰ですか" in log and "陽さんの分です" in log and "書き手は、もう私じゃない" in log
        assert "最後の訂正 完" in pg.inner_text("body")
        assert "you-teisei" in pg.evaluate("localStorage.getItem('mg:cleared') || ''")
        assert {"sanae4", "kikaku4", "kisoku"} <= {c.get("id") for c in S()["cards"]}
        assert pg.errs == [], pg.errs
        pg.close()
    return []


@test
def teisei_ch9(b):
    """第3作 第9章：支局長室は曲なし。梓が話し、紙を選ぶのは梓で、陽は心の声と一言だけ（矛盾をつく3回）→榊原が「私です」と認める。宿で訂正記事の軸を選ぶと最終回の文が変わる。四日後、一面の検証記事・梓の綴じ方・榊原の三行・駿の控え。第10章へ"""
    for pick, lead in (("名前を出された三人", "名前は、記事が終わっても"), ("デスクと裏取り", "記事は、一人では出ない")):
        pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
        pg.select_option(".dbg-jump select", "ch9"); pg.click(".dbg-jump button")
        pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch9' && document.getElementById('title').classList.contains('hide')", timeout=240000)
        advance(pg)
        if pg.locator("#card").is_visible(): pg.click("#card")
        S = lambda: state(pg)
        bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
        def talk(person, topic):
            for _ in range(3):
                if pg.locator("#cmd button", has_text="聞く").count(): break
                if pg.locator("#cmd button", has_text="もどる").count(): pg.locator("#cmd button", has_text="もどる").first.click(); pg.wait_for_timeout(100)
            click(pg, "聞く", person, topic); advance(pg)
        def through(stop):
            for _ in range(80):
                if stop(): return
                if pg.locator("#docview").count(): pg.click("#docview button"); continue
                if overlay(pg): pg.locator("#card, #modal").first.click(); continue
                if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
                pg.wait_for_timeout(100)
        assert bgm() is None                                     # 支局長室のステップは無音
        talk("篠原梓", "いまのこと")
        click(pg, "移動", "支局長室"); advance(pg)
        talk("榊原", "いまのこと")
        talk("榊原", "2023年の記事")
        contra(pg, "榊原の言い分（1）", "初稿"); advance(pg)
        talk("榊原", "実名の判断")
        contra(pg, "榊原の言い分（2）", "克己の取材メモ"); advance(pg)
        talk("榊原", "検証のこと")
        contra(pg, "榊原の言い分（3）", "克己の取材メモ"); advance(pg)
        assert S()["f"].get("__step_ch9") in (None, "s1")
        talk("榊原", "2023年のデスク")
        log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
        assert "君の父さんは、ちゃんと書いていた" in log and "この人は、もう、自分で選べる" in log   # 紙を選ぶのは梓、陽は手を引っこめる
        through(lambda: S()["loc"] == "yado" and not pg.locator("#cmd button", has_text="つぎへ").count())
        assert bgm() == "you_ending"
        click(pg, "調べる", "ノートパソコン"); advance(pg)
        click(pg, "電話", "柏木", "連載のこと"); advance(pg)
        pg.locator("#cmd button", has_text=pick).first.click(); advance(pg)
        through(lambda: S()["loc"] == "shiryo" and not pg.locator("#cmd button", has_text="つぎへ").count())
        log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
        assert lead in log and "倉庫の管理責任者の男性" in log and "西岡" not in log.split(lead)[1].split("蒼は、画面を読み終えて")[0], pick   # 最終回は、逮捕前の人の名前を書かない
        click(pg, "調べる", "今朝の紙面"); through(lambda: not pg.locator("#cmd button", has_text="つぎへ").count() and not pg.locator("#docview").count())
        talk("篠原梓", "載り方のこと")
        click(pg, "移動", "支局長室"); advance(pg)
        talk("榊原", "いまのこと"); talk("榊原", "引き継ぎのこと")
        click(pg, "調べる", "机の上の封筒"); advance(pg)
        click(pg, "移動", "港の倉庫の前"); advance(pg)
        talk("井上", "いまのこと"); talk("井上", "控えのこと")
        if pg.locator("#cmd button", has_text="もう少し聞く").count():   # 準必須（蓮の電話）の確かめ
            pg.locator("#cmd button", has_text="もう少し聞く").click()
            click(pg, "電話", "真柴", "新聞のこと"); advance(pg)
        for _ in range(60):
            if S().get("chapter") == "ch10": break
            if overlay(pg): pg.locator("#card, #modal").first.click(); continue
            if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
            pg.wait_for_timeout(100)
        assert S().get("chapter") == "ch10"                   # 章の終わりから第10章へ
        assert {"sakaki_genko", "sakaki_keisatsu", "sakaki_kensho", "sakaki_mitome"} <= {c.get("id") for c in S()["cards"]}, S()["cards"]
        assert pg.errs == [], pg.errs
        pg.close()
    return []


@test
def teisei_ch8(b):
    """第3作 第8章：西岡の言い分を3段で崩す（揺れ→振動の実測とデジタコ、入力しただけ→控え、処理漏れ→廃棄の計量票、58→蓮の帳簿）。認める場面は曲を止める"""
    pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    pg.select_option(".dbg-jump select", "ch8"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch8' && document.getElementById('title').classList.contains('hide')", timeout=220000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    S = lambda: state(pg)
    bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
    def through(stop):
        for _ in range(80):
            if stop(): return
            if pg.locator("#docview").count(): pg.click("#docview button"); continue
            if overlay(pg): pg.locator("#card, #modal").first.click(); continue
            if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
            pg.wait_for_timeout(100)
    def talk(person, topic):
        if pg.locator("#cmd button", has_text=topic).count(): click(pg, topic)
        else:
            for _ in range(3):
                if pg.locator("#cmd button", has_text="聞く").count(): break
                if pg.locator("#cmd button", has_text="もどる").count(): pg.locator("#cmd button", has_text="もどる").first.click(); pg.wait_for_timeout(100)
            click(pg, "聞く", person, topic)
        advance(pg)
    assert bgm() == "common_deduce"
    talk("西岡", "いまのこと")
    contra(pg, "西岡：到着時の破損", "振動の実測の記録"); advance(pg)
    assert S()["f"].get("__step_ch8") in (None, "s1")         # 揺れだけでは、まだ崩しきれない
    contra(pg, "西岡：到着時の破損", "デジタコ（衝撃）"); advance(pg)
    through(lambda: S()["f"].get("__step_ch8") == "s2" and not pg.locator("#cmd button", has_text="つぎへ").count())
    talk("西岡", "破損の申告のこと")
    contra(pg, "西岡の言い分（2）", "駿の納品書控え"); advance(pg)
    through(lambda: S()["loc"] == "hokanko" and S()["f"].get("at8_ren") and not pg.locator("#cmd button", has_text="つぎへ").count())
    assert "真柴" in pg.inner_text("#here") or "店主" in pg.inner_text("#here")   # 蓮が搬出口から来る
    talk("西岡", "保管庫の不足のこと")
    if not any(c.get("id") == "haiki" for c in S()["cards"]): talk("宮下蒼", "廃棄の記録")
    contra(pg, "西岡の言い分（3）", "廃棄は白"); advance(pg)
    talk("真柴", "帳簿のこと")
    contra(pg, "西岡の言い分（3）", "真柴蓮の帳簿"); advance(pg)
    talk("西岡", "どうして")
    assert pg.evaluate("window.__mg.sim.probe().bgm") is None or bgm() == "you_ending"   # 認める場面は曲を止める（章の終わりまで進んでいれば結果画面の曲）
    for _ in range(60):
        if S().get("chapter") == "ch9": break
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert S().get("chapter") == "ch9"                       # 章の終わりから第9章へ
    assert {"nyuryoku", "shori", "choubo", "jihaku"} <= {c.get("id") for c in S()["cards"]}, S()["cards"]
    return []


@test
def teisei_ch7(b):
    """第3作 第7章：梓の「見ないふり」と、開けていなかった箱。梓が自分で電話して早苗の家へ。克己の手紙を読む（曲を止める）。蒼の帰還、デジタコの夜で「駿が運んで売った」読みを崩す（矛盾をつく）。蓮と梓の、その場にいない者同士の応酬"""
    pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    pg.select_option(".dbg-jump select", "ch7"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch7' && document.getElementById('title').classList.contains('hide')", timeout=200000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    S = lambda: state(pg)
    bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
    def through(stop, collect=None):
        for _ in range(80):
            if stop(): return
            if pg.locator("#docview").count(): pg.click("#docview button"); continue
            if overlay(pg): pg.locator("#card, #modal").first.click(); continue
            if collect is not None: collect.append(msg(pg))
            if pg.locator("#cmd button", has_text="進む").count(): pg.locator("#cmd button", has_text="進む").click(); continue
            if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
            pg.wait_for_timeout(100)
    def talk(person, topic):
        if pg.locator("#cmd button", has_text=topic).count(): click(pg, topic)
        else:
            for _ in range(3):
                if pg.locator("#cmd button", has_text="聞く").count(): break
                if pg.locator("#cmd button", has_text="もどる").count(): pg.locator("#cmd button", has_text="もどる").first.click(); pg.wait_for_timeout(100)
            click(pg, "聞く", person, topic)
        advance(pg)
    assert bgm() == "you_memory"
    click(pg, "調べる", "棚の箱"); advance(pg)
    talk("篠原梓", "箱のこと")
    talk("篠原梓", "一緒に行くか")
    through(lambda: S()["loc"] == "sanae" and not pg.locator("#cmd button", has_text="つぎへ").count())
    talk("戸田早苗", "いまのこと")
    click(pg, "調べる", "克己の手紙")
    seen = []
    through(lambda: not pg.locator("#cmd button", has_text="つぎへ").count() and S()["f"].get("l7_tegami"), seen)
    assert any("どちらも、私の記事です" in x for x in seen)
    talk("戸田早苗", "お父さんのこと")
    talk("篠原梓", "手紙をどうするか")
    through(lambda: S()["loc"] == "street" and not pg.locator("#cmd button", has_text="つぎへ").count())
    assert bgm() == "you_daily"
    talk("宮下蒼", "いまのこと")
    for o in ["振動の実測の記録", "デジタコの記録", "デジタコの夜の記録"]:
        click(pg, "調べる", o); advance(pg)
    assert S()["f"].get("__step_ch7") == "s3"
    contra(pg, "真柴商店の買取日", "デジタコ（夜）"); advance(pg)
    assert S()["f"].get("contra_yoru")
    click(pg, "電話", "真柴", "帳簿のこと"); advance(pg)
    assert "梓さんにまだ伝えていない" in msg(pg)                # 準必須（梓への伝言）の確かめ
    pg.locator("#cmd button", has_text="もう少し聞く").click()
    talk("篠原梓", "真柴からの伝言")
    seen = []
    for _ in range(60):
        if S().get("chapter") == "ch8": break
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        seen.append(msg(pg))
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert S().get("chapter") == "ch8"
    assert {"tegami7", "shindo2", "digi_shogeki", "digi_yoru", "ren_yakusoku"} <= {c.get("id") for c in S()["cards"]}, S()["cards"]
    return []


@test
def teisei_ch6(b):
    """第3作 第6章：梓が並べた克己の2023年の手帳で、9月の訪問と早苗のはがき（三枚の紙と同じ字）。早苗の家で、送り主だと認める理由と、梓に渡したい手紙。対面は曲を止める"""
    pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    pg.select_option(".dbg-jump select", "ch6"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch6' && document.getElementById('title').classList.contains('hide')", timeout=180000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    S = lambda: state(pg)
    bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
    def through(stop):
        for _ in range(60):
            if stop(): return
            if pg.locator("#docview").count(): pg.click("#docview button"); continue
            if overlay(pg): pg.locator("#card, #modal").first.click(); continue
            if pg.locator("#cmd button", has_text="進む").count(): pg.locator("#cmd button", has_text="進む").click(); continue
            if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
            pg.wait_for_timeout(100)
    assert bgm() == "you_memory"
    click(pg, "聞く", "篠原梓", "いまのこと"); advance(pg)
    click(pg, "調べる", "9月の頁"); advance(pg)
    click(pg, "調べる", "手帳に挟まっていたはがき"); advance(pg)
    through(lambda: S()["loc"] == "sanae" and not pg.locator("#cmd button", has_text="つぎへ").count())
    assert bgm() is None                                       # 早苗との対面は曲を止める
    click(pg, "聞く", "戸田早苗", "いまのこと"); advance(pg)
    click(pg, "聞く", "戸田早苗", "篠原さんの手帳"); advance(pg)
    click(pg, "聞く", "戸田早苗", "送った理由"); advance(pg)
    assert S()["f"].get("__step_ch6") in (None, "s1", "s2")   # 仏壇に手を合わせるまで進まない（初出の調べ物は必須）
    click(pg, "調べる", "仏壇"); advance(pg)
    through(lambda: S()["f"].get("__step_ch6") == "s3" and not pg.locator("#cmd button", has_text="つぎへ").count())
    click(pg, "聞く", "戸田早苗", "手紙のこと"); advance(pg)
    if pg.locator("#cmd button", has_text="頼みのこと").count(): click(pg, "頼みのこと")
    else: click(pg, "聞く", "戸田早苗", "頼みのこと")
    seen = ""
    for _ in range(60):
        if S().get("chapter") == "ch7": break
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        seen += msg(pg)
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert "少し、考えさせてください" in seen, seen[-300:]
    assert S().get("chapter") == "ch7"
    assert {"houmon", "hagaki", "sanae", "okuri", "tegami"} <= {c.get("id") for c in S()["cards"]}, S()["cards"]
    return []


@test
def teisei_ch5(b):
    """第3作 第5章：梓が並べた検証メモ（初稿は匿名・取材メモ・見分の結果）。宇野の話を見分の結果で崩す（宇野を聞いていれば）。駿が納品書の控えを出す。真柴蓮に情報料を払って買取日を知る"""
    pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    pg.select_option(".dbg-jump select", "ch5"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch5' && document.getElementById('title').classList.contains('hide')", timeout=150000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    S = lambda: state(pg)
    bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
    def through(stop):
        for _ in range(60):
            if stop(): return
            if pg.locator("#docview").count(): pg.click("#docview button"); continue
            if overlay(pg): pg.locator("#card, #modal").first.click(); continue
            if pg.locator("#cmd button", has_text="進む").count(): pg.locator("#cmd button", has_text="進む").click(); continue
            if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
            pg.wait_for_timeout(100)
    assert bgm() == "you_memory"                               # 検証メモは回想の曲
    click(pg, "聞く", "篠原梓", "いまのこと"); advance(pg)
    for o in ["初稿のコピー", "克己の取材メモ", "見分の結果の写し"]:
        click(pg, "調べる", o); advance(pg)
    had_uno = any(c.get("id") == "uno" for c in S()["cards"])
    if had_uno:
        assert S()["f"].get("__step_ch5") in (None, "s1") and S()["loc"] == "shiryo"   # 宇野の話を聞いていたら、崩すまで進まない
        contra(pg, "宇野", "見分の結果"); advance(pg)
        assert S()["f"].get("contra_uno")
    through(lambda: S()["f"].get("__step_ch5") == "s2" and S()["loc"] == "eigyosho" and not pg.locator("#cmd button", has_text="つぎへ").count())
    assert bgm() == "you_daily"
    click(pg, "聞く", "井上駿", "いまのこと"); advance(pg)
    click(pg, "調べる", "駿の納品書控えのファイル"); advance(pg)
    click(pg, "聞く", "井上駿", "破損の決まり"); advance(pg)
    through(lambda: S()["loc"] == "mashiba_out" and not pg.locator("#cmd button", has_text="つぎへ").count())
    click(pg, "移動", "真柴商店の店内"); advance(pg)
    click(pg, "聞く", "真柴商店", "いまのこと"); advance(pg)
    click(pg, "聞く", "真柴商店", "ウニの瓶のこと"); advance(pg)
    click(pg, "聞く", "真柴商店", "買った日のこと"); advance(pg)
    pg.locator("#cmd button", has_text="やめておく").click(); advance(pg)
    assert not S()["f"].get("c5_kaitori")
    click(pg, "聞く", "真柴商店", "買った日のこと"); advance(pg)
    pg.locator("#cmd button", has_text="値切ってみる").click()
    seen = ""
    for _ in range(60):
        if S().get("chapter") == "ch6": break
        if pg.locator("#docview").count(): pg.click("#docview button"); continue
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        seen += msg(pg)
        if pg.locator("#cmd button", has_text="進む").count(): pg.locator("#cmd button", has_text="進む").click(); continue
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert "3月6日" in seen and "二通りに読める" in seen, seen[-300:]
    assert S().get("chapter") == "ch6"
    assert {"shoko", "lot", "kenbun", "hikae", "rule", "ren", "kaitoribi"} <= {c.get("id") for c in S()["cards"]}, S()["cards"]
    return []


@test
def teisei_ch4(b):
    """第3作 第4章：蒼の視点で4つの記録を照合し、行き先のない58ケースを出す（選択式）。白石に連れて行かれ、陽が梓と並べ直す。廃棄業者は白（準必須）。夕方に梓のファイルと、蒼からの振動の実測の電話"""
    pg = page(b, TEI + "?debug", cleared=["you-shomei", "you-tenraku"])
    pg.select_option(".dbg-jump select", "ch4"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch4' && document.getElementById('title').classList.contains('hide')", timeout=120000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    S = lambda: state(pg)
    bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
    assert bgm() == "common_deduce"                            # 蒼の照合は推理の曲
    assert "考える" in pg.inner_text("#cmd")                    # 助手のいない章は「考える」
    click(pg, "調べる", "蒼のノート"); advance(pg)
    assert "全部見てから" in msg(pg)
    for o in ["配送の完了報告の束", "倉庫の入庫記録", "破損の申告の一覧", "廃棄の引取伝票"]:
        click(pg, "調べる", o); advance(pg)
    click(pg, "調べる", "蒼のノート"); advance(pg)
    pg.locator("#cmd button", has_text="84ケース").click(); advance(pg)   # まちがい → もう一度
    pg.locator("#cmd button", has_text="58ケース").click()
    for _ in range(40):
        if pg.locator("#docview").count(): pg.click("#docview button"); continue
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        if S()["f"].get("__step_ch4") == "s2" and S()["loc"] == "shiryo" and not pg.locator("#cmd button", has_text="つぎへ").count(): break
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert S()["loc"] == "shiryo" and bgm() == "you_archive", (S()["loc"], bgm())
    click(pg, "聞く", "篠原梓", "いまのこと"); advance(pg)
    click(pg, "調べる", "梓が並べた表"); advance(pg)
    click(pg, "聞く", "篠原梓", "表のこと")
    advance(pg)
    assert "廃棄業者" in msg(pg)                                # 準必須（廃棄業者）の確かめ
    pg.locator("#cmd button", has_text="もう少し聞く").click()
    click(pg, "聞く", "篠原梓", "廃棄業者のこと")
    for _ in range(30):
        if S()["f"].get("__step_ch4") == "s3": break
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert S()["f"].get("__step_ch4") == "s3"
    advance(pg)
    click(pg, "調べる", "梓のファイル"); advance(pg)
    click(pg, "電話", "宮下蒼", "白石先生の測定")
    seen = ""
    for _ in range(60):
        if S().get("chapter") == "ch5": break
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        seen += msg(pg)
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(100)
    assert "申告は、誰が書いた" in seen, seen[-300:]
    assert S().get("chapter") == "ch5"
    assert {"shogo1", "shogo2", "katayori", "haiki", "shindo"} <= {c.get("id") for c in S()["cards"]}, S()["cards"]
    return []


@test
def step_debug_label(b):
    """デバッグのときだけ、いまのステップを「進み具合」のボタンに出す（人の名札には混ぜない）。ふだんは出ない"""
    pg = page(b, STEPS + "?debug")
    pg.click("#title >> text=はじめから")
    assert "s1" in pg.inner_text(".pill.dbg") and "s1" not in pg.inner_text("#here"), (pg.inner_text(".pill.dbg"), pg.inner_text("#here"))
    pg.context.close()
    pg = page(b, STEPS)
    pg.click("#title >> text=はじめから")
    assert pg.locator(".pill.dbg").count() == 0 and "s1" not in pg.inner_text("#here")
    return []


@test
def steps(b):
    """ステップ制：相談すると残っている必須の場所を教え、そろうと台詞が変わる。決めた場所へ移ると、準必須が残っていれば一度だけ確かめ、進むと次のステップへ（step: 条件で話題が変わる）。章の曲は条件つきのリストで、進み具合に合わせて切り替わる"""
    pg = page(b, STEPS)
    pg.click("#title >> text=はじめから")
    def hint():
        click(pg, "聞く", "宮下蒼", "相談する"); m = msg(pg); advance(pg); return m
    assert "部屋の番場さん" in hint()
    bgm = lambda: pg.evaluate("window.__mg.sound")["bgm"]
    assert "look-darkgold" in pg.evaluate("document.body.className")   # look:"darkgold"：ボタンは太字にしない
    assert pg.evaluate("getComputedStyle(document.querySelector('#cmd button')).fontWeight") == "500"
    assert bgm() == "you_daily"                                # 章の曲（条件つきのリスト）
    click(pg, "聞く", "番場", "いまのこと"); advance(pg)
    assert "部屋の箱" in hint()
    click(pg, "調べる", "箱"); advance(pg)
    click(pg, "調べる")                                       # 読み終えた調べ物は「済」（押せる）
    assert "done" in (pg.locator("#cmd button", has_text="箱").get_attribute("class") or "")
    pg.locator("#cmd button", has_text="もどる").first.click()
    click(pg, "聞く", "宮下蒼")
    assert "done" not in (pg.locator("#cmd button", has_text="相談する").get_attribute("class") or "")   # 相談は済にしない
    pg.locator("#cmd button", has_text="もどる").first.click()
    assert "出口へ行きましょう" in hint()                      # 必須がそろった合図
    click(pg, "移動", "出口")
    assert "千田さんの話、まだ" in msg(pg)                      # 準必須の確かめ（一度だけ）
    pg.locator("#cmd button", has_text="もう少し聞く").click()
    assert state(pg)["f"].get("__step_ch1") is None
    click(pg, "移動", "部屋"); click(pg, "移動", "出口")          # 2回目は確かめずに進む
    advance(pg)
    S = state(pg); assert S["f"].get("__step_ch1") == "s2" and S["loc"] == "rouka", S["f"]
    assert bgm() == "you_incident"                             # 進み具合で章の曲が切り替わる
    click(pg, "移動", "部屋"); click(pg, "調べる")               # 中身が変わった調べ物は「済」が外れる
    assert "done" not in (pg.locator("#cmd button", has_text="箱").get_attribute("class") or "")
    pg.locator("#cmd button", has_text="もどる").first.click()
    click(pg, "移動", "廊下")
    w = pg.locator("#who")                                     # 地の文の頭（「廊下から、「奥」の…」）を話す人の名前と取り違えない
    assert not ("on" in (w.get_attribute("class") or "") and "廊下から" in w.inner_text()), w.inner_text()
    advance(pg)
    click(pg, "聞く", "千田")
    assert "ゆうべのこと" in pg.inner_text("#cmd") and "いまのこと" not in pg.inner_text("#cmd")
    pg.locator("#cmd button", has_text="ゆうべのこと").click()
    for _ in range(10):
        if "完" in (pg.evaluate("window.__mg.said") or ""): break
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        else: break
    assert state(pg)["done"]
    return pg.errs


@test
def playbot(b):
    """試遊ボット：未済のまま進める・進行だけの場面でコマンドが開いている疑い・章の曲の引きずりを見つけ、任意（optional）の調べ物は数えない"""
    import subprocess
    r = subprocess.run(["python3", str(ROOT / "common/tools/playbot.py"), str(ROOT / "common/tests/fixtures/playbot")], capture_output=True, text=True, timeout=300)
    o = r.stdout
    assert r.returncode == 0, o[-800:] + r.stderr[-800:]
    assert "未済のまま進める：ステップ s1 → __done" in o and "heya:box" in o, o
    assert "heya:mado" not in o, o                                   # optional は数えない
    assert o.count("heya:box") == 1, o                               # 同じ調べ物は一度だけ挙げる
    assert "コマンドが開いている疑い 1 状態（場所 rouka）" in o, o
    assert "要確認（曲）：you_incident が章のすべての場所で鳴り続ける" in o, o
    import shutil, tempfile, json as J                               # 章に "botOk": ["bgm"] を書くと一覧から外れ、件数だけ出る
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / "pb"; shutil.copytree(ROOT / "common/tests/fixtures/playbot", t)
        cf = t / "src/ch1.json"; C = J.loads(cf.read_text(encoding="utf-8")); C["botOk"] = ["bgm"]
        cf.write_text(J.dumps(C, ensure_ascii=False), encoding="utf-8")
        subprocess.run(["python3", str(ROOT / "common/tools/build.py"), str(t)], check=True, capture_output=True)
        o = subprocess.run(["python3", str(ROOT / "common/tools/playbot.py"), str(t)], capture_output=True, text=True, timeout=300).stdout
        assert "要確認（曲）" not in o and "意図どおりの印 1 章" in o, o
    return []


@test
def scenario_check(b):
    """シナリオの点検（第2段）：立てていないフラグ・set していない変数を条件で使うとエラー、形の合わない JSON もエラー。今ある全作品はエラーなし"""
    import subprocess, shutil, tempfile, json as J
    chk = lambda g: subprocess.run(["python3", str(ROOT / "common/tools/build.py"), str(g), "--check"], capture_output=True, text=True)
    for g in sorted((ROOT / "games").iterdir()):
        if (g / "src/game.json").exists():
            r = chk(g)
            assert r.returncode == 0 and "エラー" not in r.stdout, (g.name, r.stdout[-800:])
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / "mini"
        shutil.copytree(ROOT / "common/tests/fixtures/mini", t)
        gj = J.loads((t / "src/game.json").read_text(encoding="utf-8"))
        cid = gj["chapters"][0]
        cf = t / f"src/{cid}.json"
        C = J.loads(cf.read_text(encoding="utf-8"))
        L = next(iter(C["locations"].values()))
        L["unlock"] = "flag:never_set_anywhere && var:nobody_counts > 1"
        cf.write_text(J.dumps(C, ensure_ascii=False), encoding="utf-8")
        r = chk(t)
        assert r.returncode != 0 and "never_set_anywhere" in r.stdout and "nobody_counts" in r.stdout, r.stdout[-800:]
        C["start"] = "まちがった形"
        cf.write_text(J.dumps(C, ensure_ascii=False), encoding="utf-8")
        r = chk(t)
        assert r.returncode != 0 and "形が合いません" in r.stdout, r.stdout[-800:]
    return []


@test
def doc_view(b):
    """docView（転落の重心）：記録を手に入れると、会話の文を読み終えたところで記録を読む画面が開き、閉じると元に戻る。資料のタブからも開ける"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch4"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch4' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    if pg.locator("#modal .recap").count(): pg.click("#modal >> text=つづける")
    advance(pg)
    pg.locator("#cmd button", has_text="聞く").click(); pg.locator("#cmd button", has_text="船長").click()
    pg.locator("#cmd button", has_text="記録のこと").click()
    assert "22:52" not in pg.evaluate("window.__mg.said")   # 数字は会話の枠ではなく記録の画面に
    for _ in range(6):
        if pg.locator("#docview").count(): break
        pg.locator("#cmd button", has_text="つぎへ").click()
    assert "22:52" in pg.inner_text("#docview") and "航行ログ" in pg.inner_text("#docview")
    pg.click("#docview button")
    assert not pg.locator("#docview").count() and "記録のこと" in pg.inner_text("#cmd")
    pg.locator("#cmd button.nb").click(); pg.click("#nbook .nb-tabs >> text=資料")
    pg.locator("#nbook [data-doc=log]").click()
    assert "22:52" in pg.inner_text("#docview")
    return pg.errs


@test
def you_tenraku_ch1(b):
    """転落の重心 第1章：港→甲板→食堂→客室と1つずつ開き、話題と調べる物を全部済ませると式典・灯りの催しへ進み、客室で全部済ませると曲のない夜の場面で終わる"""
    pg = page(b, TEN, cleared=["you-shomei"])
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    assert "現場ノート" in pg.locator("#cmd button.nb").inner_text()
    snd = lambda: pg.evaluate("window.__mg.sound")
    assert snd()["amb"] == "amb_harbor_winter", snd()
    goes = lambda: (click(pg, "移動"), pg.inner_text("#cmd"), pg.locator("#cmd button", has_text="もどる").first.click())[1]
    click(pg, "聞く", "根岸", "いまのこと"); advance(pg)
    assert "annai" in state(pg)["items"]
    m = goes(); assert "甲板" in m and "食堂" not in m and "客室" not in m, m
    click(pg, "聞く", "西田", "いまのこと"); advance(pg)
    click(pg, "調べる", "鞄"); advance(pg)
    click(pg, "移動", "甲板"); advance(pg)
    assert snd()["amb"] == "amb_you_sea", snd()
    click(pg, "聞く", "久保田", "いまのこと"); advance(pg)
    click(pg, "聞く", "磯貝", "いまのこと"); advance(pg)
    assert not state(pg)["f"].get("shiki")                   # いまのことだけでは進まない（話題と調べる物を全部済ませるまで）
    rest = ("t_negishi_koro t_negishi_fune t_nishida_fune t_nishida_koro t_isogai_fune t_isogai_koro "
            "t_kubota_fune t_ao_ima t_ao_koro l_keijiban l_shiranami l_kamome l_tesuri l_uki l_monoire l_umi").split()
    pg.evaluate("fs => fs.forEach(f => window.__mg.state.f[f] = true)", rest)
    click(pg, "調べる", "手すり"); advance(pg)
    assert not state(pg)["f"].get("shiki")                   # 久保田の「航路の廃止」がまだ
    click(pg, "聞く", "久保田", "航路の廃止"); advance(pg)    # そろうと岸壁の式典、出港のあとは夜の甲板
    S = state(pg)
    assert S["f"].get("shiki") and S["loc"] == "deck", S["f"]
    m = goes(); assert "食堂" in m and "ターミナル" not in m and "客室" not in m, m
    click(pg, "移動", "食堂"); advance(pg)
    assert "磯貝" in pg.inner_text("#here")
    click(pg, "聞く", "船長", "いまのこと"); advance(pg)
    click(pg, "聞く", "根岸", "記録のこと"); advance(pg)
    click(pg, "聞く", "磯貝", "記録のこと"); advance(pg)
    assert not state(pg)["f"].get("moyooshi")
    pg.evaluate("fs => fs.forEach(f => window.__mg.state.f[f] = true)",
                "t_negishi_yoru t_isogai_yoru t_sencho_fune t_sencho_koro t_sencho_yoru l_kondate l_kyusu".split())
    click(pg, "調べる", "壁の写真"); advance(pg)              # 灯りの催しのあと、客室が開く
    S = state(pg)
    assert S["f"].get("moyooshi") and S["loc"] == "deck", S["f"]
    m = goes(); assert "客室" in m and "食堂" not in m, m
    click(pg, "移動", "客室"); advance(pg)
    assert snd()["amb"] == "amb_you_ship_night", snd()
    click(pg, "聞く", "蒼", "今日のこと"); advance(pg)
    for o in ("窓", "小さな机"):
        click(pg, "調べる", o); advance(pg)
    assert not state(pg)["f"].get("night")                   # 救命胴衣がまだ（鞄は港で見た中身と同じなので、見なくてよい）
    click(pg, "調べる", "救命胴衣")
    pg.wait_for_function("window.__mg.state.f.night")
    for _ in range(3):
        if pg.locator("#cmd button", has_text="つぎへ").count():
            pg.locator("#cmd button", has_text="つぎへ").first.click()
    assert snd()["bgm"] is None, snd()                       # 夜の場面は曲なし（環境音だけ）
    assert snd()["amb"] == "amb_you_ship_night", snd()
    ids = {c.get("id") for c in state(pg)["cards"]}
    assert {"nishida_junkai", "isogai_rensai", "negishi_ikan", "isogai_kiroku", "sencho_nami"} <= ids, ids
    assert any("右舷のいちばん後ろ" in c["t"] for c in state(pg)["cards"])
    return pg.errs


@test
def you_tenraku_hear_all(b):
    """転落の重心：どの章も、話題（相談を除く）と調べる物のすべての返事に、章ごとの「済み」の印（t_人_話題／l_物。第2章からは t2_／l2_ …）がある"""
    import json as J
    src = ROOT / "games/you-tenraku/src"
    game = J.loads((src / "game.json").read_text(encoding="utf-8"))
    def rules(e):
        if isinstance(e, str): return [None]
        if isinstance(e, list): return e
        if "seq" in e: return e["seq"]
        return [e]
    bad = []
    for chid in game["chapters"]:
        ch = J.loads((src / f"{chid}.json").read_text(encoding="utf-8"))
        n = "" if chid == "ch1" else chid[2:]               # 印は章ごとに分ける（第1章 t_／l_、第2章 t2_／l2_ …）。印は章をまたいで残るため
        for p, t in ch.get("talk", {}).items():
            for k, e in t.get("topics", {}).items():
                if k == game.get("hintTopic"): continue
                if any(r is None or f"flag:t{n}_{p}_{k}" not in r.get("do", []) for r in rules(e)): bad.append(f"{chid}:talk:{p}:{k}")
        for o, e in ch.get("look", {}).items():
            if any(r is None or f"flag:l{n}_{o}" not in r.get("do", []) for r in rules(e)): bad.append(f"{chid}:look:{o}")
    assert not bad, bad
    return []


@test
def you_tenraku_ch2(b):
    """転落の重心 第2章：捜索の騒ぎから事件曲。客室→夜の甲板（話題と調べる物を全部で放送）→食堂で待つ（全部で回収の放送）→朝の港→朝の甲板と開き、手すりを確かめて堂島の「同じ場所」を聞くと終わる。カード5枚"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch2"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch2' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    snd = lambda: pg.evaluate("window.__mg.sound")
    assert snd()["bgm"] == "you_incident", snd()
    goes = lambda: (click(pg, "移動"), pg.inner_text("#cmd"), pg.locator("#cmd button", has_text="もどる").first.click())[1]
    assert state(pg)["loc"] == "cabin"
    click(pg, "調べる", "扉の外"); advance(pg)
    click(pg, "調べる", "窓"); advance(pg)
    click(pg, "聞く", "蒼", "いまのこと"); advance(pg)
    click(pg, "移動", "甲板"); advance(pg)
    for who, tps in [("西田", ["いまのこと", "手袋のこと"]), ("船長", ["いまのこと", "記録のこと", "今夜のこと"]),
                     ("久保田", ["いまのこと", "手すりのこと", "手袋のこと"])]:
        for t in tps:
            click(pg, "聞く", who, t); advance(pg)
    for o in ("支柱の根元", "手すり"):
        click(pg, "調べる", o); advance(pg)
    assert not state(pg)["f"].get("c2_taiki")               # 海がまだ
    click(pg, "調べる", "海"); advance(pg)                   # 放送で食堂へ
    S = state(pg); assert S["f"].get("c2_taiki") and S["loc"] == "dining", S["f"]
    for o in ("壁の時計", "スピーカー"):
        click(pg, "調べる", o); advance(pg)
    click(pg, "聞く", "蒼", "今夜のこと"); advance(pg)
    assert not state(pg)["f"].get("c2_kaishu")
    click(pg, "調べる", "窓"); advance(pg)                   # 0時05分の放送
    S = state(pg); assert S["f"].get("c2_kaishu") and S["loc"] == "dining", S["f"]
    m = goes(); assert "ターミナル" in m and "客室" not in m and "甲板" not in m, m
    click(pg, "移動", "ターミナル"); advance(pg)
    for who, tps in [("堂島", ["いまのこと", "会社の見解"]), ("根岸", ["いまのこと", "会社の見解"]), ("蒼", ["根岸について"])]:
        for t in tps:
            click(pg, "聞く", who, t); advance(pg)
    click(pg, "調べる", "掲示板"); advance(pg)
    m = goes(); assert "甲板" not in m, m                    # 白い車がまだ
    click(pg, "調べる", "白い車"); advance(pg)
    click(pg, "移動", "甲板"); advance(pg)
    for o in ("支柱の根元", "手すり", "海"):
        click(pg, "調べる", o); advance(pg)
    click(pg, "聞く", "堂島", "手袋のこと"); advance(pg)
    assert not state(pg)["f"].get("c2_end")
    click(pg, "聞く", "堂島", "落ちた場所")
    pg.wait_for_function("window.__mg.state.f.c2_end")
    ids = {c.get("id") for c in state(pg)["cards"] if c.get("c") == "ch2"}
    assert ids == {"nishida_tebukuro", "kubota_tenken", "dojima_kaishu", "negishi_heya", "kaisha_kenkai"}, ids
    assert any("風で飛ばされてきただけ" in c["t"] for c in state(pg)["cards"] if c.get("id") == "nishida_tebukuro")
    return pg.errs


@test
def you_tenraku_ch3(b):
    """転落の重心 第3章：港→整備区画（久保田の偽証言と、ゆうべの口はさみへの引っかかり）→食堂（司厨長「そんなに揺れたかな」）→船橋（航行ログの存在）と開き、切り抜きの確信と梓への電話で終わる"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch3"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch3' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    goes = lambda: (click(pg, "移動"), pg.inner_text("#cmd"), pg.locator("#cmd button", has_text="もどる").first.click())[1]
    def do_all(acts):
        for x in acts:
            click(pg, *x); advance(pg)
    do_all([("聞く", "堂島", "いまのこと"), ("聞く", "堂島", "会社の見解"), ("聞く", "堂島", "記録のこと"), ("聞く", "蒼", "いまのこと"), ("調べる", "「しらなみ」")])
    assert "整備区画" not in goes()                           # 椅子がまだ
    do_all([("調べる", "待合の椅子"), ("移動", "整備区画")])
    do_all([("聞く", "久保田", "いまのこと"), ("聞く", "久保田", "ゆうべのこと")])
    assert "手袋のこと" in (click(pg, "聞く", "久保田"), pg.inner_text("#cmd"))[1]   # 偽証言のあとで、ゆうべの口はさみを問える
    pg.locator("#cmd button", has_text="手袋のこと").first.click(); advance(pg)
    do_all([("聞く", "久保田", "手すりのこと"), ("調べる", "作業台"), ("調べる", "丸い窓"), ("移動", "食堂")])
    do_all([("聞く", "司厨長", "いまのこと"), ("聞く", "司厨長", "ゆうべのこと"), ("聞く", "司厨長", "船のこと"), ("聞く", "蒼", "ゆうべのこと"),
            ("調べる", "厨房の棚"), ("調べる", "テーブル"), ("移動", "船橋")])
    do_all([("聞く", "船長", "いまのこと"), ("聞く", "船長", "記録のこと"), ("聞く", "船長", "ゆうべのこと"), ("調べる", "計器盤")])
    assert not state(pg)["f"].get("c3_end")
    click(pg, "調べる", "海図")
    pg.wait_for_function("window.__mg.state.f.c3_end")
    ids = {c.get("id") for c in state(pg)["cards"] if c.get("c") == "ch3"}
    assert ids == {"dojima_matome", "kubota_shogen", "shichu_yure", "log_sonzai"}, ids
    return pg.errs


@test
def you_tenraku_ch4(b):
    """転落の重心 第4章（蒼視点）：船橋で航行ログ→事務室で2018年の整備記録（2019年改訂の用紙）とアルコール0.00→照合2つ→整備区画で久保田が「勘違いだったかも」と一歩引く（第1章の「素直なんです」を蒼が引く）"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch4"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch4' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    if pg.locator("#modal .recap").count(): pg.click("#modal >> text=つづける")   # これまでのあらすじ
    assert "蒼のメモ" in pg.locator("#cmd button.nb").inner_text()
    def do_all(acts):
        for x in acts:
            click(pg, *x); advance(pg)
    do_all([("聞く", "船長", "いまのこと"), ("聞く", "船長", "記録のこと"), ("聞く", "船長", "記録の用紙"), ("聞く", "船長", "移管のこと"),
            ("調べる", "傾斜計"), ("調べる", "航跡の画面"), ("移動", "事務室")])
    do_all([("調べる", "整備記録"), ("調べる", "勤務記録"), ("調べる", "移管の目録"), ("調べる", "壁の鍵")])
    assert "seibi" in state(pg)["items"] and "log" in state(pg)["items"]
    click(pg, "移動"); assert "整備区画" not in pg.inner_text("#cmd"); pg.locator("#cmd button", has_text="もどる").first.click()
    contra(pg, "大きく揺れた", "航行ログ：22:52"); advance(pg)
    contra(pg, "様式7-3", "全部新しい様式"); advance(pg)
    S = state(pg); assert S["f"].get("contra_log") and S["f"].get("contra_yoshiki"), S["f"]
    do_all([("移動", "整備区画"), ("聞く", "久保田", "いまのこと"), ("聞く", "久保田", "記録の用紙"), ("調べる", "作業台")])
    assert not state(pg)["f"].get("c4_end")
    click(pg, "聞く", "久保田", "ゆうべのこと")
    assert "素直なんです" in msg(pg)
    pg.wait_for_function("window.__mg.state.f.c4_end")
    ids = {c.get("id") for c in state(pg)["cards"] if c.get("c") == "ch4"}
    assert ids == {"log_0800", "sencho_yoshiki", "seibi_2018", "alcohol_000", "ao_log", "ao_yoshiki", "kubota_kanchigai"}, ids
    return pg.errs


@test
def you_tenraku_ch5(b):
    """転落の重心 第5章：澄子の「また事故で終わらせるんですか」から入り、ビールを飲まない証言・家族写真・検査0.00を伝える→ターミナルで梓の写真（空き缶は缶ビール）→照合→梓の電話（克己の取材メモの「飲酒？」）。曲は回想"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch5"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch5' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    if pg.locator("#modal .recap").count(): pg.click("#modal >> text=つづける")
    advance(pg)                                             # 玄関の場面
    assert "また事故で終わらせるんですか" in pg.evaluate("JSON.stringify(window.__mg.state)")   # 玄関で澄子の反発から入り、茶の間へ
    assert state(pg)["loc"] == "matsura"
    assert pg.evaluate("window.__mg.sound")["bgm"] == "you_memory"
    def do_all(acts):
        for x in acts:
            click(pg, *x); advance(pg)
    do_all([("聞く", "澄子", "いまのこと"), ("聞く", "澄子", "お酒のこと"), ("聞く", "澄子", "写真のこと"), ("聞く", "澄子", "会社のこと"),
            ("聞く", "澄子", "検査の記録"), ("聞く", "蒼", "いまのこと"), ("調べる", "仏壇"), ("調べる", "壁の写真"), ("調べる", "陶器の瓶"), ("調べる", "こたつ")])
    assert "kazoku" in state(pg)["items"]
    click(pg, "移動", "ターミナル")                            # 着いたらメールが届く（調べなくても写真のカードが出る）
    assert [x.strip() for x in pg.locator("#cmd button").all_inner_texts()] == ["つぎへ"]   # 読み終えるまで聞く・調べるは出さない
    advance(pg)
    assert state(pg)["f"].get("l5_mail") and any(c.get("id") == "kan_photo" for c in state(pg)["cards"])
    click(pg, "移動"); assert "松浦家" not in pg.inner_text("#cmd"); pg.locator("#cmd button", has_text="もどる").first.click()   # 一度出たら戻らない
    do_all([("聞く", "蒼", "相談する")])
    assert "待合の窓" in msg(pg) or "窓" in msg(pg)               # 調べ残しを教える
    do_all([("調べる", "待合の窓"), ("聞く", "蒼", "いまのこと")])
    assert not state(pg)["f"].get("c5_end")
    contra(pg, "缶ビールが三本", "一口も飲まない"); advance(pg)
    pg.wait_for_function("window.__mg.state.f.c5_end")
    ids = {c.get("id") for c in state(pg)["cards"] if c.get("c") == "ch5"}
    assert {"sumiko_shogen", "kazoku_shashin", "kan_photo", "yo_kan"} <= ids, ids
    return pg.errs


@test
def you_tenraku_ch6(b):
    """転落の重心 第6章：白石が下山→甲板で手すり110cm・背丈168cm・波0.5mを集める→重心の検証（問いに答える。揺れで落ちる、はミス）→西田が22:45の目撃を話す→根岸の「部屋にいた」と照合"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch6"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch6' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    if pg.locator("#modal .recap").count(): pg.click("#modal >> text=つづける")
    def do_all(acts):
        for x in acts:
            click(pg, *x); advance(pg)
    do_all([("聞く", "白石", "いまのこと"), ("聞く", "白石", "記録のこと"), ("聞く", "蒼", "いまのこと"), ("調べる", "ザック"), ("移動", "甲板")])
    do_all([("聞く", "堂島", "いまのこと"), ("聞く", "堂島", "記録のこと"), ("聞く", "堂島", "会社の見解"), ("聞く", "白石", "手すりのこと"),
            ("調べる", "手すり"), ("調べる", "支柱の根元")])
    assert not state(pg)["f"].get("c6_kensho_start")
    click(pg, "調べる", "海")                                 # 検証の場面→問い
    for _ in range(12):
        if pg.locator("#cmd button", has_text="揺れた拍子なら").count(): break
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        else: msg(pg)
    pg.wait_for_selector("#cmd button:has-text('揺れた拍子なら')", timeout=30000)
    miss0 = state(pg)["v"]["miss"]
    pg.locator("#cmd button", has_text="揺れた拍子なら").click(); advance(pg)
    assert state(pg)["v"]["miss"] == miss0 + 1
    pg.wait_for_selector("#cmd button:has-text('持ち上げられないかぎり')", timeout=30000)
    pg.locator("#cmd button", has_text="持ち上げられないかぎり").click(); advance(pg)
    assert state(pg)["f"].get("c6_kensho")
    do_all([("聞く", "西田", "いまのこと"), ("聞く", "西田", "ゆうべのこと")])
    assert not state(pg)["f"].get("c6_end")
    contra(pg, "22時半に自室に戻って", "根岸常務が通路から"); advance(pg)
    pg.wait_for_function("window.__mg.state.f.c6_end")
    ids = {c.get("id") for c in state(pg)["cards"] if c.get("c") == "ch6"}
    assert ids == {"dojima_kenshi", "shiraishi_kensho", "nishida_mokugeki", "yo_heya"}, ids
    return pg.errs


@test
def you_tenraku_ch7(b):
    """転落の重心 第7章：船橋で漂流の逆算（落下時刻の問い。23時はミス）→整備区画で久保田の嘘を崩す→会議室で根岸の前の三つの矛盾→推理（ちがう人はミス）→対決の場面"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch7"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch7' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    if pg.locator("#modal .recap").count(): pg.click("#modal >> text=つづける")
    def do_all(acts):
        for x in acts:
            click(pg, *x); advance(pg)
    do_all([("聞く", "白石", "いまのこと"), ("聞く", "白石", "記録のこと"), ("聞く", "堂島", "いまのこと"), ("聞く", "船長", "いまのこと"),
            ("聞く", "船長", "記録のこと"), ("聞く", "蒼", "いまのこと"), ("調べる", "海図")])
    assert not state(pg)["f"].get("c7_kensho_start")
    click(pg, "聞く", "堂島", "回収のこと"); advance(pg)
    assert not state(pg)["f"].get("c7_kensho_start")
    click(pg, "調べる", "航跡の画面")                        # 検証の場面→問い
    for _ in range(12):
        if pg.locator("#cmd button", has_text="23時ごろ").count(): break
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        else: msg(pg)
    miss0 = state(pg)["v"]["miss"]
    pg.locator("#cmd button", has_text="23時ごろ").click(); advance(pg)
    assert state(pg)["v"]["miss"] == miss0 + 1
    pg.wait_for_selector("#cmd button:has-text('22時52分ごろ')", timeout=30000)
    pg.locator("#cmd button", has_text="22時52分ごろ").click(); advance(pg)
    assert state(pg)["f"].get("c7_hyoryu")
    do_all([("移動", "整備区画"), ("聞く", "久保田", "いまのこと")])
    contra(pg, "勘違い、だったかもしれません", "漂流の逆算"); advance(pg)
    assert state(pg)["f"].get("contra_hyoryu7")
    do_all([("移動", "会議室"), ("聞く", "根岸", "いまのこと"), ("聞く", "根岸", "ゆうべのこと")])
    click(pg, "推理"); click(pg, "根岸"); assert "確かめなければ" in msg(pg); advance(pg)    # 三つそろうまでは名指しできない
    contra(pg, "22時半に自室に戻って", "根岸常務が通路から"); advance(pg)
    contra(pg, "根岸常務に頼まれて", "甲板に出たことを認めた"); advance(pg)
    contra(pg, "手すりの上端は110センチ", "甲板に出たことを認めた"); advance(pg)
    f = state(pg)["f"]
    assert f.get("contra_taiji_heya") and f.get("contra_taiji_kubota") and f.get("contra_taiji_juushin"), f
    miss0 = state(pg)["v"]["miss"]
    click(pg, "推理"); click(pg, "久保田"); advance(pg)
    assert state(pg)["v"]["miss"] == miss0 + 1
    click(pg, "推理"); click(pg, "根岸"); advance(pg)
    assert state(pg)["f"].get("accused")
    ids = {c.get("id") for c in state(pg)["cards"] if c.get("c") == "ch7"}
    assert ids == {"shiraishi_hyoryu", "kubota_jihaku", "negishi_kanpan"}, ids
    return pg.errs


@test
def you_tenraku_ch8(b):
    """転落の重心 第8章：ターミナル→松浦家（社長と久保田の謝罪。写真を返す）→岸壁（司厨長が澄子に沈黙を謝る）→柏木と訂正記事の軸→ターミナルで3枚目の切り抜き（汐見・2023年）→エンディング"""
    pg = page(b, TEN + "?debug", cleared=["you-shomei"])
    pg.select_option(".dbg-jump select", "ch8"); pg.click(".dbg-jump button")
    pg.wait_for_function("window.__mg.state && window.__mg.state.chapter === 'ch8' && document.getElementById('title').classList.contains('hide')", timeout=60000)
    advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    if pg.locator("#modal .recap").count(): pg.click("#modal >> text=つづける")
    def do_all(acts):
        for x in acts:
            click(pg, *x); advance(pg)
    do_all([("聞く", "堂島", "いまのこと"), ("聞く", "堂島", "会社のこと"), ("聞く", "白石", "いまのこと"), ("聞く", "蒼", "いまのこと"),
            ("調べる", "掲示板")])
    assert not state(pg)["f"].get("c8_minato")
    do_all([("調べる", "「しらなみ」")])
    assert state(pg)["f"].get("c8_minato")
    do_all([("移動", "松浦家"), ("聞く", "澄子", "いまのこと"), ("聞く", "久保田", "いまのこと"), ("聞く", "久保田", "記録のこと"), ("調べる", "陶器の瓶")])
    if "kazoku" in state(pg)["items"]:
        click(pg, "見せる", "家族写真", "澄子"); advance(pg)
        assert "kazoku" not in state(pg)["items"]
    do_all([("移動", "岸壁"), ("調べる", "スマホ")])
    assert not state(pg)["f"].get("j1")
    do_all([("聞く", "司厨長", "いまのこと"), ("聞く", "澄子", "今日のこと"), ("調べる", "もやい綱")])
    click(pg, "調べる", "スマホ")
    for _ in range(12):
        if pg.locator("#cmd button", has_text="松浦弘さんの名誉").count(): break
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        else: msg(pg)
    pg.locator("#cmd button", has_text="松浦弘さんの名誉").click(); advance(pg)
    assert state(pg)["f"].get("jiku_done")
    click(pg, "移動", "ターミナル")
    for _ in range(40):
        if pg.locator("#cmd button", has_text="作品選択へ").count(): break
        if pg.locator("#card").is_visible(): pg.click("#card"); continue
        click(pg, "つぎへ")
    m = msg(pg)
    assert "転落の重心 完" in m and "最後の訂正" in m, m
    assert state(pg)["f"].get("letter3_seen") and "you-tenraku" in pg.evaluate("JSON.parse(localStorage.getItem('mg:cleared'))")
    ids = {c.get("id") for c in state(pg)["cards"] if c.get("c") == "ch8"}
    assert ids == {"kaisha_mitomeru", "kubota_shazai"}, ids
    return pg.errs


@test
def you_tenraku_show_all(b):
    """転落の重心：各章で場所にいる人には、その章までに手に入るもちもの全部の「見せる」反応がある（既定の文に落ちない）"""
    import json as J
    src = ROOT / "games/you-tenraku/src"
    game = J.loads((src / "game.json").read_text(encoding="utf-8"))
    bad = []
    import re
    have = set()                                            # その章までに手に入るもちもの
    for chid in game["chapters"]:
        ch = J.loads((src / f"{chid}.json").read_text(encoding="utf-8"))
        have |= set(re.findall(r'"give:([A-Za-z0-9_]+)"', (src / f"{chid}.json").read_text(encoding="utf-8")))
        people = {x if isinstance(x, str) else x["id"] for L in ch["locations"].values() for x in L.get("people", [])}
        for p in people:
            for it in sorted(have):
                if it not in ch.get("show", {}).get(p, {}):
                    bad.append(f"{chid}:{p}:{it}")
    assert not bad, bad
    return []


@test
def you_shomei_ch2(b):
    """署名のない記事 第2章：発見、熊谷の見立てと大野の膝の矛盾で蒼の手すりの観察がカードに、封筒が消え、証言を集めると夜の場面で終わる"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("""() => { const S = window.__mg.state; S.cards.push({ id: 'ono_hiza', c: 'ch1', l: 'onoroom', p: 'ono', t: '膝が悪く、手すりにつかまらないと露天風呂には入れない', pin: false });
      window.__mg.startChapter('ch2'); }""")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "移動", "大浴場"); advance(pg)
    assert pg.evaluate("window.__mg.state.f.found")
    click(pg, "移動", "ボイラー室"); advance(pg); click(pg, "調べる", "紙の束")
    assert "21:23" not in msg(pg)                                      # 日報は、あることだけ。中身は読ませない
    advance(pg)
    click(pg, "移動", "大浴場"); advance(pg)
    click(pg, "聞く", "熊谷", "今朝のこと"); advance(pg)
    contra(pg, "手すりにつかまらないと", "酔って足を滑らせた"); advance(pg)
    assert pg.evaluate("window.__mg.state.f.contra_hiza")
    click(pg, "聞く", "熊谷", "大野さんのこと"); advance(pg)
    click(pg, "移動", "大野の部屋"); advance(pg)
    click(pg, "調べる", "座卓"); advance(pg)
    click(pg, "移動", "大浴場"); advance(pg)
    click(pg, "聞く", "熊谷", "封筒のこと"); advance(pg)                # 封筒が消えたと分かってから出る話題。夜の整理の前提
    click(pg, "移動", "帳場"); advance(pg)
    for p in ["宗一", "佳代子", "タエ", "村瀬"]:
        click(pg, "聞く", p, "昨夜のこと"); advance(pg)
    advance(pg)
    ids = {c.get("id") for c in pg.evaluate("window.__mg.state.cards")}
    assert {"ao_neji", "kumagai_slip", "soichi_21", "kayoko_22", "tae_2155", "murase_22", "fuutou_nai", "kumagai_fuutou"} <= ids, ids
    click(pg, "移動", "客室"); advance(pg)
    pg.wait_for_function("window.__mg.state.chapter === 'ch3'", timeout=10000)   # 夜の場面のあと、第3章へ
    return pg.errs


@test
def nb_card_groups(b):
    """証言カードは章ごとの見出しで分けて並ぶ。矛盾に使い、あとの矛盾に出てこないカードだけ「済」"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("""() => { const S = window.__mg.state; const c = (id, ch, t, used) => ({ id, c: ch, l: 'kyaku', p: null, t, pin: false, used });
      S.cards.push(c('shobo', 'ch4', '消防の記録', true), c('ono_hiza', 'ch1', '大野の膝', true), c('kumagai_slip', 'ch2', '熊谷の見立て', true), c('soichi_21', 'ch2', '宗一の21時', false));
      S.f.contra_hiza = true; S.f.contra_35 = true; window.__mg.openNotebook('cards'); }""")
    heads = pg.locator("#nbook .nb-ch").all_inner_texts()
    assert [h.split()[0] for h in heads] == ["第一章", "第二章", "第四章"], heads   # 手に入れた順ではなく章の順
    done = pg.locator("#nbook .nb-entry.is-done").all_inner_texts()
    assert len(done) == 2 and any("大野の膝" in t for t in done) and any("熊谷の見立て" in t for t in done), done
    assert "消防の記録" not in " ".join(done)                                        # 第5章の矛盾でまた使うので「済」にしない
    return pg.errs


@test
def bg_fade(b):
    """背景が変わるときは暗転をはさむ。同じ背景のままなら暗転しない"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    src = lambda: pg.evaluate("(document.querySelector('#bg img') || {}).src || ''").rsplit('/', 1)[-1]
    assert src() == "you-street.webp", src()
    pg.evaluate("""() => { window.__dark = 0; new MutationObserver(() => { if (document.getElementById('bg').classList.contains('dark')) window.__dark++; })
      .observe(document.getElementById('bg'), { attributes: true }); }""")
    click(pg, "移動", "帳場"); advance(pg)
    pg.wait_for_timeout(500)
    assert src() == "you-choba.webp" and pg.evaluate("window.__dark") == 1, (src(), pg.evaluate("window.__dark"))
    assert "dark" not in (pg.get_attribute("#bg", "class") or "")
    click(pg, "聞く", "佳代子", "いまのこと"); advance(pg)
    pg.wait_for_timeout(400)
    assert pg.evaluate("window.__dark") == 1                    # 場所が同じなら暗転しない
    return pg.errs


@test
def you_shomei_bg(b):
    """署名のない記事 背景：客室は夕方から夜の絵、露天風呂は発見のあと立入禁止の絵、帳場は第6章から閉館後の絵"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    bg = lambda: (pg.wait_for_timeout(400), pg.evaluate("(document.querySelector('#bg img') || {}).src || ''").rsplit('/', 1)[-1])[1]   # 暗転のぶん待つ
    pg.evaluate("window.__mg.startChapter('ch2')"); advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    assert bg() == "you-kyaku.webp", bg()
    pg.evaluate("() => { const f = window.__mg.state.f; f.found = true; f.dusk = true; f.night2 = true; }")
    click(pg, "移動", "大浴場"); advance(pg)
    assert bg() == "you-roten-tape.webp", bg()
    click(pg, "移動", "客室"); advance(pg)
    assert bg() == "you-kyaku-night.webp", bg()
    pg.evaluate("window.__mg.startChapter('ch6')"); advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "移動", "帳場"); advance(pg)
    assert bg() == "you-choba-empty.webp", bg()
    return pg.errs


@test
def you_shomei_ch3(b):
    """署名のない記事 第3章：熊谷の電話、フミの口すべり、関口の話、速報に名前がない、検索で「戸田」が0件、タエの涙のあと、客室で差出人のない封書が届く"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("() => { const m = window.__mg; m.state.items.push('shiryo'); m.startChapter('ch3'); }")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "調べる", "スマホ"); advance(pg)
    click(pg, "移動", "土産店"); advance(pg)
    assert "戸田さんのこと" not in " ".join(pg.locator("#cmd button").all_inner_texts())
    click(pg, "聞く", "フミ", "2008年の火災"); advance(pg)
    click(pg, "移動", "共同湯"); advance(pg)
    click(pg, "聞く", "関口", "2008年の火災"); advance(pg)
    click(pg, "見せる", "編集部の資料", "蒼"); advance(pg)
    click(pg, "聞く", "蒼", "記事を調べる"); advance(pg)
    pg.fill("#sq", "松葉館"); click(pg, "探す"); assert "1件だけ" in msg(pg); advance(pg)
    assert not pg.evaluate("window.__mg.state.f.s_toda")
    click(pg, "聞く", "蒼", "記事を調べる"); advance(pg)
    pg.fill("#sq", "戸田"); click(pg, "探す"); assert "0件" in msg(pg); advance(pg)
    click(pg, "移動", "帳場"); advance(pg)
    click(pg, "聞く", "タエ", "戸田さんのこと"); advance(pg)
    S = pg.evaluate("window.__mg.state")
    assert S["f"].get("ready3") and {"fumi_toda", "seki_shinbun", "no_name", "s_toda"} <= {c.get("id") for c in S["cards"]}, S["f"]
    click(pg, "移動", "客室"); advance(pg)
    pg.wait_for_function("window.__mg.state.chapter === 'ch4'", timeout=10000)   # 封書の場面のあと、第4章へ
    S = pg.evaluate("window.__mg.state")
    assert "kirinuki" in S["items"]
    return pg.errs


@test
def you_shomei_ch4(b):
    """署名のない記事 第4章（蒼視点）：処分の箱から保険の査定、消防の記録の数字、矛盾つきで35分のずれ、日報の束が消えている、陽の電話のあと通夜で終わる"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("() => window.__mg.startChapter('ch4')"); advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    assert "蒼のメモ" in pg.locator("#cmd button.nb").inner_text() and "考える" in " ".join(pg.locator("#cmd button").all_inner_texts())
    click(pg, "移動", "帳場"); advance(pg)
    click(pg, "調べる", "段ボール"); assert "断らないと" in msg(pg); advance(pg)       # 断る前は開けられない
    click(pg, "聞く", "佳代子", "処分の箱のこと"); advance(pg)
    click(pg, "調べる", "段ボール"); assert "22時10分" in msg(pg); advance(pg)
    click(pg, "移動", "客室"); advance(pg)
    click(pg, "調べる", "資料"); advance(pg)
    contra(pg, "覚知", "22時10分"); advance(pg)
    click(pg, "移動", "ボイラー室"); advance(pg)
    click(pg, "調べる", "奥の壁"); advance(pg)
    assert "21:23" not in msg(pg) and "21時23分" not in msg(pg)          # 日報の中身は第6〜7章まで出さない
    advance(pg)
    S = pg.evaluate("window.__mg.state")
    assert S["f"].get("dusk4") and {"satei", "shobo", "ao_35", "nippo_nai"} <= {c.get("id") for c in S["cards"]}, S["f"]
    click(pg, "移動", "集会所"); advance(pg)
    pg.wait_for_function("window.__mg.state.chapter === 'ch5'", timeout=10000)   # 通夜のあと、第5章へ
    return pg.errs


@test
def you_shomei_ch5(b):
    """署名のない記事 第5章：梓の応対、原本に赤字がなく写真は倉庫の側、矛盾つき、署名は梓の父、ネガの箱は開けたことがない、説得の選択はどれでも夕方の電話が来る"""
    for pick, word in (("確かめたいのは", "証明する"), ("間違っていたかもしれません", "私の前で")):
        pg = page(b, YOU1)
        pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
        pg.evaluate("""() => { const S = window.__mg.state; S.cards.push({ id: 'shobo', c: 'ch4', l: 'kyaku', p: null, t: '消防の記録：覚知23時02分、出火推定22時45分ごろ、出火箇所は別棟・調理場付近', pin: false });
          window.__mg.startChapter('ch5'); }""")
        advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
        click(pg, "聞く", "梓", "いまのこと"); m = msg(pg); assert "四十二ページ" in m, m   # 目録を見ずに即答する
        assert m.rstrip().endswith("こちらへどうぞ」") and "窓のない部屋" not in m, m       # 梓の話は案内の言葉まで。部屋の描写は案内の場面で
        assert pg.evaluate("window.__mg.state.loc") == "uketsuke"                       # 話を読んでいるあいだは、まだ受付
        advance(pg)
        log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
        assert log.count("窓のない部屋") == 1, log.count("窓のない部屋")   # 部屋の描写は1回だけ
        S = pg.evaluate("window.__mg.state")                               # 梓に案内されて、そのまま閲覧室へ
        assert S["loc"] == "etsuran" and not any("行けるようになった" in t for t in pg.evaluate("window.__mg.toastLog")), S["loc"]
        click(pg, "調べる", "綴じ込み"); assert "赤い字もない" in msg(pg); advance(pg)
        contra(pg, "覚知", "炎上する"); assert "言い切れない" in msg(pg) and "22時50分" not in msg(pg); advance(pg)
        click(pg, "聞く", "梓", "署名の記者のこと"); assert "父です" in msg(pg); advance(pg)
        click(pg, "聞く", "梓", "載らなかった写真のこと"); assert "開けたことがありません" in msg(pg); advance(pg)
        click(pg, "移動", "書庫の前"); advance(pg)
        click(pg, "聞く", "梓", "載らなかった写真のこと"); advance(pg)
        pg.locator("#cmd button", has_text=pick).first.click(); advance(pg)
        click(pg, "移動", "喫茶店"); advance(pg)
        pg.wait_for_function("window.__mg.state.chapter === 'ch6'", timeout=10000)   # 梓の電話のあと、第6章へ
        log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
        assert word in log and "見せるだけなら" in log, pick   # どの選択でも電話は来る。言い方だけ変わる
        assert pg.errs == [], pg.errs
        pg.close()
    return []


@test
def you_shomei_ch6(b):
    """署名のない記事 第6章：梓が父の箱を開けてネガを全部複写、黒板に揚げ物なし、風向き、白石の検証の問い（まちがいは選び直し）、茶封筒の使途と50分、村瀬の献立帳と記事の矛盾で終わる"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("() => { const m = window.__mg; m.state.items.push('kirinuki', 'satei'); m.startChapter('ch6'); }")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    assert "一週間" in pg.evaluate("window.__mg.state.log.map(e => e.t).join('')")       # 冒頭で時間の経過を見せる
    click(pg, "移動", "資料室"); advance(pg)
    click(pg, "調べる", "箱"); advance(pg)
    assert "十二枚、全部複写します" in pg.evaluate("window.__mg.state.log.map(e => e.t).join('')")
    click(pg, "調べる", "ネガの複写"); assert "揚げ物の字は、どこにもない" in msg(pg); advance(pg)
    click(pg, "移動", "研究室"); advance(pg)
    click(pg, "聞く", "白石", "延焼の検証"); assert "風向き" in msg(pg); advance(pg)   # 風の記録がないと検証しない
    click(pg, "調べる", "パソコン"); advance(pg)
    click(pg, "聞く", "白石", "延焼の検証"); advance(pg)
    pg.locator("#cmd button", has_text="調理場").first.click(); assert "燃え残る" in msg(pg); advance(pg)   # まちがいは選び直し
    pg.locator("#cmd button", has_text="倉庫の側").first.click(); advance(pg)
    assert pg.evaluate("window.__mg.state.f.kensho_done")
    click(pg, "移動", "客室"); advance(pg)
    click(pg, "調べる", "茶封筒"); advance(pg); click(pg, "調べる", "茶封筒"); advance(pg)
    click(pg, "調べる", "記事のコピー"); advance(pg)
    click(pg, "移動", "帳場"); advance(pg)
    click(pg, "聞く", "村瀬", "その日の献立"); advance(pg)
    contra(pg, "揚げ物の油の始末", "献立帳"); advance(pg)
    S = pg.evaluate("window.__mg.state")
    assert {"kokuban", "kisho", "shiraishi_k", "shito", "gap", "murase_k", "y_age"} <= {c.get("id") for c in S["cards"]}, S["f"]
    click(pg, "移動", "客室"); advance(pg)
    pg.wait_for_function("window.__mg.state.chapter === 'ch7'", timeout=10000)   # 夜の整理のあと、第7章へ
    return pg.errs


@test
def you_shomei_ch7(b):
    """署名のない記事 第7章：業者の控え、手記の下書き、熊谷を呼んで帳場で対峙、矛盾つき3つがそろうまで指名できず、まちがいはやり直し、宗一は認めないまま連れていかれる"""
    pg = page(b, YOU1)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
    pg.evaluate("""() => { const S = window.__mg.state;
      for (const [id, p, t] of [['soichi_21', 'soichi', '風呂の見回りは21時前に済ませ、21時には帳場に戻っていた'], ['ao_neji', 'ao', '手すりのネジ頭の傷だけが新しく光り、取り付けの跡と今の位置が数ミリずれていた'], ['kumagai_fuutou', 'kumagai', '警察は、大野の部屋から何も持ち出していない']])
        S.cards.push({ id, c: 'ch2', l: 'choba', p, t, pin: false });
      window.__mg.startChapter('ch7'); }""")
    advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
    click(pg, "調べる", "スマホ"); advance(pg)
    click(pg, "調べる", "控え"); assert "21:23" in msg(pg); advance(pg)
    click(pg, "調べる", "控え"); advance(pg)
    click(pg, "移動", "大野の部屋"); advance(pg)
    click(pg, "調べる", "ノート"); advance(pg)
    click(pg, "移動", "客室"); advance(pg)
    click(pg, "調べる", "スマホ"); advance(pg)
    click(pg, "移動", "帳場"); advance(pg)
    for p in ["宗一", "佳代子", "村瀬", "タエ"]:
        click(pg, "聞く", p, "いまのこと"); advance(pg)
    contra(pg, "21時には帳場に戻っていた", "21時23分"); advance(pg)
    contra(pg, "ネジ頭の傷", "日々の点検"); advance(pg)
    contra(pg, "何も持ち出していない", "倉庫の近くで宗一を見た"); advance(pg)
    click(pg, "推理"); click(pg, "佳代子"); assert "台所" in msg(pg); advance(pg)          # まちがいはやり直せる
    click(pg, "推理"); click(pg, "宗一"); advance(pg)
    pg.wait_for_function("window.__mg.state.chapter === 'ch8'", timeout=10000)   # 連行のあと、第8章へ
    log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
    assert "あいつにも落ち度はあった" in log and "あなたの名前を、書きます" in log and "まだ、間に合う" in log
    return pg.errs


@test
def you_shomei_ch8(b):
    """署名のない記事 第8章：熊谷の電話、最後の朝飯、タエが戸田のその後を話す（妻には触れない）、梓の電話、訂正記事の軸の選択で記事と結末の一文が変わる、2通目の封書、クリアで第2作の鍵が開く"""
    for pick, lead, flag in (("名誉の回復", "火を出した人だった", "j1"), ("記者の責任", "署名があった", "j2")):
        pg = page(b, YOU1)
        pg.evaluate("localStorage.removeItem('mg:cleared')")
        pg.click("text=はじめから"); pg.click("#bGo"); advance(pg); pg.click("#card")
        pg.evaluate("() => { window.__mg.state.items.push('shuki'); window.__mg.startChapter('ch8'); }"); advance(pg); pg.click("#card"); pg.click("#modal >> text=つづける")
        click(pg, "調べる", "スマホ"); advance(pg)
        click(pg, "移動", "帳場"); advance(pg)
        click(pg, "聞く", "村瀬", "いまのこと"); advance(pg)
        click(pg, "見せる", "手記", "タエ"); assert "話しておきたいこと" in msg(pg); advance(pg)   # 戸田の話の前は、その話へつなぐだけ
        click(pg, "聞く", "タエ", "戸田さんのこと"); advance(pg)
        click(pg, "見せる", "手記", "佳代子"); advance(pg)
        click(pg, "移動", "客室"); advance(pg)
        assert not pg.evaluate("window.__mg.state.f.az8")                  # 3人に見せるまでは、梓の電話は来ない
        click(pg, "移動", "帳場"); advance(pg)
        click(pg, "見せる", "手記", "村瀬"); advance(pg)
        click(pg, "見せる", "手記", "タエ"); assert "名前のところまで" in msg(pg); advance(pg)
        click(pg, "移動", "客室"); advance(pg)                              # 客室に入ると、スマホを見なくても梓から着信
        assert pg.evaluate("window.__mg.state.f.az8")
        click(pg, "調べる", "スマホ"); advance(pg)
        pg.locator("#cmd button", has_text=pick).first.click(); advance(pg)
        click(pg, "移動", "玄関"); advance(pg)
        pg.wait_for_function("window.__mg.state.done === true", timeout=10000)
        log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
        assert lead in log and "飲酒？" in log and "目録に、私が起こし直します" in log, pick
        tae = "\n".join(l for l in log.split("\n") if "タエ「" in l or "圭ちゃん" in l)
        assert "妻" not in tae and "奥さん" not in tae            # タエは戸田に妻がいたことに触れない（第3作の明かし）
        assert "女将としての、最後のお願い" in log and "今度は、おれが言う" in log  # 手記を見せた佳代子・村瀬の思い
        assert "you-shomei" in pg.evaluate("localStorage.getItem('mg:cleared') || ''")   # クリア扱い
        assert pg.evaluate(f"window.__mg.state.f.{flag}") and pg.evaluate("window.__mg.state.f.fin"), pick   # 選んだ軸の結末へ
        assert pg.errs == [], pg.errs
        pg.close()
    return []


@test
def sequential_unlock(b):
    """前の作品をクリアしないと次の作品は開かない（作品選択とタイトル画面の両方）"""
    pg = hub_page(b, "shiomi"); pg.evaluate("localStorage.setItem('mg:cleared','[]')"); pg.reload()
    furi = pg.locator('.game[data-id="furiko"]')
    assert "locked" in furi.get_attribute("class") and "鴎島館の論理』をクリア" in furi.inner_text()
    assert "下町の川沿い" in furi.inner_text() and furi.locator(".lockmsg").count() == 1   # 紹介文と鍵の案内を併記
    assert "locked" not in pg.locator('.game[data-id="kamomejima"]').get_attribute("class")
    pg2 = page(b, FURI, cleared=["shiomi-port"])
    assert "鴎島館の論理』をクリアすると遊べます" in pg2.inner_text("#title")
    assert pg2.locator("#title button", has_text="はじめから").count() == 0
    pg3 = hub_page(b, "shiomi"); pg3.evaluate("""localStorage.setItem('mg:cleared','["kamomejima"]')"""); pg3.reload()
    assert "locked" not in pg3.locator('.game[data-id="furiko"]').get_attribute("class")
    assert "locked" in pg3.locator('.game[data-id="fuyu-shiomi"]').get_attribute("class")
    return pg.errs + pg2.errs + pg3.errs


@test
def hub_debug(b):
    """作品選択に ?debug をつけると、クリア記録を切り替えて第二作・第三作・エピローグをすぐ遊べる"""
    pg = hub_page(b)
    assert pg.locator(".debug").count() == 0                      # ふだんは出ない
    pg.goto(HUB + "?s=shiomi&debug")
    pg.click(".debug >> text=汐見ミステリー：2作目までクリア")
    pg.wait_for_selector(".debug")
    assert pg.evaluate("JSON.parse(localStorage.getItem('mg:cleared'))") == ["kamomejima", "furiko"]
    # 新しく開いた作品はポップアップで知らせる（一度だけ）
    pop = pg.inner_text("#openpop"); assert "振り子の止まる夜" in pop and "冬の汐見" in pop, pop
    pg.click("#openpop .ok"); pg.reload(); pg.wait_for_selector(".debug"); assert pg.locator("#openpop").count() == 0
    pg.click(".debug >> text=汐見ミステリー：3作目までクリア")
    pg.wait_for_selector(".game[data-id=epilogue]")
    assert "最後のページ" in pg.inner_text("#openpop") and "冬の汐見" not in pg.inner_text("#openpop")
    pg.click("#openpop .ok")
    pg.click(".debug >> text=クリア記録なし")
    pg.wait_for_selector(".debug")
    assert pg.evaluate("localStorage.getItem('mg:cleared')") == "[]"
    return pg.errs


@test
def debug_flow(b):
    """?debug で遊ぶと「進み具合」が出て、いまの章の行動が段階ごとに、済・今できる・まだで分かれる"""
    pg = page(b, KAMO)
    assert pg.locator(".pill.dbg").count() == 0                   # ふだんは出ない
    pg = page(b, KAMO + "?debug")
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    pg.click(".pill.dbg")
    assert pg.locator("#flow .fl-col").count() >= 2 and pg.locator("#flow .fl-n.now").count() >= 1
    pg.locator("#flow .fl-n").last.click()
    assert pg.locator("#flow .fl-n.sel").count() == 1 and pg.locator("#flow .fl-n.up").count() >= 1
    pg.select_option("#flow select", "ch4")
    assert pg.locator("#flow .fl-n").count() > 5 and pg.locator("#flow .fl-n.now").count() == 0   # ほかの章は色分けなし
    pg.click("#flow .fl-x"); assert pg.locator("#flow").count() == 0
    for cid in pg.evaluate("Object.keys(window.__mg.D.chapters)"):
        assert pg.evaluate(f"window.__mg.flow('{cid}').nodes.length") > 0, cid
    return pg.errs


@test
def debug_jump(b):
    """?debug のタイトルで章を選ぶと、前の章を自動で進めて、手に入れたものを持ったままその章から始まる（鍵のかかった作品も）"""
    pg = page(b, KAMO)
    assert pg.locator(".dbg-jump").count() == 0                   # ふだんは出ない
    for url, ch in [(KAMO, "ch5"), (FURI, "ch8"), (FUYU, "ch8")]:
        pg = page(b, url + "?debug")
        pg.select_option(".dbg-jump select", ch); pg.click(".dbg-jump button")
        pg.wait_for_function(f"window.__mg.state && window.__mg.state.chapter === '{ch}' && document.getElementById('title').classList.contains('hide')", timeout=60000)
        assert pg.evaluate("window.__mg.state.cards.length") > 5, url
        assert pg.locator("#wrap").is_visible()
        if pg.errs: return pg.errs
    pg = page(b, EPI + "?debug", cleared=[])                       # クリア記録なしでも、デバッグなら鍵がかからない
    assert pg.locator(".lock").count() == 0 and pg.locator(".dbg-jump").count() == 1
    pg = page(b, EPI, cleared=[]); assert pg.locator(".lock").count() == 1
    return pg.errs


@test
def item_img(b):
    """もちもの画像（itemImg）：画像がある物は一覧にサムネイル、開くと大きい画像。ない物は文字だけ"""
    pg = page(b, MINI)
    pg.click("text=はじめから"); advance(pg); pg.click("#card")
    pg.evaluate("() => { const m = window.__mg; m.state.items.push('key', 'memo'); m.openNotebook(); }")
    pg.click("#nbook >> text=もちもの")
    k = pg.locator("#nbook details.item", has_text="鍵")
    assert k.locator("summary img.item-thumb").count() == 1
    k.locator("summary").click()
    img = k.locator(".desc img.item-img")
    assert img.is_visible() and pg.evaluate("(e) => e.naturalWidth", img.element_handle()) > 0   # 画像が読みこめている
    assert pg.locator("#nbook details.item", has_text="メモ").count() == 0 and "メモ" in pg.inner_text("#nbook")   # 画像も説明もない物は今までどおり文字だけ
    return pg.errs


@test
def item_info(b):
    """もちものを押すと説明が開く。調べが進むと説明が変わる（冬の汐見の新聞の切り抜き）"""
    pg = page(b, FUYU)
    pg.click("text=はじめから"); pg.click("#bGo"); advance(pg)
    if pg.locator("#card").is_visible(): pg.click("#card")
    pg.evaluate("() => { const m = window.__mg; m.state.items.push('kirinuki', 'hanken'); m.openNotebook(); }")
    pg.click("#nbook >> text=もちもの")
    it = pg.locator("#nbook details.item", has_text="新聞の切り抜き")
    assert not it.locator(".desc").is_visible()
    it.locator("summary").click()
    assert "裏には、汐見の呉服店の広告" in it.locator(".desc").inner_text()
    pg.locator("#nbook .nb-x").click()
    pg.evaluate("() => { const m = window.__mg; m.state.f.article = true; m.openNotebook(); }")
    pg.click("#nbook >> text=もちもの")
    it = pg.locator("#nbook details.item", has_text="新聞の切り抜き")
    assert it.locator(".desc").is_visible() and "新社屋落成" in it.locator(".desc").inner_text()   # 開いたまま、説明が進む
    box = it.bounding_box(); assert box["x"] >= 0 and box["x"] + box["width"] <= 390
    pg.screenshot(path="/tmp/items.png")
    return pg.errs


@test
def portrait_only(b):
    """全作品と作品選択：スマホ・タブレットの横画面では遊べず「縦にしてください」を出す（PC は対象外）。ダブルタップ拡大は止め（すべての要素が touch-action: manipulation）、ピンチ拡大は止めない"""
    errs = []
    urls = [("hub", HUB)] + [(g, (ROOT / f"games/{g}/index.html").as_uri()) for g in sorted(p.name for p in (ROOT / "games").iterdir() if (p / "src/game.json").exists())]
    cl = json.dumps(["shiomi-port", "kamomejima", "furiko", "fuyu-shiomi", "you-shomei", "you-tenraku", "you-teisei"])
    def vis(pg):
        return pg.evaluate("(() => { const r = document.getElementById('rotate'); if (!r) return 'なし'; const c = getComputedStyle(r); return c.display !== 'none' && document.elementFromPoint(innerWidth / 2, innerHeight / 2)?.closest('#rotate') ? 'on' : 'off'; })()")
    for name, url in urls:
        for label, opt, want in (("スマホ縦", dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True), "off"),
                                 ("スマホ横", dict(viewport={"width": 844, "height": 390}, is_mobile=True, has_touch=True), "on"),
                                 ("タブレット横", dict(viewport={"width": 1180, "height": 820}, is_mobile=True, has_touch=True), "on"),
                                 ("PC", dict(viewport={"width": 1280, "height": 800}), "off")):
            ctx = b.new_context(**opt); ctx.add_init_script(f"localStorage.setItem('mg:cleared', '{cl}')")
            pg = ctx.new_page(); pg.route("**/fonts.*/**", lambda r: r.abort()); pg.goto(url); pg.wait_for_timeout(300)
            v = vis(pg)
            if v != want: errs.append(f"{name} {label}：縦にしてくださいの表示が {v}（{want} のはず）")
            if label == "スマホ縦":
                vp = pg.evaluate("document.querySelector('meta[name=viewport]').content")
                if "maximum-scale" in vp or "user-scalable" in vp: errs.append(f"{name}：viewport でピンチ拡大を止めている {vp}")
                if pg.evaluate("(() => { const e = new Event('gesturestart', { cancelable: true }); dispatchEvent(e); return e.defaultPrevented; })()"): errs.append(f"{name}：gesturestart でピンチ拡大を止めている")
                bad = pg.evaluate("[...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).touchAction !== 'manipulation').map(e => e.id || e.className || e.tagName).slice(0, 5)")
                if bad: errs.append(f"{name}：touch-action が manipulation でない要素 {bad}")
            ctx.close()
    return errs


@test
def title_bg(b):
    """タイトル画面に titleScreen.bg の絵を敷く（暗いグラデーション＋彩度を落とす）。絵がなければ無地。鍵の表示にも敷く。ボタンは押せる"""
    errs = []
    pg = page(b, YEPI, cleared=["you-shomei", "you-tenraku", "you-teisei"])
    st = pg.evaluate("""(() => { const t = document.getElementById('title'), c = getComputedStyle(t, '::before');
      return { has: t.classList.contains('has-bg'), img: c.backgroundImage, filter: c.filter, pe: c.pointerEvents, pos: c.position,
               src: window.__mg.D.assets.bg['you3-bochi'].slice(0, 40) }; })()""")
    if not st["has"]: errs.append("has-bg が付いていない")
    if "0.57" not in st["img"] or "0.84" not in st["img"]: errs.append("bgDim が効いていない：" + st["img"][:80])
    if st["src"] not in st["img"]: errs.append("D.assets.bg の絵を使っていない")
    if "saturate(0.82)" not in st["filter"]: errs.append("彩度：" + st["filter"])
    if st["pe"] != "none" or st["pos"] != "fixed": errs.append(f"飾りの設定：{st['pe']} {st['pos']}")
    # 背景があってもボタンは押せる（前に何もかぶっていない）
    hit = pg.evaluate("(() => { const b = [...document.querySelectorAll('#title .big')].find(x => x.textContent === 'はじめから'); const r = b.getBoundingClientRect(); return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === b; })()")
    if not hit: errs.append("はじめから の上に何かかぶっている")
    # bgDim を省略すると [0.41, 0.80]、bg がない・見つからないときは無地
    img = pg.evaluate("(() => { const T = window.__mg.D.titleScreen; delete T.bgDim; window.__mg.toTitle(); return getComputedStyle(document.getElementById('title'), '::before').backgroundImage; })()")
    if "0.41" not in img or "0.8)" not in img: errs.append("bgDim の省略時：" + img[:80])
    for v in ("'nope'", "undefined"):
        r = pg.evaluate(f"(() => {{ window.__mg.D.titleScreen.bg = {v}; window.__mg.toTitle(); const t = document.getElementById('title'); return [t.classList.contains('has-bg'), getComputedStyle(t, '::before').content, t.innerText.includes('はじめから')]; }})()")
        if r[0] or r[1] not in ("none", "normal") or not r[2]: errs.append(f"bg={v} で無地にならない：{r}")
    pg.close()
    # 前作未クリアの鍵の表示にも敷き、作品選択へ は押せる
    pg = page(b, TEI, cleared=["you-shomei"])
    r = pg.evaluate("(() => { const t = document.getElementById('title'); return [t.classList.contains('has-bg'), !!t.querySelector('.lock'), [...t.querySelectorAll('.big')].map(x => x.textContent)]; })()")
    if r != [True, True, ["作品選択へ"]]: errs.append(f"鍵の表示：{r}")
    pg.close()
    return errs


@test
def item_doc_link(b):
    """もちものと同じ id の資料を持っていれば、説明に「全文を読む」が出る。資料を一枚ずつ開く作品は資料の画面、一覧で見せる作品は資料のタブの該当の場所へ"""
    errs = []
    pg = page(b, TEI, cleared=["you-shomei", "you-tenraku"])
    dismiss(pg); pg.click("text=はじめから"); pg.click("#bGo"); advance(pg)
    if overlay(pg): pg.click("#card")
    pg.evaluate("() => { const m = window.__mg; m.state.items.push('kirinuki3', 'kirinuki4'); m.openNotebook(); }")
    pg.click("#nbook >> text=もちもの")
    it = pg.locator("#nbook details.item", has_text="3枚目"); it.locator("summary").click()
    assert not it.locator(".item-doc").count()                 # 資料をまだ持っていなければ出さない
    pg.locator("#nbook .nb-x").click()
    pg.evaluate("() => { const m = window.__mg; (m.state.docs = m.state.docs || []).push('kirinuki3'); m.openNotebook(); }")
    pg.click("#nbook >> text=もちもの")
    it = pg.locator("#nbook details.item", has_text="3枚目")
    assert it.locator(".desc").is_visible()                     # 開いたまま
    assert not pg.locator("#nbook details.item", has_text="4枚目").locator(".item-doc").count()   # 資料のない物には出さない
    it.locator(".item-doc").click()
    assert pg.locator("#docview").is_visible() and "派遣作業員" in pg.inner_text("#docview")
    pg.click("#docview button")
    errs += pg.errs; pg.close()
    pg = page(b, YOU1)                                          # 第1作は資料を一覧で見せる
    dismiss(pg); pg.click("text=はじめから"); pg.click("#bGo"); advance(pg)
    if overlay(pg): pg.click("#card")
    pg.evaluate("() => { const m = window.__mg; m.state.items.push('satei'); (m.state.docs = m.state.docs || []).push('sokuhou', 'satei'); m.openNotebook(); }")
    pg.click("#nbook >> text=もちもの")
    pg.locator("#nbook details.item", has_text="査定").locator("summary").click()
    pg.locator("#nbook .item-doc").click()
    assert pg.locator("#nbook").get_attribute("data-tab") == "docs"
    assert pg.locator('#nbook [data-doc="satei"]').is_visible()
    errs += pg.errs; pg.close()
    return errs

@test
def you_epilogue(b):
    """陽の名で・隠しエピローグ：3作をクリアしていないと開かない。読むだけで、早苗の墓参り→梓の探偵事務所→クリア。作品選択には2つのシリーズのエピローグが並ぶ"""
    errs = []
    pg = page(b, YEPI, cleared=["you-shomei"])
    assert "最後の訂正" in pg.inner_text("#title")          # まだ開いていない（足りない作品の名前が出る）
    errs += pg.errs; pg.close()
    pg = page(b, YEPI, cleared=["you-shomei", "you-tenraku", "you-teisei"])
    pg.click("text=はじめから")
    # 背景の移り変わりを記録する（探偵事務所の最後の頁で、一瞬墓地の絵に戻っていた不具合の確認）
    pg.evaluate("""(() => { window.__bgseq = [];
      new MutationObserver(() => { const i = document.querySelector('#bg img'); const k = i ? i.getAttribute('src').slice(0, 80) : '-';
        if (window.__bgseq[window.__bgseq.length - 1] !== k) window.__bgseq.push(k); }).observe(document.getElementById('bg'), { childList: true }); })()""")
    pg.click("#bGo")
    for _ in range(60):
        if "プレイ時間" in pg.inner_text("body"): pg.wait_for_timeout(600); break
        if overlay(pg): pg.locator("#card, #modal").first.click(); continue
        if pg.locator("#cmd button", has_text="つぎへ").count(): pg.locator("#cmd button", has_text="つぎへ").first.click()
        pg.wait_for_timeout(300)   # 暗転（0.25秒）が終わるまで待つ。待たないと背景の戻りが見えない
    log = pg.evaluate("window.__mg.state.log.map(e => e.t).join('\\n')")
    assert "二十一年、かかった" in log and "見ないふりは、もう、しないことにしたので" in log
    assert "陽の名で 完" in pg.inner_text("body")
    names = {v[:80]: k for k, v in pg.evaluate("window.__mg.D.assets.bg").items()}
    seq = [names.get(x, x[:30]) for x in pg.evaluate("window.__bgseq")]
    assert seq == ["you3-bochi", "you3-tantei"], seq          # 探偵事務所のあとに墓地へ戻らない
    assert "you-epilogue" in pg.evaluate("localStorage.getItem('mg:cleared') || ''")
    errs += pg.errs; pg.close()
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("localStorage.setItem('mg:cleared', JSON.stringify(['kamomejima','furiko','fuyu-shiomi','you-shomei','you-tenraku','you-teisei']))")
    hp = ctx.new_page()
    hp.goto(HUB + "?s=you"); hp.wait_for_timeout(300)
    if hp.locator("#openpop .ok").count(): hp.click("#openpop .ok")
    assert "次のページ" in hp.inner_text("body") and "最後のページ" not in hp.inner_text("body")
    hp.goto(HUB + "?s=shiomi"); hp.wait_for_timeout(300)
    if hp.locator("#openpop .ok").count(): hp.click("#openpop .ok")
    assert "最後のページ" in hp.inner_text("body") and "次のページ" not in hp.inner_text("body")
    ctx.close()
    return errs


@test
def layout_check(b):
    """置き場所の点検（common/tools/check_layout.py）：今のリポジトリはすべて決まりどおり。決まりにない場所（docs の直下・games の中の攻略など）のファイルは名前を出してエラー"""
    import subprocess
    run = lambda paths=None: subprocess.run(["python3", str(ROOT / "common/tools/check_layout.py")] + (["--paths", "-"] if paths is not None else []),
                                            input=("\n".join(paths) if paths is not None else None), capture_output=True, text=True, cwd=ROOT)
    r = run()
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-400:]
    r = run(["docs/spec/testing.md", "docs/stray.md", "games/kamomejima/WALKTHROUGH.md", "games/kamomejima/src/ch1.json"])
    assert r.returncode != 0, r.stdout
    assert "docs/stray.md" in r.stdout and "games/kamomejima/WALKTHROUGH.md" in r.stdout, r.stdout
    assert "docs/spec/testing.md" not in r.stdout and "src/ch1.json" not in r.stdout, r.stdout
    assert "docs/spoilers/" in r.stdout, r.stdout  # 攻略の置き場所を教える
    return []

if __name__ == "__main__":
    import subprocess
    for f in ["common/tests/fixtures/mini", "common/tests/fixtures/deadend", "common/tests/fixtures/extras", "common/tests/fixtures/steps", "common/tests/fixtures/playbot"]:
        subprocess.run(["python3", str(ROOT / "common/tools/build.py"), str(ROOT / f)], check=True, capture_output=True)
    ok = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        only = [a for a in sys.argv[1:] if not a.startswith("-")]  # 名前の一部を渡すと、そのテストだけ
        for fn in [f for f in results if not only or any(o in f.__name__ for o in only)]:
            try:
                errs = fn(b)
                assert not errs, errs
                print("OK  ", fn.__doc__)
                ok += 1
            except Exception as e:
                print("NG  ", fn.__doc__, "→", repr(e)[:300])
        b.close()
    n = len([f for f in results if not only or any(o in f.__name__ for o in only)])
    print(f"{ok}/{n} 件 OK")
    raise SystemExit(0 if ok == n else 1)
