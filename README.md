# mystery-games
ポートピアのように簡易な謎解きゲームをたくさん作る

## ゲーム一覧

| タイトル | フォルダ | 内容 |
|---|---|---|
| 鴎島館の論理 | [games/kamomejima](games/kamomejima/) | 『汐見ミステリー』第一作。嵐で孤立した島の洋館。閂のかかった書庫で、弁護士が死んでいた |
| 振り子の止まる夜 | [games/furiko](games/furiko/) | 『汐見ミステリー』第二作。下町の川沿いに停められた車の中で、男が冷たくなっていた |
| 冬の汐見 | [games/fuyu-shiomi](games/fuyu-shiomi/) | 『汐見ミステリー』第三作。1959年冬。品川の安宿で見つかった身元不明の男と、汐見行きの切符の半券 |
| 最後のページ | [games/epilogue](games/epilogue/) | 『汐見ミステリー』隠しエピローグ。3作すべてをクリアすると開く |
| 汐見港殺人事件 | [games/shiomi-port](games/shiomi-port/) | 番外編。港町の水産会社社長が密室の書斎で死んでいた。コマンド選択式の推理アドベンチャー |
| 署名のない記事 | [games/you-shomei](games/you-shomei/) | 新シリーズ『陽の名で』第一作。温泉町の老舗旅館で起きた、20年前の火災と、現在の死 |
| 転落の重心 | [games/you-tenraku](games/you-tenraku/) | 『陽の名で』第二作。廃止が決まったフェリー航路で起きた、船員の転落死 |
| 最後の訂正 | [games/you-teisei](games/you-teisei/) | 『陽の名で』第三作。汐見への帰還。再び疑われる男と、書き終えられなかった赤字。シリーズの設計は [docs/you](docs/works/you/) |
| 次のページ | [games/you-epilogue](games/you-epilogue/) | 『陽の名で』隠しエピローグ。3作すべてをクリアすると開く。読むだけの後日談 |

それぞれのゲームは `index.html` 1枚で動きます（ブラウザで開くだけで遊べます）。
攻略は [docs/spoilers/shiomi/](docs/spoilers/shiomi/) の `<作品id>-walkthrough.md` にあります（ネタバレ注意）。

## 遊び方

リポジトリ直下の `index.html`（シリーズ選択ページ）を開き、シリーズを選んでから遊びたい作品を選びます。クリアした作品には ⭐️ が付きます。各シリーズの三部作をすべてクリアすると、そのシリーズの隠しエピローグが開きます。

## 開発

エンジンとシナリオの書き方は [common/engine/README.md](common/engine/README.md) にあります。

```sh
python3 common/tools/build.py shiomi-port   # games/shiomi-port/src から index.html を組み立てる
python3 common/tools/build_hub.py          # hub/hub.json から作品選択ページ（index.html）を組み立てる
python3 common/tools/build.py common/tests/fixtures/mini && python3 common/tests/run.py   # 動作テスト（Playwright）
```

章を作ったときの検証（詰み・バグ・矛盾）は [docs/spec/verification.md](docs/spec/verification.md) の手順で行います。

```sh
python3 common/tools/verify.py kamomejima   # 詰み・エラー・行き止まりの文
```

各作品のどの章で何が起きるかは [docs/works/shiomi/chapters.md](docs/works/shiomi/chapters.md) にまとめてあります（ネタバレ全開）。

`games/<id>/index.html` は組み立てた結果なので、直接編集せず `src/` を直してください。

## 遊ぶ

https://amane-pipippi0630.github.io/mystery-games/

