#!/bin/sh
# キーの検査（.githooks/pre-commit と .claude/hooks/secret-guard.sh）のテスト。
#   sh tests/secret_scan.sh
# 一時ディレクトリに使い捨てのリポジトリを作って確かめる。この作業ツリーには触らない。
# 本物に見えるキーをこのファイルに書くと検査に掛かるので、キーは実行時に組み立てる。

root=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
pass=0; fail=0
ok()  { pass=$((pass + 1)); echo "ok   $1"; }
ng()  { fail=$((fail + 1)); echo "NG   $1"; }

g35=$(printf 'x%.0s' $(seq 35))
GOOGLE="AI""za$g35"
GITHUB="gh""p_$(printf 'a%.0s' $(seq 36))"

# 使い捨てのリポジトリ（フックとパターンを写す）
repo="$tmp/repo"
mkdir -p "$repo/.githooks" "$repo/.claude/hooks"
cp "$root/.githooks/pre-commit" "$root/.githooks/secret-patterns" "$repo/.githooks/"
cp "$root/.claude/hooks/secret-guard.sh" "$repo/.claude/hooks/" 2>/dev/null
cd "$repo" || exit 1
git init -q && git config user.email t@example.com && git config user.name t
git config core.hooksPath .githooks
echo base > a.txt && git add a.txt && git commit -qm base

# --- 1. コミット前（pre-commit） ---
echo "key = $GOOGLE" > k.txt; git add k.txt
if git commit -qm k 2>/dev/null; then ng "pre-commit: Google のキーを止める"; git reset -q --soft HEAD~1; else ok "pre-commit: Google のキーを止める"; fi
git restore --staged k.txt; rm k.txt

echo "ok = 1" > fine.txt; git add fine.txt
if git commit -qm fine 2>/dev/null; then ok "pre-commit: ふつうの行は通す"; else ng "pre-commit: ふつうの行は通す"; fi

echo "$GITHUB # secret-scan:allow" > allow.txt; git add allow.txt
if git commit -qm allow 2>/dev/null; then ok "pre-commit: secret-scan:allow の行は通す"; else ng "pre-commit: secret-scan:allow の行は通す"; fi

echo "X=1" > .env; git add -f .env
if git commit -qm env 2>/dev/null; then ng "pre-commit: .env を止める"; git reset -q --soft HEAD~1; else ok "pre-commit: .env を止める"; fi
git restore --staged .env; rm .env

# --- 2. PR の範囲（SECRET_SCAN_BASE。CI で使う） ---
base=$(git rev-parse HEAD)
echo "token: $GITHUB" > leak.txt; git add leak.txt; git commit -qm leak --no-verify
if SECRET_SCAN_BASE=$base sh .githooks/pre-commit 2>/dev/null; then ng "範囲: 追加されたキーを見つける"; else ok "範囲: 追加されたキーを見つける"; fi
if SECRET_SCAN_BASE=HEAD sh .githooks/pre-commit 2>/dev/null; then ok "範囲: 差分がなければ通す"; else ng "範囲: 差分がなければ通す"; fi

# --- 3. Claude Code のフック（secret-guard.sh） ---
guard=.claude/hooks/secret-guard.sh
run_guard() { printf '%s' "$1" | sh "$guard" >/dev/null 2>&1; echo $?; }
if [ ! -f "$guard" ]; then
  ng "フック: secret-guard.sh がある"
else
  code=$(run_guard "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"x.js\",\"content\":\"const k = '$GOOGLE'\"}}")
  [ "$code" = 2 ] && ok "フック: Write の中身のキーを止める（終了コード2）" || ng "フック: Write の中身のキーを止める（終了コード2、実際は $code）"
  code=$(run_guard "{\"tool_name\":\"Edit\",\"tool_input\":{\"file_path\":\"x.js\",\"old_string\":\"a\",\"new_string\":\"$GITHUB\"}}")
  [ "$code" = 2 ] && ok "フック: Edit の new_string のキーを止める" || ng "フック: Edit の new_string のキーを止める（実際は $code）"
  code=$(run_guard "{\"tool_name\":\"Edit\",\"tool_input\":{\"file_path\":\"x.js\",\"old_string\":\"$GITHUB\",\"new_string\":\"process.env.TOKEN\"}}")
  [ "$code" = 0 ] && ok "フック: キーを消す編集（old_string 側）は通す" || ng "フック: キーを消す編集（old_string 側）は通す（実際は $code）"
  code=$(run_guard '{"tool_name":"Write","tool_input":{"file_path":"x.js","content":"const a = 1"}}')
  [ "$code" = 0 ] && ok "フック: ふつうの中身は通す" || ng "フック: ふつうの中身は通す（実際は $code）"
  code=$(run_guard '{"tool_name":"Write","tool_input":{"file_path":"sub/.env","content":"A=1"}}')
  [ "$code" = 2 ] && ok "フック: .env への書き込みを止める" || ng "フック: .env への書き込みを止める（実際は $code）"
  code=$(run_guard '{"tool_name":"Write","tool_input":{"file_path":".env.example","content":"A=dev-only"}}')
  [ "$code" = 0 ] && ok "フック: .env.example は通す" || ng "フック: .env.example は通す（実際は $code）"
fi

echo "---- $pass 件通過 / $fail 件失敗"
[ "$fail" -eq 0 ]
