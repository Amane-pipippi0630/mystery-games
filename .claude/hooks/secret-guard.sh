#!/bin/sh
# Claude Code のフック（PreToolUse: Write・Edit・MultiEdit・NotebookEdit）。
# ファイルに書く前に、新しく書く中身にキーらしい文字列がないか、秘密情報用のファイルでないかを見る。
# 見つけたら終了コード2で止める（Claude Code は書き込みをやめ、理由を Claude に返す）。
# キーの型は .githooks/secret-patterns（コミット前の検査・CI と同じ）。
# 誤検知の行は、行のどこかに  secret-scan:allow  と書くと通る（本物のキーには使わないこと）。
# テスト: sh tests/secret_scan.sh

dir=$(cd "$(dirname "$0")/../.." && pwd)
patfile="$dir/.githooks/secret-patterns"
py=$(command -v python3 || command -v python)
if [ -z "$py" ] || [ ! -f "$patfile" ]; then
  # 検査できない環境では止めない（コミット前の検査と CI が残る）。気づけるように一言だけ出す
  echo "secret-guard: python か $patfile が見つからないので、キーの検査を飛ばしました" >&2
  exit 0
fi

# 1行目にファイル名、2行目から新しく書く中身（old_string は見ない。キーを消す編集を止めないため）
parsed=$("$py" -c '
import json, sys
d = json.load(sys.stdin)
t = d.get("tool_input") or {}
parts = [t.get("content"), t.get("new_string"), t.get("new_source")]
parts += [e.get("new_string") for e in (t.get("edits") or []) if isinstance(e, dict)]
print(t.get("file_path") or t.get("notebook_path") or "")
print("\n".join(p for p in parts if isinstance(p, str)))
') || exit 0

path=$(printf '%s\n' "$parsed" | head -n 1)
base=$(basename "$path")
case "$base" in
  .env.example|.env.sample|.env.template) ;;
  .env|.env.*|*.pem|*.p12|*.pfx|*.key|id_rsa|id_rsa.*|id_ed25519|id_ed25519.*)
    echo "秘密情報用のファイル（$base）には書けません。キーは環境変数から読むようにしてください。必要ならぴっぴに聞いてください" >&2
    exit 2 ;;
esac

pat=$(grep -vE '^(#|$)' "$patfile" | paste -sd'|' -)
hits=$(printf '%s\n' "$parsed" | tail -n +2 | grep -v 'secret-scan:allow' | grep -oE "$pat" | sed -E 's/^[^A-Za-z-]//')
if [ -n "$hits" ]; then
  first=$(printf '%s\n' "$hits" | head -n 1 | cut -c1-6)
  echo "キーらしい文字列（先頭: ${first}…）を $path に書こうとしたので止めました。キーはファイルに書かず、環境変数から読むようにしてください" >&2
  exit 2
fi
exit 0
