SELECT 'readings' AS tbl, count(*) AS n_rows,
       left(md5(string_agg(r::text, ',' ORDER BY city, time)), 12) AS digest
FROM readings AS r
UNION ALL
SELECT 'daily_city_stats', count(*),
       left(md5(string_agg(d::text, ',' ORDER BY city, date)), 12)
FROM daily_city_stats AS d;
