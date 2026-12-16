#!/usr/bin/env python3
"""作品選択ページ（リポジトリ直下の index.html）を組み立てる。

  python3 common/tools/build_hub.py

hub/hub.json の作品一覧から index.html と hub/thumbs/<id>.webp を作る。
クリア済みの作品には ⭐️、続きがある作品には「つづきあり」を出す（どちらもブラウザの保存から読む）。
三部作（trilogy: true）をすべてクリアすると、隠しエピローグが選べるようになる。
"""
import json, re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
HUB = ROOT / "hub"


def main():
    h = json.loads((HUB / "hub.json").read_text(encoding="utf-8"))
    errs = []
    # 形の点検（common/schemas/hub.schema.json。型の元は common/engine/src/types.d.ts の HubData）
    try:
        import jsonschema
        sch = json.loads((ROOT / "common" / "schemas" / "hub.schema.json").read_text(encoding="utf-8"))
        errs += [f"hub.json {'.'.join(str(x) for x in e.path) or '(全体)'}: 形が合いません（{e.message}）" for e in jsonschema.Draft7Validator(sch).iter_errors(h)]
    except ImportError:
        pass
    epis = h.get("epilogue") or []
    if isinstance(epis, dict):
        epis = [epis]
    ids = [g["id"] for g in h["games"]] + [e["id"] for e in epis]
    if len({e.get("series") for e in epis}) != len(epis):
        errs.append("hub.json：隠しエピローグは1シリーズに1つまでです")
    if len(set(ids)) != len(ids):
        errs.append("hub.json：作品の id が重なっています")
    for g in h["games"]:
        if g.get("requires") and g["requires"] not in ids:
            errs.append(f"{g['id']}: requires の {g['requires']} は作品一覧にありません")
    series_ids = [s["id"] for s in h.get("series", [])]
    if not series_ids:
        errs.append("hub.json に series がありません")
    for g in h["games"] + epis:
        if g.get("series") not in series_ids:
            errs.append(f"{g['id']}: series '{g.get('series')}' が series 一覧にありません")
    thumbs = HUB / "thumbs"
    thumbs.mkdir(exist_ok=True)
    for f in thumbs.glob("*.webp"):
        f.unlink()
    for g in h["games"] + epis:
        if not re.match(r"^[a-z0-9-]+$", g["id"]):
            errs.append(f"{g['id']}: id は英小文字・数字・ハイフン")
        if g.get("status") in ("play", "debug") and not (ROOT / g["path"]).exists():
            errs.append(f"{g['id']}: {g['path']} がありません（common/tools/build.py で組み立ててください）")
        if g.get("thumb"):
            src = ROOT / g["thumb"]
            if not src.exists():
                errs.append(f"{g['id']}: サムネイル {g['thumb']} がありません")
                continue
            im = Image.open(src).convert("RGB")
            w = 640
            if im.width > w:
                im = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
            im.save(thumbs / f"{g['id']}.webp", "WEBP", quality=78, method=6)
            g["thumbUrl"] = f"hub/thumbs/{g['id']}.webp"
    if errs:
        raise SystemExit("エラー:\n" + "\n".join(errs))
    data = json.dumps(h, ensure_ascii=False).replace("</", "<\\/")
    html = (HUB / "template.html").read_text(encoding="utf-8").replace("{{TITLE}}", "・".join(x["name"] for x in h["series"])).replace("{{DATA}}", data)
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    print(f"できあがり: index.html（作品 {len(h['games'])} 本）")


if __name__ == "__main__":
    main()

