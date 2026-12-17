-- Team B, команда 28. Метрики дашборда team28_taxi_dashboard.
-- Выполняем в idp. Общий источник данных public.taxi_small.

-- 1. Число поездок.
SELECT COUNT(*) AS total_trips
FROM public.taxi_small;

-- 2. Выручка в долларах.
SELECT SUM(amount_cents) / 100.0 AS total_revenue
FROM public.taxi_small;

-- 3. Средняя дистанция.
SELECT AVG(trip_distance) AS avg_distance
FROM public.taxi_small;

-- 4. Динамика поездок по часам за январь 2024 года.
SELECT date_trunc('hour', pickup_at) AS trip_hour,
       COUNT(*) AS trips
FROM public.taxi_small
WHERE pickup_day >= DATE '2024-01-01'
  AND pickup_day < DATE '2024-02-01'
GROUP BY 1
ORDER BY 1;

-- 5. Топ-10 зон по числу поездок.
SELECT pickup_zone_id, COUNT(*) AS trips
FROM public.taxi_small
GROUP BY pickup_zone_id
ORDER BY trips DESC, pickup_zone_id
LIMIT 10;

-- 6. Распределение по числу пассажиров.
SELECT passenger_count, COUNT(*) AS trips
FROM public.taxi_small
GROUP BY passenger_count
ORDER BY trips DESC, passenger_count
LIMIT 100;

-- 7. Проверка подключения и ключей дистрибуции.
SELECT current_user, current_database();

\d+ public.taxi_small
\d+ team28.team28_taxi
\d+ team28.team28_daily

-- 8. Распределение строк между сегментами.
SELECT 'public.taxi_small' AS source, gp_segment_id, COUNT(*) AS rows
FROM public.taxi_small
GROUP BY gp_segment_id
UNION ALL
SELECT 'team28.team28_taxi', gp_segment_id, COUNT(*)
FROM team28.team28_taxi
GROUP BY gp_segment_id
ORDER BY 1, 2;

-- 9. Число строк в таблицах нашей команды.
SELECT COUNT(*) AS taxi_rows FROM team28.team28_taxi;
SELECT COUNT(*) AS daily_rows, SUM(trip_count) AS total_trips
FROM team28.team28_daily;

-- 10. Размеры исходного файла (на учебном сервере) и таблиц в БД.
\! stat -c '%n %s bytes' /srv/gpfdist/taxi_small.csv

SELECT sotdschemaname, sotdtablename,
       pg_size_pretty(sotdsize) AS size
FROM gp_toolkit.gp_size_of_table_disk
WHERE sotdschemaname = 'team28'
   OR (sotdschemaname = 'public'
       AND sotdtablename = 'taxi_small')
ORDER BY 1, 2;

-- 11. Результаты дневной витрины.
SELECT * FROM team28.team28_daily
ORDER BY pickup_day;
