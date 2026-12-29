# 全表の取得と更新

```bash
git clone https://github.com/queria-io/dataset-shared.git shared
uv sync
uv run python -m unittest discover -s ci
uv run python -m ci.build   # 新しい作業ディレクトリで実データの標本を検証
uv run python main.py       # ローカルの全件取得。2 回目から差分
```

通常のローカル実行は公開せず、結果を `target/statcan.duckdb` に保存します。初回は数時間以上かかります。全表の保存と最大の表の展開、DB の作業領域に十分な空きがある環境で実行してください。データと `target/` は実行間で保持し、同じ場所で並列実行しないでください。

- [WDS の一覧](https://www150.statcan.gc.ca/t1/wds/rest/getAllCubesListLite) の全 ID が対象です。2026 年 12 月 29 日時点で現行 5,083 表、アーカイブ 3,193 表です。件数は固定しません。
- 前の版の `time_series.tables.released_at` より `releaseTime` が新しい表と未収録の表を交互に取得します。一覧から消えた ID は自動削除しません。同じ公表日時のまま配布元が差し替えたファイルは検出できません。
- ZIP は 2 秒以上空けて順番に取得し、展開した CSV と ZIP は表ごとに片付けます。1 回の dbt build は最大 200 表で、観測値の中間 Parquet が計 512 MiB に達した場合もその表で区切ります。
- 改定時は対象表の行を 5 モデルで丸ごと入れ替えます。消えた系列、値、注記も反映します。未変更の表には触れません。ローカルで dbt が中断した場合は入力を残し、同じコマンドでその単位から再実行します。
- Apply は前の版の作業カタログを読み、1 回につき 1 バッチだけビルドします。毎日の実行または手動実行で続きが進みます。初回の移行中は収録済みの表から順に利用できます。ログの `WDS: ... remaining` で残数を確認できます。失敗した回の版は公開しません。
- CI の `ci/tables.txt` は既存の 35 表と追加の 8 表を含む検証対象です。CI では検証用 DB の公表日時を一つ戻して再取得と注記の削除を確認します。
