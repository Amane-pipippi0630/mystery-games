#!/usr/bin/env python3
"""置き場所の点検。リポジトリに入っているファイルが common/layout.json の決まりどおりの場所にあるかを見る。

  python3 common/tools/check_layout.py                 # git に入っているファイル（追加予定のものも含む）を点検
  python3 common/tools/check_layout.py --paths -       # 標準入力の1行1パスを点検（テスト用）

決まりにないファイルがあれば、名前と置き場所のヒントを出して終了コード 1。
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
RULES = json.loads((ROOT / "common" / "layout.json").read_text(encoding="utf-8"))


def to_rx(glob: str) -> re.Pattern:
    """{a,b} は選択、** は / をまたぐ、* は / をまたがない"""
    out, i = "", 0
    while i < len(glob):
        c = glob[i]
        if glob.startswith("**", i):
            out += ".*"; i += 2; continue
        if c == "*":
            out += "[^/]*"
        elif c == "?":
            out += "[^/]"
        elif c == "{":
            j = glob.index("}", i)
            out += "(?:" + "|".join(to_rx(p).pattern[1:-1] for p in glob[i + 1:j].split(",")) + ")"
            i = j
        else:
            out += re.escape(c)
        i += 1
    return re.compile("^" + out + "$")


PLACES = [(to_rx(p["glob"]), p) for p in RULES["places"]]
HINTS = [(to_rx(h["glob"]), h["say"]) for h in RULES["hints"]]


def misplaced(paths):
    for p in paths:
        if not any(rx.match(p) for rx, _ in PLACES):
            yield p, next((say for rx, say in HINTS if rx.match(p)), "置き場所の決まり（common/layout.json・docs/README.md）を見て、合う場所へ動かす。新しい種類の物なら決まりに足す")


def tracked():
    r = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                       capture_output=True, text=True, check=True)
    # 消したが、まだコミットしていないファイルは除く
    return [p for p in r.stdout.split("\n") if p and (ROOT / p).exists()]


if __name__ == "__main__":
    paths = [l.strip() for l in sys.stdin if l.strip()] if sys.argv[1:3] == ["--paths", "-"] else tracked()
    bad = list(misplaced(paths))
    for p, say in bad:
        print(f"置き場所の決まりにない: {p}\n    → {say}")
    print(f"{len(paths)} 件を点検、決まりにないもの {len(bad)} 件")
    sys.exit(1 if bad else 0)
