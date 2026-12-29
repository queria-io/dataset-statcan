-- 表の値が、カナダ統計局の公表値と一致することを検証する。結果が0行ならテスト成功。
-- 入れるのは、公表後に改定されない系列（季節調整をしていない消費者物価指数など）の、月を固定した値だけ。
--
-- 1 行が 1 つの公表値。source_url はその値が載っているページ、expected は公表値、
-- actual は表から同じ条件で読んだ値。値が違う行と、表に行が無い (actual が NULL) 行を返す。
-- 公表値を足すときは、公表元で値を確かめてから行を足す。

WITH published (label, source_url, expected, actual) AS (
    VALUES
    (
        '消費者物価指数 総合 2024年12月（2002=100、v41690973）',
        'https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000401',
        161.2,
        (SELECT value FROM {{ ref('observations') }}
            WHERE table_id = '18100004' AND series_id = 'v41690973' AND reference_period = '2024-12')
    )
)

SELECT label, source_url, expected, actual
FROM published
WHERE actual IS DISTINCT FROM expected
