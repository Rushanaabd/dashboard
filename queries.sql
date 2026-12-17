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
