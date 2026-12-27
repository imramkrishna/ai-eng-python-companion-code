-- Pipeline health at a glance: one row per local day of runs, latest first.
SELECT (started_at AT TIME ZONE 'Asia/Kathmandu')::date    AS day,
       count(*)                                            AS runs,
       count(*) FILTER (WHERE status = 'success')          AS ok,
       count(*) FILTER (WHERE status = 'failed')           AS failed,
       round(percentile_cont(0.95) WITHIN GROUP
             (ORDER BY duration_s)::numeric, 2)            AS p95_s,
       (max(finished_at) FILTER (WHERE status = 'success')
            AT TIME ZONE 'Asia/Kathmandu')::time(0)        AS last_ok
FROM pipeline_runs
WHERE started_at > now() - interval '7 days'
GROUP BY 1
ORDER BY 1 DESC;
