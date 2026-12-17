-- Böyük həcmli çatdırılma verilənlər bazasının strukturu (SQLite)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Cities (
    city_id INTEGER PRIMARY KEY,
    city_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Services (
    service_id INTEGER PRIMARY KEY,
    service_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Orders (
    order_id INTEGER PRIMARY KEY,
    order_date TEXT NOT NULL,
    order_month TEXT NOT NULL,
    city_id INTEGER NOT NULL,
    service_id INTEGER NOT NULL,
    distance_km REAL NOT NULL,
    delivery_min REAL NOT NULL,
    order_amount REAL NOT NULL,
    rating REAL NOT NULL,
    FOREIGN KEY (city_id) REFERENCES Cities(city_id),
    FOREIGN KEY (service_id) REFERENCES Services(service_id)
);

CREATE TABLE IF NOT EXISTS PerformanceMetrics (
    metric_id INTEGER PRIMARY KEY,
    method_name TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    file_size_mb REAL NOT NULL,
    read_time_sec REAL NOT NULL,
    peak_memory_mb REAL NOT NULL
);
