#!/usr/bin/env python3
"""ゲームを1枚のHTMLに組み立てる。

使い方:
  python3 common/tools/build.py shiomi-port          # games/shiomi-port/index.html を作る
  python3 common/tools/build.py shiomi-port --check  # シナリオの点検だけする
  python3 common/tools/build.py common/tests/fixtures/mini  # フォルダを直接指定してもよい
  python3 common/tools/build.py shiomi-port --inline # 背景もHTMLに埋め込み、1ファイルにする

games/<id>/src/ に game.json・章ごとの <章id>.json・bg/<名前>.jpg を置く。
エンジン（common/engine/）とシナリオはHTMLに埋め込み、背景は幅1280pxのWebPにして
games/<id>/bg/ に書き出す。背景は起動時にまとめて読み込むので、遊んでいる間は通信しない。
もちものの画像は src/item/<名前>.jpg に置き、game.json の itemImg: {アイテムid: "名前"} で
結びつける。幅480pxのWebPにして games/<id>/item/ に書き出す（任意。無い物は文字だけ）。
"""
import base64, hashlib, io, json, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent


# ---------- エンジン（TypeScript → JavaScript） ----------
# common/engine/src/NN-*.ts を tsc で JavaScript にし、番号の順につないで、ひとつの即時関数に包む。
# 動きは TypeScript にする前の engine.js と同じ（型を消すだけ）。tsc が要る（npm install -g typescript）
ENGINE_HEAD = """// mystery-games 共通エンジン（common/engine/src/*.ts から組み立てたもの。直すときは common/engine/src を直す）
// シナリオは <script id="game-data"> の JSON から読む（common/tools/build.py が埋め込む）。
// 書き方は common/engine/README.md を参照。
'use strict';
(() => {
"""
_engine_cache = None


def engine_js():
    global _engine_cache
    if _engine_cache is not None:
        return _engine_cache
    eng = ROOT / "common" / "engine"
    srcs = sorted((eng / "src").glob("[0-9][0-9]-*.ts"))
    out = eng / ".out"
    outs = [out / (p.stem + ".js") for p in srcs]
    newest = max([p.stat().st_mtime for p in srcs] + [(eng / "tsconfig.json").stat().st_mtime, (eng / "src" / "types.d.ts").stat().st_mtime])
    if not all(o.exists() and o.stat().st_mtime >= newest for o in outs):
        tsc = shutil.which("tsc")
        if not tsc:
            sys.exit("エラー: tsc（TypeScript）が見つかりません。npm install -g typescript で入れてください")
        r = subprocess.run([tsc, "-p", str(eng / "tsconfig.json")], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("エラー: エンジンの型の点検で止まりました\n" + (r.stdout + r.stderr))
        for o in outs:
            o.touch()
    parts = []
    for o in outs:
        t = o.read_text(encoding="utf-8")
        t = re.sub(r'^"use strict";\n', "", t)
        parts.append(t)
    _engine_cache = ENGINE_HEAD + "".join(parts) + "})();\n"
    return _engine_cache
BG_WIDTH = 1280      # 背景の最大幅（px）
ITEM_WIDTH = 480     # もちもの画像の最大幅（px）
BG_QUALITY = 80      # WebPの画質
NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
TOK = re.compile(r"\s*(\|\||&&|!|\(|\)|true|false|[a-z]+:[A-Za-z0-9_\-]+(?:\s*(?:>=|<=|==|!=|>|<)\s*-?\d+)?)")
TERM = re.compile(r"^([a-z]+):([A-Za-z0-9_\-]+)(?:\s*(>=|<=|==|!=|>|<)\s*(-?\d+))?$")
EFFECTS = {"give", "take", "flag", "unflag", "set", "inc", "miss", "toast", "goto", "puzzle", "ending", "chapter", "event", "card", "board", "choice", "doc", "search"}


class Checker:
    def __init__(self, game):
        self.g = game
        self.errors = []
        self.warnings = []

    def err(self, where, msg): self.errors.append(f"{where}: {msg}")
    def warn(self, where, msg): self.warnings.append(f"{where}: {msg}")

    def cond(self, where, src, ch):
        if not src:
            return
        pos, depth = 0, 0
        while pos < len(src):
            m = TOK.match(src, pos)
            if not m:
                if src[pos:].strip():
                    self.err(where, f"条件の書き方が正しくありません: {src}")
                return
            t = m.group(1); pos = m.end()
            if t == "(": depth += 1
            elif t == ")": depth -= 1
            elif t not in ("||", "&&", "!", "true", "false"):
                k, n = TERM.match(t).group(1, 2)
                if k == "has" and n not in self.g["items"]:
                    self.err(where, f"アイテム {n} は items にありません")
                elif k == "here" and n not in ch["locations"]:
                    self.err(where, f"場所 {n} はありません")
                elif k == "talked" and n not in self.g["people"]:
                    self.err(where, f"人物 {n} は people にありません")
                elif k == "step" and n not in [x.get("id") for x in ch.get("steps", [])]:
                    self.err(where, f"ステップ {n} はこの章の steps にありません")
                elif k not in ("has", "flag", "here", "var", "talked", "step"):
                    self.err(where, f"不明な条件 {k}:")
        if depth:
            self.err(where, f"かっこの数が合いません: {src}")

    def effects(self, where, lst, ch):
        for e in lst or []:
            k, _, a = e.partition(":")
            if k not in EFFECTS:
                self.err(where, f"不明な効果: {e}")
            elif k in ("give", "take") and a not in self.g["items"]:
                self.err(where, f"アイテム {a} は items にありません")
            elif k == "goto" and a not in ch["locations"]:
                self.err(where, f"場所 {a} はありません")
            elif k == "puzzle" and a not in ch.get("puzzles", {}):
                self.err(where, f"謎解き {a} はありません")
            elif k == "ending" and a not in self.g.get("endings", {}):
                self.err(where, f"エンディング {a} はありません")
            elif k == "chapter" and a not in self.g["chapters"]:
                self.err(where, f"章 {a} はありません")
            elif k == "board" and a not in ch.get("boards", {}):
                self.err(where, f"推理ボード {a} はありません")
            elif k == "choice" and a not in ch.get("choices", {}):
                self.err(where, f"選択式の問い {a} はありません")
            elif k == "search" and a not in ch.get("searches", {}):
                self.err(where, f"記事の検索 {a} はありません")
            elif k == "doc" and a not in self.g.get("docs", {}):
                self.err(where, f"資料 {a} は game.json の docs にありません")
            elif k == "event" and a not in ch.get("events", {}):
                self.err(where, f"イベント {a} はありません")
            elif k == "card" and ":" not in a:
                self.err(where, f"card は card:人物id:文 の形で書きます（人物なしは card::文）: {e}")
            elif k == "set" and not re.match(r"^[A-Za-z0-9_\-]+=-?\d+$", a):
                self.err(where, f"set は set:名前=数 の形で書きます: {e}")

    def entry(self, where, e, ch):
        if e is None:
            return
        if isinstance(e, str):
            return
        if isinstance(e, list):
            for i, r in enumerate(e):
                self.rule(f"{where}[{i}]", r, ch)
            if e and e[-1].get("if"):
                self.warn(where, "最後のルールに条件があります（どれにも当てはまらないと既定の文になります）")
        elif "seq" in e:
            for i, r in enumerate(e["seq"]):
                self.rule(f"{where}.seq[{i}]", r, ch)
        else:
            self.rule(where, e, ch)

    def rule(self, where, r, ch):
        if isinstance(r, str):
            return
        self.cond(where, r.get("if"), ch)
        self.effects(where, r.get("do"), ch)
        if not r.get("text") and not r.get("do") and not r.get("hints"):
            self.err(where, "text も do もありません")
        if r.get("card") is True and not r.get("text"):
            self.err(where, "card: true には text が必要です（または card に要約を書く）")


def gamedir(arg):
    p = Path(arg)
    return p.resolve() if (p / "src").exists() else ROOT / "games" / arg


# ---------- 形の点検（common/schemas/*.schema.json。型の元は common/engine/src/types.d.ts、作り直しは common/tools/make_schemas.sh） ----------
_schemas = {}


def schema_errors(kind, data, where):
    """JSON の形が common/schemas/<kind>.schema.json に合うか。jsonschema がなければ点検を飛ばす"""
    try:
        import jsonschema
    except ImportError:
        return []
    if kind not in _schemas:
        _schemas[kind] = json.loads((ROOT / "common" / "schemas" / f"{kind}.schema.json").read_text(encoding="utf-8"))
    v = jsonschema.Draft7Validator(_schemas[kind])
    return [f"{where} {'.'.join(str(x) for x in e.path) or '(全体)'}: 形が合いません（{e.message}）" for e in v.iter_errors(data)]


def walk(o, fn, key=None):
    """JSON の中を全部たどって、(キー, 値) ごとに fn を呼ぶ"""
    if isinstance(o, dict):
        for k, v in o.items():
            fn(k, v)
            walk(v, fn, k)
    elif isinstance(o, list):
        for v in o:
            walk(v, fn, key)


# エンジンが自分で数える変数（シナリオで set/inc しなくても条件に使える）
ENGINE_VARS = {"hints", "miss", "notes", "playSec", "searches", "turns"}


def check_refs(c, g):
    """フラグと変数：立てる側（do の flag:・set:・inc:、矛盾をついたときの contra_<id>）と、使う側（条件式の flag:・var:）を突き合わせる。
    一度も立てられないフラグ・変数を条件で使っていたらエラー。立てたのに使われないフラグは注意"""
    sets_f, sets_v = set(), set(ENGINE_VARS)
    uses_f, uses_v = {}, {}

    def on(k, v):
        if k == "do" and isinstance(v, list):
            for e in v:
                if not isinstance(e, str):
                    continue
                kind, _, a = e.partition(":")
                if kind == "flag":
                    sets_f.add(a)
                elif kind == "set":
                    sets_v.add(a.split("=")[0])
                elif kind == "inc":
                    sets_v.add(a)
        elif k in ("if", "unlock", "need", "semi") and isinstance(v, str):
            for t in TOK.findall(v):
                m = TERM.match(t)
                if not m:
                    continue
                if m.group(1) == "flag":
                    uses_f.setdefault(m.group(2), v)
                elif m.group(1) == "var":
                    uses_v.setdefault(m.group(2), v)
    plain = {k: v for k, v in g.items() if not k.startswith("_") and k != "assets"}
    walk(plain, on)
    for C in g["chapters"].values():
        for x in C.get("contradictions", []):
            sets_f.add("contra_" + x.get("id", ""))
    for n, src in sorted(uses_f.items()):
        if n not in sets_f:
            c.err("フラグ", f"{n} はどこでも立てていないのに、条件で使われています（{src}）")
    for n, src in sorted(uses_v.items()):
        if n not in sets_v:
            c.err("変数", f"{n} はどこでも set/inc していないのに、条件で使われています（{src}）")
    defined = set(re.findall(r'"cardId":\s*"([^"]+)"', json.dumps(plain, ensure_ascii=False)))
    paired = {x for C in g["chapters"].values() for xx in C.get("contradictions", []) for pr in xx.get("pairs", []) for x in pr}
    lonely = sorted(defined - paired)
    if lonely:
        c.warn("証言カード", f"cardId があるのに、どの矛盾の組にも使われていないカード {len(lonely)} 枚（情報だけのカードなら問題なし。2026-12-02 に全作品を既知と判定）")
    unused = sorted(f for f in sets_f - set(uses_f) if not f.startswith("contra_"))
    if unused:
        c.warn("フラグ", f"立てたのに条件で使われていないフラグ {len(unused)} 個：" + "、".join(unused))


def load(gid):
    src = gamedir(gid) / "src"
    g = json.loads((src / "game.json").read_text(encoding="utf-8"))
    serr = schema_errors("game", g, "game.json")
    order = g["chapters"]
    g["chapters"] = {}
    for cid in order:
        c = json.loads((src / f"{cid}.json").read_text(encoding="utf-8"))
        if c.get("id") != cid:
            raise SystemExit(f"{cid}.json の id が {c.get('id')} になっています")
        serr += schema_errors("chapter", c, f"{cid}.json")
        g["chapters"][cid] = c
    g["_schema_errors"] = serr
    g["assets"] = {"bg": {}, "item": {}}
    g["_bgsrc"] = {}
    bgdir = src / "bg"
    if bgdir.exists():
        for f in sorted(bgdir.iterdir()):
            if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                g["_bgsrc"][f.stem] = f
                g["assets"]["bg"][f.stem] = f"bg/{f.stem}.webp"
    g["_itemsrc"] = {}
    idir = src / "item"
    if idir.exists():
        for f in sorted(idir.iterdir()):
            if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                g["_itemsrc"][f.stem] = f
                g["assets"]["item"][f.stem] = f"item/{f.stem}.webp"
    return g


def check_audio(c, g):
    """音：game.json の audio、章の audio、イベント・エンディングの bgm が assets/audio/ にあるか"""
    A = g.get("audio")
    if not A:
        return
    adir = ROOT / "assets" / "audio"
    # 音のファイルを差し替えたら URL も変わるようにする（ブラウザに古い音が残らないように）
    h = hashlib.md5()
    for f in sorted(adir.glob("*.m4a")):
        h.update(f.name.encode()); h.update(f.read_bytes())
    A["v"] = h.hexdigest()[:8]
    def need(where, n):
        if isinstance(n, list):   # 章の bgm は条件つきのリストでもよい [{"if": 条件, "bgm": 曲名}]
            for i, r in enumerate(n):
                need(f"{where}[{i}]", r.get("bgm") if isinstance(r, dict) else r)
            return
        if n and not (adir / f"{n}.m4a").exists():
            c.err(where, f"音 {n} が assets/audio/ にありません")
    locs = {l for ch in g["chapters"].values() for l in ch["locations"]}
    for k in ("title", "bgm", "deduce", "ending"):
        need(f"audio.{k}", A.get(k))
    need("audio.step", A.get("step") and "se_step_" + A["step"])
    for l, n in A.get("amb", {}).items():
        if l not in locs:
            c.err("audio.amb", f"場所 {l} はどの章にもありません")
        need(f"audio.amb.{l}", n)
    missing = sorted(locs - set(A.get("amb", {})))
    if missing:
        c.warn("audio.amb", "環境音のない場所：" + "、".join(missing))
    for cid, ch in g["chapters"].items():
        CA = ch.get("audio", {})
        need(f"{cid}.audio.bgm", CA.get("bgm"))
        need(f"{cid}.audio.deduce", CA.get("deduce"))
        for l, n in CA.get("amb", {}).items():
            if l not in ch["locations"]:
                c.err(f"{cid}.audio.amb", f"場所 {l} はこの章にありません")
            need(f"{cid}.audio.amb.{l}", n)
        for eid, E in ch.get("events", {}).items():
            need(f"{cid}.events.{eid}.bgm", E.get("bgm"))
            if E.get("amb"):
                need(f"{cid}.events.{eid}.amb", E["amb"])
    for eid, E in g.get("endings", {}).items():
        need(f"endings.{eid}.bgm", E.get("bgm"))


def check(g):
    c = Checker(g)
    for k, f in g["_bgsrc"].items():
        if not NAME.match(k):
            c.err(f"src/bg/{f.name}", "ファイル名は英小文字・数字・ハイフンにしてください")
        else:
            w, h = Image.open(f).size
            if w < 1024:
                c.warn(f"src/bg/{f.name}", f"幅が {w}px です（1280px以上がおすすめ）")
            if abs(w / h - 16 / 9) > 0.03:
                c.warn(f"src/bg/{f.name}", f"縦横比が16:9ではありません（{w}x{h}）。はみ出た部分は切れます")
    for k, f in g["_itemsrc"].items():
        if not NAME.match(k):
            c.err(f"src/item/{f.name}", "ファイル名は英小文字・数字・ハイフンにしてください")
    for iid, name in (g.get("itemImg") or {}).items():
        if iid not in g["items"]:
            c.err("game.itemImg", f"アイテム {iid} は items にありません")
        elif name not in g["_itemsrc"]:
            c.err("game.itemImg", f"もちもの画像 {name} が src/item にありません")
    for x in g.get("_schema_errors", []):
        c.err("形", x)
    if c.errors:   # 形が合わないと、ほかの点検が読み違えるので、ここで止める
        return c
    check_refs(c, g)
    if g["start"] not in g["chapters"]:
        c.err("game", f"start の章 {g['start']} がありません")
    check_audio(c, g)
    # もちものの説明（itemInfo: {id: "説明" または [{"if": 条件, "text": 説明}, …]}。上から最初に合うもの）
    ch0 = next(iter(g["chapters"].values()))
    for it, v in g.get("itemInfo", {}).items():
        if it not in g["items"]:
            c.err(f"itemInfo.{it}", f"アイテム {it} は items にありません")
        for r in (v if isinstance(v, list) else []):
            c.cond(f"itemInfo.{it}", r.get("if"), ch0)
    nodesc = [it for it in g["items"] if g.get("itemInfo") is not None and it not in g["itemInfo"]]
    if nodesc:
        c.warn("itemInfo", "説明のないもちもの：" + "、".join(nodesc))
    bgs = g["assets"]["bg"]
    ts = g.get("titleScreen") or {}
    if ts.get("bg") and ts["bg"] not in bgs:
        c.err("titleScreen.bg", f"背景 {ts['bg']} が src/bg にありません")
    if "bgDim" in ts:
        d = ts["bgDim"]
        if not (isinstance(d, list) and len(d) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1 for x in d)):
            c.err("titleScreen.bgDim", "0〜1 の数を2つ並べてください（[上, 下]）")
    for eid, e in g.get("endings", {}).items():
        for k in ("bg", "finalBg"):
            if e.get(k) and e[k] not in bgs:
                c.err(f"endings.{eid}", f"背景 {e[k]} が src/bg にありません")
        for i, r in enumerate(e.get("ranks", [])):
            c.cond(f"endings.{eid}.ranks[{i}]", r.get("if"), {"locations": {}})
    for cid, ch in g["chapters"].items():
        w = cid
        if ch["start"]["loc"] not in ch["locations"]:
            c.err(w, f"開始場所 {ch['start']['loc']} がありません")
        looks = ch.get("look", {})
        for lid, L in ch["locations"].items():
            lbg = L.get("bg")
            for b in ([r.get("bg") for r in lbg] if isinstance(lbg, list) else [lbg]):
                if b and b not in bgs:
                    c.err(f"{w}.{lid}", f"背景 {b} が src/bg にありません")
            c.cond(f"{w}.{lid}.unlock", L.get("unlock"), ch)
            for p in L.get("people", []):
                if isinstance(p, dict):
                    c.cond(f"{w}.{lid}.people", p.get("if"), ch)
                    p = p["id"]
                if p not in g["people"]:
                    c.err(f"{w}.{lid}", f"人物 {p} は people にありません")
                elif p not in ch.get("talk", {}):
                    c.warn(f"{w}.{lid}", f"{p} の会話（talk）がありません")
            for o in L.get("objs", {}):
                if o not in looks:
                    c.warn(f"{w}.{lid}", f"{o} を調べたときの文（look）がありません")
            c.entry(f"{w}.{lid}.arrive", L.get("arrive"), ch)
        for eid, E in ch.get("events", {}).items():
            if E.get("bg") and E["bg"] not in bgs:
                c.err(f"{w}.events.{eid}", f"背景 {E['bg']} が src/bg にありません")
            c.effects(f"{w}.events.{eid}", E.get("do"), ch)
        for i, r in enumerate(ch.get("triggers", [])):
            c.rule(f"{w}.triggers[{i}]", r, ch)
            if not any(e.startswith("flag:") for e in r.get("do", [])):
                c.warn(f"{w}.triggers[{i}]", "do に flag がないと、同じトリガーが何度も動きます")
        for i, r in enumerate(ch.get("onMove", [])):
            c.rule(f"{w}.onMove[{i}]", r, ch)
        for p, e in ch.get("talk", {}).items():
            if p not in g["people"]:
                c.err(f"{w}.talk", f"人物 {p} は people にありません")
            if isinstance(e, dict) and "topics" in e:
                for t, te in e["topics"].items():
                    if t not in g.get("topics", {}):
                        c.err(f"{w}.talk.{p}", f"話題 {t} は game.json の topics にありません")
                    c.entry(f"{w}.talk.{p}.{t}", te, ch)
            else:
                c.entry(f"{w}.talk.{p}", e, ch)
        for p, m in ch.get("show", {}).items():
            for it, e in m.items():
                if it not in g["items"]:
                    c.err(f"{w}.show.{p}", f"アイテム {it} は items にありません")
                c.entry(f"{w}.show.{p}.{it}", e, ch)
        sids = [x.get("id") for x in ch.get("steps", [])]
        if len(set(sids)) != len(sids):
            c.err(f"{w}.steps", "ステップの id が重なっています")
        for x in ch.get("steps", []):
            sw = f"{w}.steps.{x.get('id')}"
            if not x.get("need"):
                c.err(sw, "need（必須の条件）がありません")
            c.cond(sw, x.get("need"), ch)
            c.cond(sw, x.get("semi"), ch)
            if x.get("at") and x["at"] not in ch["locations"]:
                c.err(sw, f"at の場所 {x['at']} はありません")
            c.effects(sw, x.get("do"), ch)
        all_objs = {o for L in ch["locations"].values() for o in (L.get("objs") or {})}
        for o, e in looks.items():
            c.entry(f"{w}.look.{o}", e, ch)
            if o not in all_objs:
                c.warn(f"{w}.look.{o}", "どの場所の objs にもないので、調べられません")
        present = {(p["id"] if isinstance(p, dict) else p) for L in ch["locations"].values() for p in L.get("people", [])}
        present |= set(ch.get("phone") or {})   # 電話で話せる人
        for p, cnd in (ch.get("phone") or {}).items():
            if p not in (g.get("people") or {}):
                c.err(f"{w}.phone.{p}", "people にいない人です")
            c.cond(f"{w}.phone.{p}", cnd, ch)
        for p in ch.get("talk", {}):
            if p not in present:
                c.warn(f"{w}.talk.{p}", "この章のどの場所にもいないので、話を聞けません")
        for pid, P in ch.get("puzzles", {}).items():
            if len(P["answer"]) != P["length"]:
                c.err(f"{w}.puzzles.{pid}", "answer の長さが length と合いません")
            for x in P.get("answers", []):
                if len(x) != P["length"]:
                    c.err(f"{w}.puzzles.{pid}", f"answers の {x} の長さが length と合いません")
            c.rule(f"{w}.puzzles.{pid}.success", P["success"], ch)
        # 証言カードは章をまたいで残るので、この章までのすべての章から集める
        order = list(g["chapters"])
        card_ids = set()
        for prev_id in order[:order.index(cid) + 1]:
            card_ids |= set(re.findall(r'"cardId":\s*"([^"]+)"', json.dumps(g["chapters"][prev_id], ensure_ascii=False)))
        for i, x in enumerate(ch.get("contradictions", [])):
            wx = f"{w}.contradictions[{i}]"
            if not re.match(r"^[A-Za-z0-9_\-]+$", x.get("id", "")):
                c.err(wx, "id は英数字で書きます")
            for pair in x.get("pairs", []):
                for cid_ in pair:
                    if cid_ not in card_ids:
                        c.err(wx, f"証言カード {cid_} がありません（cardId を付けたルールが必要）")
            c.cond(wx, x.get("if"), ch)
            c.effects(wx, x.get("do"), ch)
        for bid, B in ch.get("boards", {}).items():
            ids = [x["id"] for x in B["conditions"]]
            for x in B["conditions"]:
                for p_ in x["keeps"]:
                    if p_ not in B["suspects"]:
                        c.err(f"{w}.boards.{bid}", f"条件 {x['id']} の {p_} が suspects にありません")
            left = [p_ for p_ in B["suspects"] if all(p_ in x["keeps"] for x in B["conditions"] if x.get("correct"))]
            if left != [B["culprit"]]:
                c.err(f"{w}.boards.{bid}", f"正しい条件をすべて選んだときに残るのが {left} で、犯人 {B['culprit']} ひとりになりません")
            for x in B["conditions"]:
                if not x.get("correct") and B["culprit"] in x["keeps"]:
                    c.err(f"{w}.boards.{bid}", f"まちがった条件 {x['id']} に犯人が当てはまっています（まちがいを選んでも犯人が残ってしまう）")
                if x.get("correct") and B["culprit"] not in x["keeps"]:
                    c.err(f"{w}.boards.{bid}", f"正しい条件 {x['id']} に犯人が当てはまっていません")
            c.rule(f"{w}.boards.{bid}.success", B["success"], ch)
        for qid, Q in ch.get("choices", {}).items():
            if len(Q.get("options", [])) < 2:
                c.err(f"{w}.choices.{qid}", "選択肢は2つ以上にします")
            for i, o in enumerate(Q.get("options", [])):
                if not o.get("label"):
                    c.err(f"{w}.choices.{qid}[{i}]", "label がありません")
                c.rule(f"{w}.choices.{qid}[{i}]", o, ch)
        for sid, Q in ch.get("searches", {}).items():
            for i, e in enumerate(Q.get("entries", [])):
                if not e.get("keys"):
                    c.err(f"{w}.searches.{sid}[{i}]", "keys がありません")
                c.rule(f"{w}.searches.{sid}[{i}]", e, ch)
        if "think" in ch:
            c.entry(f"{w}.think", ch["think"], ch)
        if ch.get("assistant") and ch["assistant"] not in g["people"]:
            c.err(w, f"助手 {ch['assistant']} は people にありません")
        A = ch.get("accuse")
        if A:
            for p in A["suspects"]:
                if p not in g["people"]:
                    c.err(f"{w}.accuse", f"人物 {p} は people にありません")
            if A["culprit"] not in A["suspects"]:
                c.err(f"{w}.accuse", "culprit が suspects に入っていません")
            if A.get("do"):
                c.effects(f"{w}.accuse.do", A["do"], ch)
            elif A.get("ending") not in g.get("endings", {}):
                c.err(f"{w}.accuse", f"エンディング {A.get('ending')} はありません")
            for i, r in enumerate(A.get("required", [])):
                c.cond(f"{w}.accuse.required[{i}]", r["if"], ch)
            for p, e in A.get("wrong", {}).items():
                c.entry(f"{w}.accuse.wrong.{p}", e, ch)
    return c


def build(gid, only_check=False):
    g = load(gid)
    c = check(g)
    for x in c.warnings:
        print("注意:", x)
    for x in c.errors:
        print("エラー:", x)
    if c.errors:
        raise SystemExit(f"{len(c.errors)}件のエラーがあります")
    if only_check:
        print("点検OK")
        return
    out_dir = gamedir(gid)
    inline = "--inline" in sys.argv
    bg_out = out_dir / "bg"
    if bg_out.exists():
        shutil.rmtree(bg_out)
    total = 0
    for k, f in g.pop("_bgsrc").items():
        im = Image.open(f).convert("RGB")
        if im.width > BG_WIDTH:
            im = im.resize((BG_WIDTH, round(BG_WIDTH * im.height / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=BG_QUALITY, method=6)
        total += buf.tell()
        if inline:
            g["assets"]["bg"][k] = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
        else:
            bg_out.mkdir(exist_ok=True)
            (bg_out / f"{k}.webp").write_bytes(buf.getvalue())
    item_out = out_dir / "item"
    if item_out.exists():
        shutil.rmtree(item_out)
    for k, f in g.pop("_itemsrc").items():
        im = Image.open(f).convert("RGB")
        if im.width > ITEM_WIDTH:
            im = im.resize((ITEM_WIDTH, round(ITEM_WIDTH * im.height / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=BG_QUALITY, method=6)
        if inline:
            g["assets"]["item"][k] = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
        else:
            item_out.mkdir(exist_ok=True)
            (item_out / f"{k}.webp").write_bytes(buf.getvalue())
    eng = ROOT / "common" / "engine"
    data = json.dumps(g, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = (eng / "template.html").read_text(encoding="utf-8")
    html = (html.replace("{{TITLE}}", g["title"])
                .replace("{{CSS}}", (eng / "engine.css").read_text(encoding="utf-8"))
                .replace("{{JS}}", engine_js())
                .replace("{{DATA}}", data))
    out = out_dir / "index.html"
    out.write_text(html, encoding="utf-8")
    n = len(g["assets"]["bg"])
    print(f"できあがり: {out}（{out.stat().st_size // 1024} KB）、背景 {n} 枚 {total // 1024} KB" + ("（HTMLに埋め込み）" if inline else f"（{bg_out.name}/）"))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    build(args[0], "--check" in sys.argv)

