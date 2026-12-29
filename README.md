# カナダ統計局の人口・雇用・物価・GDP 統計

カナダ統計局（Statistics Canada）の Web Data Service で配布される現行・アーカイブの統計表を順次収録します。収録済みの表と公表日時は `time_series.tables` で確認できます。

| テーブル | 内容 |
| --- | --- |
| `time_series.observations` | 系列×時期の値 |
| `time_series.series` | 系列の一覧（題名、地域、単位） |
| `time_series.series_dimensions` | 系列ごとの分類（性別、年齢、産業、品目など） |
| `time_series.tables` | 統計表の一覧 |
| `time_series.notes` | 統計表の注記 |

主な統計表の例

| 分野 | 統計表 |
| --- | --- |
| 人口 | `17100005`（州、年齢別）、`17100009`（四半期）、`17100148`（都市圏）、`17100152`（国勢調査区）、`17100155`（市町村）、`17100057`（将来推計）、`17100014`（国際人口移動）、`17100121`（非永住者） |
| 健康 | `13100418`（出生率）、`13100837`（平均寿命）、`13100394`（死因） |
| 雇用 | `14100287`（失業率など、月）、`14100462`（経済地域別）、`14100064`（産業別の賃金）、`14100432`（求人） |
| 物価・住宅 | `18100004`（消費者物価指数）、`18100245`（品目別の小売価格）、`18100205`（新築住宅価格指数）、`46100092`（家賃） |
| GDP | `36100104`（支出側、四半期）、`36100222`（支出側、州）、`36100434`（産業別、月）、`36100711`（産業別、州） |
| 所得 | `11100190`・`11100239`（世帯と個人の所得）、`11100135`（低所得）、`11100134`（ジニ係数） |
| 産業・貿易 | `12100011`（貿易）、`20100056`（小売）、`16100048`（製造業）、`24100050`（訪問者）、`25100015`（発電量） |
| 犯罪・教育 | `35100177`（罪種別の件数）、`35100026`（犯罪の重大さの指数）、`37100130`（学歴） |

## 出典と利用条件

- 出典: Statistics Canada。各行の `source_url` が統計表のページです
- ライセンス: [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/terms-conditions/open-licence)。利用するときは次の文を示してください: Adapted from Statistics Canada, 統計表の題名, 基準日（reference date）. This does not constitute an endorsement by Statistics Canada of this product.
- 統計表ごとに違うファイルの形を 1 つにそろえています。値は変えていません

## 使い方

消費者物価指数（総合）の前年同月比（%）:

```sql
SELECT a.period_start, round(100 * (a.value / b.value - 1), 1) AS change
FROM statcan.time_series.observations a
JOIN statcan.time_series.observations b
  ON b.series_id = a.series_id AND b.period_start = a.period_start - INTERVAL 1 YEAR
WHERE a.series_id = 'v41690973' AND b.series_id = 'v41690973'
ORDER BY a.period_start;
```

州ごとの最新の失業率（季節調整済み）:

```sql
SELECT s.area_name, o.period_start, o.value
FROM statcan.time_series.series s
JOIN statcan.time_series.observations o USING (table_id, series_id)
WHERE s.table_id = '14100287'
  AND s.title = 'Unemployment rate, Total - Gender, 15 years and over, Estimate, Seasonally adjusted'
QUALIFY o.period_start = max(o.period_start) OVER ()
ORDER BY o.value DESC;
```

人口の多い市町村:

```sql
SELECT s.area_code, s.area_name, o.value AS population
FROM statcan.time_series.series s
JOIN statcan.time_series.observations o USING (table_id, series_id)
WHERE s.table_id = '17100155' AND length(s.area_code) = 7
QUALIFY o.period_start = max(o.period_start) OVER ()
ORDER BY population DESC
LIMIT 10;
```

## ライセンス

このリポジトリのコードのライセンスは [MIT](LICENSE.md) です。データには適用されません。データの利用条件は、出典の説明を確認してください。
