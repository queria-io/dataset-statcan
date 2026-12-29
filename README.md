# カナダ統計局の人口・雇用・物価・GDP 統計

カナダ統計局（Statistics Canada）が公表する統計のうち、2021 年国勢調査の地域別の値と境界、主要な 35 の統計表の約 78 万系列です。月・四半期・年の値を、全国・州・都市圏・市町村などの地域ごとに持ちます。

| テーブル | 内容 |
| --- | --- |
| `census.profile_by_area` | 2021 年国勢調査の小地域・調査区・市町村ごとの人口、世帯、住宅、所得、陸地面積、境界 |
| `time_series.observations` | 系列×時期の値 |
| `time_series.series` | 系列の一覧（題名、地域、単位） |
| `time_series.series_dimensions` | 系列ごとの分類（性別、年齢、産業、品目など） |
| `time_series.tables` | 統計表の一覧 |
| `time_series.notes` | 統計表の注記 |

## 2021 年国勢調査

トロントの小地域（dissemination area）、調査区（census tract）、市町村相当（census subdivision）の各 1 地域を取得します。

```sql
SELECT area_level, area_code, area_name, province_name_en, province_name_fr,
       population, population_under_15, population_15_64, population_65_over,
       households, private_dwellings, owner_households, renter_households,
       median_household_income_cad, quality_flag, value_symbols, land_area_km2, geometry
FROM statcan.census.profile_by_area
WHERE year = 2021 AND area_code IN ('35200002', '5350378.28', '3520005')
ORDER BY area_level;
```

- 集計するときは `area_level` を 1 つ選びます。調査区は主に都市圏にあり、全国を覆いません。
- 一般世帯数は、ふだん住む人がいる住宅数です。人口・住宅数・所得は全数、持ち家・借家の世帯数は 25% 標本です。年齢別人口は無作為に丸められます。年齢 3 区分の合計と総人口の差が 15 人を超える小地域が 6 件あり、すべて一般世帯数が 0 です。たとえば 47150258 は総人口 707 人、各年齢区分は原表でいずれも 0 人です。比率を計算するときは年齢別人口の合計を確認してください。
- 数値の 0 は公表された 0 です。秘匿や欠測は NULL です。`value_symbols` の各列名に付く記号（x は秘匿）、`quality_flag`、`is_incompletely_enumerated` を確認してください。
- 境界は原則として水面を除く地図用の形です。一部の形は簡略化しています。密度には公表された陸地面積を使えます。地図用の境界がない陸地面積 0 の 4 小地域だけ、水面を含む境界（`boundary_type` が `digital`）を使います。
- 出典は [Census Profile](https://www150.statcan.gc.ca/n1/en/catalogue/98-401-X)、[Geographic Attribute File](https://www150.statcan.gc.ca/n1/pub/92-151-g/92-151-g2021001-eng.htm)、[Cartographic Boundary Files](https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Cartographic_boundary_files/MapServer) と [Digital Boundary Files](https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Digital_boundary_files/MapServer) です。[Statistics Canada Open Licence](https://www.statcan.gc.ca/en/terms-conditions/open-licence) と境界の [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada) に従ってください。個人・事業者・団体を特定する目的でほかのデータと結合できません。

Adapted from Statistics Canada, Census Profile and Geographic Attribute File, 2021 Census, May 11, 2021. This does not constitute an endorsement by Statistics Canada of this product. Contains information licensed under the Open Government Licence – Canada.

公開せず国勢調査の表だけを作り直すには、共通スクリプトを `shared/` に配置して `scripts/build.sh --check-census` を実行します。ZIP と地域ごとの境界ファイルを `data/census/` に保存し、次回は保存済みのファイルから表を作り直します。結果は `target/statcan.duckdb` の `census.profile_by_area` です。

## 時系列の統計表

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
