# 資料の索引と、置き場所の決まり

リポジトリのどこに何があるか。置き場所の決まりの本体は `common/layout.json` で、`common/tools/check_layout.py` が PR のたびに点検する（決まりにない場所のファイルがあると失敗する）。新しい種類の物を置くときは、先に決まりを足す。

> 注意：このリポジトリは公開されていて、GitHub Pages はリポジトリ全体を配信している。`docs/spoilers/` に分けても、誰でも読める。

## リポジトリ全体

| 場所 | 中身 |
|---|---|
| `index.html`・`hub/` | 作品選択（公開ページ）と、その元 |
| `games/<作品id>/` | 作品の公開ページ。URL を守るため動かさない。`index.html`・`bg/` は生成物 |
| `games/<作品id>/src/` | **作品ごと特化**：シナリオ（`game.json`・`ch*.json`）と背景の元の絵（`bg/`） |
| `common/` | **共通**：エンジン（`engine/`）・道具（`tools/`）・テスト（`tests/`）・JSON の形（`schemas/`）・置き場所の決まり（`layout.json`） |
| `assets/audio/` | **音**：全作品で共通の BGM・環境音・効果音と、出典（`CREDITS.md`）・使い方（`bgm.md`） |
| `docs/` | 資料（下の表） |
| `archive/` | **使わなくなったもの**（説明は `archive/README.md`） |

## docs の中

| 場所 | 中身 |
|---|---|
| `docs/spec/` | **仕様書**：テストの決まり（`testing.md`）・検証の手順（`verification.md`）。部品ごとの仕様書は `docs/spec/components/` に置く。エンジンの書き方の説明は `common/engine/README.md` |
| `docs/design/` | **設計書**：続編に向けたエンジンの新機能（`2026-12-15-engine-features-design.md`） |
| `docs/works/shiomi/` | 汐見ミステリーの資料：章ごとのできごと（`chapters.md`）・もちもの（`items.md`）・世界線（`world.md`）。ネタバレを含む |
| `docs/works/you/` | 陽の名での資料：決定シート・各作の設計案・章立て・画面の設計。ネタバレを含む |
| `docs/spoilers/shiomi/` | **ネタバレ**（真相・攻略が主）：3部作の筋（`story.md`）・各作の攻略（`<作品id>-walkthrough.md`） |
| `docs/spoilers/you/` | **ネタバレ**：各作のトリック逆算マップ（`work*-trick-map`） |
| `docs/art/` | **背景**の資料：描き方・描く物リスト・参考画像（作品ごと） |
| `docs/reports/` | 道具が書き出した報告（試遊ボットの結果など） |

## 分け方の考え方

- 作品ごと特化の物は、組み立ての道具が読むものは `games/<作品id>/src/`、人が読む資料は `docs/works/<シリーズ>/`
- ネタバレは推理ものの資料のほとんどに混ざるので、`docs/spoilers/` には「真相・トリック・攻略を書くための文書」だけを置く。ほかの作品資料は `docs/works/` に置き、表題に「ネタバレ」と書く
