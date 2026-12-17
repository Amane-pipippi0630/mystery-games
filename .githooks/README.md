# .githooks

APIキー・トークン・秘密鍵をコミットさせないための Git フック。

## 有効にする（クローンごとに1回）

```sh
git config core.hooksPath .githooks
```

Windows（Git for Windows）でも、そのまま動く。確かめるには `git config core.hooksPath` が `.githooks` と出ればよい。

## pre-commit がすること

- 今回コミットに**追加される行**に、キーらしい文字列があれば止める
  （Google `AIza…`、Anthropic `sk-ant-…`、OpenAI `sk-…`、GitHub `ghp_…`／`github_pat_…`、AWS `AKIA…`、Slack `xox…-`、`PRIVATE KEY`）
- `.env`（`.env.example` などは除く）・`*.pem`・`*.p12`・`*.pfx`・`id_rsa` などのファイルを止める
- 止めたときは、ファイル名とキーの先頭6文字だけを表示する（値は表示しない）

## 同じ検査を使う所

- キーの型は `secret-patterns` に1か所でまとめている。型を足すときはここだけ直す
- 同じ型を、Claude Code のフック（`.claude/hooks/secret-guard.sh`、ファイルに書く前）と CI（PR に追加された行）でも使う
- CI では `SECRET_SCAN_BASE=<比べる元のコミット> sh .githooks/pre-commit` で、PR 全体の追加行を見る
- テスト: `sh tests/secret_scan.sh`

## 注意

- 前からある行は検査しない。開発用のダミー（`appsettings.Development.json` や `.env.example` の `dev-only…`）は対象外
- 誤検知の行は、行のどこかに `secret-scan:allow` と書けば通る。本物のキーには使わない
- `git commit --no-verify` を使うと検査を飛ばせてしまう。使わないこと
- キーは環境変数（例：`GEMINI_API_KEY`）から読む。一度でも push したキーは、発行元で無効にして作り直す
