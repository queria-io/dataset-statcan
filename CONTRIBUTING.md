# ビルドと更新

データセットの概要は [README.md](README.md) にあります。ここにはこのリポジトリでデータセットをビルド・更新する手順を書きます。

```bash
git clone https://github.com/queria-io/dataset-shared.git shared  # 更新は git -C shared pull
uv sync
uv run python -c "import main; main.fetch()"
uv run dbt build --profiles-dir ci   # 公開しないビルド
scripts/build.sh                     # ビルドして Queria に公開する
```

取得する ZIP は合わせて約 400 MB です。毎週、すべての統計表を取り直します。

統計表を足すときは、`pipelines/statcan.py` の `TABLES` に 8 桁の ID を足し、README.md と `datapackage.json` の説明も直します。周期が `stg_tables.sql` に無い統計表では、`tests/tables_are_complete.sql` が失敗します。
