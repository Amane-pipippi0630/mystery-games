#!/usr/bin/env python3
"""試遊ボット：全作品の全章を機械で遊ばせて、人の試遊でしか見つからなかった種類の不具合を一覧にする。

  python3 common/tools/playbot.py                 # 全作品
  python3 common/tools/playbot.py you-tenraku     # 1作品だけ（章は --chapter ch2）
  python3 common/tools/playbot.py --md out.md     # 結果を Markdown にも書き出す

組み立て済みの games/<id>/index.html を、画面を出さない検証モードで動かす（探索は common/tools/verify.py と同じ）。
見つけるもの（作品別・章別）：

1. 詰み：章の終わりへ行けない状態（総当たり。状態が多すぎる章は確率的）
2. 未済のまま進める：最短で章を終える手順で、場面・ステップが進む直前に、まだ読んでいない
   「調べる」の文（"optional" でない物）が残っている。「陽の名で」の決まり（初出の調べ物は必須）を
   見るためのもので、lookHint を使う作品とステップ制の章だけを見る
3. 進行だけの場面でコマンドが開いている疑い：場面が自動で進んで着いた（連れていかれた・着いたとたんに
   何かが起きた）のに、そこで聞く・調べる・見せるをしても何も進まない状態
4. 章の曲：章の曲（audio.bgm）が、どの場所で鳴りうるか。作品の基本の曲と違う曲が章のすべての場所で
   鳴り続ける章は「要確認」（事件の曲の引きずりと同じ形）。章に "botOk": ["bgm"] と書いた章（対峙・回想など、
   わざと同じ曲にしている章）は一覧から外し、件数だけ出す

シナリオは直さない。詰み・エラーがあれば終了コード1（ほかの検出は報告だけ）。
"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify import JS_EXPLORE, ROOT  # noqa: E402


def act(a):
    t = a.get("t")
    if t == "move": return f"移動 {a['k']}"
    if t == "topic": return f"聞く {a['p']}/{a['tp']}"
    if t == "talk": return f"話す {a['p']}"
    if t == "look": return f"調べる {a['o']}"
    if t == "show": return f"見せる {a['i']}→{a['p']}"
    return json.dumps(a, ensure_ascii=False)


def run_game(pg, gdir, only, out):
    g = json.loads((gdir / "src/game.json").read_text(encoding="utf-8"))
    chs = {c: json.loads((gdir / "src" / f"{c}.json").read_text(encoding="utf-8")) for c in g["chapters"]}
    pg.goto((gdir / "index.html").as_uri())
    pg.wait_for_function("window.__mg && window.__mg.sim")
    base = (g.get("audio") or {}).get("bgm")
    bad = 0; prev = None; counts = {"詰み": 0, "未済": 0, "コマンド": 0, "曲": 0, "意図": 0}
    out(f"\n## {g.get('title', gdir.name)}（{gdir.name}）")
    for cid in g["chapters"]:
        ch = chs[cid]
        skip_check = bool(g.get("lookHint") or ch.get("lookHint") or ch.get("steps"))
        r = pg.evaluate(JS_EXPLORE, [cid, prev, 120000, 10, 3000, skip_check])
        prev = r["goalState"]
        if only and cid != only:
            continue
        lines = []
        # 1. 詰み
        if r["truncated"]:
            sus = r["probe"]["suspects"]
            if sus:
                bad += 1; counts["詰み"] += 1
                lines.append(f"- ✗ 詰みの疑い {len(sus)} 件（状態が多いので確率的に検査）。例：場所 {sus[0]['loc']}")
        elif not r["ends"]:
            bad += 1; counts["詰み"] += 1
            lines.append("- ✗ 章の終わりにたどり着けない")
        elif r["deadCount"]:
            bad += 1; counts["詰み"] += 1
            d = r["dead"][0]
            lines.append(f"- ✗ 詰み {r['deadCount']} 状態。例：場所 {d['loc']}／手順 " + " → ".join(act(a) for a in d["path"][-8:]))
        if r["errorCount"]:
            bad += 1
            e = r["errors"][0]
            lines.append(f"- ✗ エラー {r['errorCount']} 件。例：{act(e['action']) if isinstance(e['action'], dict) else e['action']}: {e['error'].splitlines()[0]}")
        # 2. 未済のまま進める
        for s in r["skipped"]:
            counts["未済"] += 1
            lines.append(f"- 未済のまま進める：{s['why']}（{s['i'] + 1} 手目「{act(s['action'])}」）の時点で、まだ読んでいない調べ物 " + "、".join(s["left"]))
        # 3. 進行だけの場面でコマンドが開いている
        if r["passThroughCount"]:
            counts["コマンド"] += 1
            locs = sorted({p["loc"] for p in r["passThrough"]})
            ex = r["passThrough"][0]
            lines.append(f"- コマンドが開いている疑い {r['passThroughCount']} 状態（場所 {'・'.join(locs)}）。例：" + " → ".join(act(a) for a in ex["path"][-6:]))
        # 4. 章の曲
        bg = r["bgm"]
        all_locs = sorted(set(sum(bg.values(), [])))
        desc = "、".join(f"{b}（{'・'.join(v)}）" for b, v in bg.items())
        if len(bg) == 1 and base and list(bg)[0] not in (base, "（なし）") and len(all_locs) > 1:
            if "bgm" in (ch.get("botOk") or []):
                counts["意図"] += 1   # 章に "botOk": ["bgm"]：わざと章を通して同じ曲（対峙・回想など）
            else:
                counts["曲"] += 1
                lines.append(f"- 要確認（曲）：{list(bg)[0]} が章のすべての場所で鳴り続ける（{'・'.join(all_locs)}）")
        out(f"\n### {cid}（{ch.get('label', '')} {ch.get('title', '')}）  状態 {r['states']}{'（打ち切り）' if r['truncated'] else ''}")
        out("\n".join(lines) if lines else "- 検出なし")
        out(f"- 曲：{desc}")
    out(f"\n小計：詰み {counts['詰み']} 章／未済のまま進める {counts['未済']} 件／コマンドが開いている疑い {counts['コマンド']} 章／曲の要確認 {counts['曲']} 章（意図どおりの印 {counts['意図']} 章）")
    return bad


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    if md in args: args.remove(md)
    only = sys.argv[sys.argv.index("--chapter") + 1] if "--chapter" in sys.argv else None
    if only in args: args.remove(only)
    if args:
        gdirs = [Path(args[0]).resolve() if (Path(args[0]) / "src").exists() else ROOT / "games" / args[0]]
    else:
        gdirs = [d for d in sorted((ROOT / "games").iterdir()) if (d / "src/game.json").exists()]
    buf = []
    def out(s):
        print(s, flush=True); buf.append(s)
    out("# 試遊ボットの結果")
    bad = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        for gd in gdirs:
            bad += run_game(pg, gd, only, out)
        b.close()
    out("\n結果：" + ("詰み・エラーあり" if bad else "詰み・エラーなし（ほかの検出は上の一覧を見て判断）"))
    if md:
        Path(md).write_text("\n".join(buf) + "\n", encoding="utf-8")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
