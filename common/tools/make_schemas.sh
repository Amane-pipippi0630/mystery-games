#!/bin/sh
# シナリオの JSON Schema（common/schemas/*.schema.json）を、型の元 common/engine/src/types.d.ts から作り直す。
# 型を変えたら実行する。要るもの：npm install -g ts-json-schema-generator
set -e
cd "$(dirname "$0")/.."
for t in Game:game Chapter:chapter Hub:hub; do
  ts-json-schema-generator -p common/engine/schema-entry.ts -t "${t%%:*}" --no-type-check -o "common/schemas/${t##*:}.schema.json"
done
echo "common/schemas/ を作り直しました"
