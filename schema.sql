CREATE TABLE IF NOT EXISTS cars (
    id     INTEGER PRIMARY KEY,
    model  TEXT    NOT NULL,
    year   INTEGER NOT NULL CHECK (year BETWEEN 1950 AND 2100),
    price  REAL    NOT NULL CHECK (price > 0)
);

CREATE TABLE IF NOT EXISTS customers (
    id     INTEGER PRIMARY KEY,
    name   TEXT NOT NULL,
    email  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS sales (
    id          INTEGER PRIMARY KEY,
    car_id      INTEGER NOT NULL UNIQUE REFERENCES cars(id),
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    sold_at     TEXT    NOT NULL DEFAULT CURRENT_DATE
);
