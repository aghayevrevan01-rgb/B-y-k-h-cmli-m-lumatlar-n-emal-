-- 1. Şəhərlər üzrə sifariş sayı, ümumi dövriyyə və orta çatdırılma müddəti
SELECT
    Cities.city_name,
    COUNT(*) AS sifaris_sayi,
    ROUND(SUM(Orders.order_amount), 2) AS umumi_dovriyye,
    ROUND(AVG(Orders.delivery_min), 1) AS orta_deqiqe
FROM Orders
JOIN Cities ON Orders.city_id = Cities.city_id
GROUP BY Cities.city_name
ORDER BY umumi_dovriyye DESC;

-- 2. Xidmət növləri üzrə gəlir, orta sifariş məbləği və orta reytinq
SELECT
    Services.service_name,
    COUNT(*) AS sifaris_sayi,
    ROUND(SUM(Orders.order_amount), 2) AS umumi_gelir,
    ROUND(AVG(Orders.order_amount), 2) AS orta_mebleg,
    ROUND(AVG(Orders.rating), 2) AS orta_reytinq
FROM Orders
JOIN Services ON Orders.service_id = Services.service_id
GROUP BY Services.service_name
ORDER BY umumi_gelir DESC;

-- 3. Ümumi dövriyyəsi 250 000 AZN-dən yüksək olan şəhər və xidmət cütlükləri (HAVING)
SELECT
    Cities.city_name,
    Services.service_name,
    COUNT(*) AS sifaris_sayi,
    ROUND(SUM(Orders.order_amount), 2) AS umumi_gelir
FROM Orders
JOIN Cities ON Orders.city_id = Cities.city_id
JOIN Services ON Orders.service_id = Services.service_id
GROUP BY Cities.city_name, Services.service_name
HAVING SUM(Orders.order_amount) > 250000
ORDER BY umumi_gelir DESC
LIMIT 10;

-- 4. CSV, chunksize və Parquet performans nəticələrinin müqayisəsi
SELECT
    method_name,
    row_count,
    file_size_mb,
    read_time_sec,
    peak_memory_mb
FROM PerformanceMetrics
ORDER BY read_time_sec ASC;
