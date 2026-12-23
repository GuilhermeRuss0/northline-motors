
import sqlite3
from pathlib import Path
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

BASE = Path(__file__).parent
DB_PATH = BASE / "dealership.db"


# -------------------------
# DATABASE CONNECTION
# -------------------------

def connect(path=DB_PATH):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")

    schema = BASE / "schema.sql"
    db.executescript(schema.read_text(encoding="utf-8"))

    return db


# -------------------------
# INPUT VALIDATION
# -------------------------

def read_price():
    while True:
        try:
            raw = input("Price (e.g. 150000.00): ").strip()
            value = Decimal(raw.replace(",", "."))

            if not value.is_finite() or value <= 0:
                print("Price must be a positive number.")
                continue

            cents = (value * 100).quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP
            )

            if cents <= 0:
                print("Price must be at least 0.01.")
                continue

            return int(cents)

        except InvalidOperation:
            print("Invalid price. Try again.")


def read_integer(prompt, minimum=None, maximum=None):
    while True:
        try:
            value = int(input(prompt))

            if minimum is not None and value < minimum:
                print(f"Minimum value: {minimum}")
                continue

            if maximum is not None and value > maximum:
                print(f"Maximum value: {maximum}")
                continue

            return value

        except ValueError:
            print("Please enter a valid integer.")


# -------------------------
# DISPLAY
# -------------------------

def show(cursor):
    rows = cursor.fetchall()

    if not rows:
        print("No records found.")
        return

    columns = [column[0] for column in cursor.description]
    print(" | ".join(columns))

    for row in rows:
        print(" | ".join(str(value) for value in row))


def format_money(cents):
    return f"R$ {cents / 100:,.2f}"


# -------------------------
# CAR MANAGEMENT
# -------------------------

def add_car(db):
    model = input("Model: ").strip()

    if not model:
        print("Model cannot be empty.")
        return

    year = read_integer("Year: ", 1950, 2100)
    price = read_price()

    with db:
        db.execute(
            """
            INSERT INTO cars (model, year, price)
            VALUES (?, ?, ?)
            """,
            (model, year, price)
        )

    print("Car added successfully.")


def list_available(db):
    cursor = db.execute(
        """
        SELECT c.id, c.model, c.year, c.price
        FROM cars c
        LEFT JOIN sales s ON s.car_id = c.id
        WHERE s.id IS NULL
        ORDER BY c.price
        """
    )

    rows = cursor.fetchall()

    if not rows:
        print("No available cars.")
        return

    print("ID | Model | Year | Price")

    for car_id, model, year, price in rows:
        print(
            f"{car_id} | {model} | {year} | "
            f"{format_money(price)}"
        )


def update_car(db):
    car_id = read_integer("Car ID: ", 1)

    car = db.execute(
        "SELECT id FROM cars WHERE id = ?",
        (car_id,)
    ).fetchone()

    if not car:
        print("Car not found.")
        return

    model = input("New model: ").strip()

    if not model:
        print("Model cannot be empty.")
        return

    year = read_integer("New year: ", 1950, 2100)
    price = read_price()

    with db:
        db.execute(
            """
            UPDATE cars
            SET model = ?, year = ?, price = ?
            WHERE id = ?
            """,
            (model, year, price, car_id)
        )

    print("Car updated.")


# -------------------------
# CUSTOMER MANAGEMENT
# -------------------------

def add_customer(db):
    name = input("Name: ").strip()
    email = input("Email: ").strip().lower()

    if not name or not email:
        print("Name and email are required.")
        return

    if "@" not in email or "." not in email.split("@")[-1]:
        print("Invalid email address.")
        return

    with db:
        db.execute(
            """
            INSERT INTO customers (name, email)
            VALUES (?, ?)
            """,
            (name, email)
        )

    print("Customer added successfully.")


def list_customers(db):
    show(
        db.execute(
            """
            SELECT id, name, email
            FROM customers
            ORDER BY name
            """
        )
    )


# -------------------------
# SALES MANAGEMENT
# -------------------------

def sell_car(db):
    car_id = read_integer("Car ID: ", 1)
    customer_id = read_integer("Customer ID: ", 1)

    with db:
        db.execute(
            """
            INSERT INTO sales (car_id, customer_id)
            VALUES (?, ?)
            """,
            (car_id, customer_id)
        )

    print("Sale recorded successfully.")


def sales_report(db):
    print("\n--- SALES HISTORY ---")

    cursor = db.execute(
        """
        SELECT
            s.id AS sale_id,
            s.sold_at AS date,
            c.model,
            cu.name AS customer,
            c.price
        FROM sales s
        JOIN cars c ON c.id = s.car_id
        JOIN customers cu ON cu.id = s.customer_id
        ORDER BY s.sold_at DESC
        """
    )

    rows = cursor.fetchall()

    if not rows:
        print("No sales recorded.")
    else:
        print("ID | Date | Model | Customer | Price")

        for sale_id, date, model, customer, price in rows:
            print(
                f"{sale_id} | {date} | {model} | "
                f"{customer} | {format_money(price)}"
            )

    print("\n--- FINANCIAL SUMMARY ---")

    result = db.execute(
        """
        SELECT
            COUNT(*) AS cars_sold,
            COALESCE(SUM(c.price), 0) AS revenue
        FROM sales s
        JOIN cars c ON c.id = s.car_id
        """
    ).fetchone()

    print(f"Cars sold: {result[0]}")
    print(f"Total revenue: {format_money(result[1])}")


# -------------------------
# MENU
# -------------------------

MENU = {
    "1": ("Add car", add_car),
    "2": ("Add customer", add_customer),
    "3": ("Available cars", list_available),
    "4": ("Customers", list_customers),
    "5": ("Sell car", sell_car),
    "6": ("Sales report", sales_report),
    "7": ("Update car", update_car),
}


def main():
    db = connect()

    try:
        while True:
            print("\n===== DEALERSHIP MANAGER =====")

            for key, (label, _) in MENU.items():
                print(f"{key}. {label}")

            choice = input("0. Exit\n> ").strip()

            if choice == "0":
                print("Closing application...")
                break

            if choice not in MENU:
                print("Invalid option.")
                continue

            try:
                MENU[choice][1](db)

            except sqlite3.IntegrityError as error:
                print(f"Database rejected the operation: {error}")

            except sqlite3.Error as error:
                print(f"Database error: {error}")

            except (ValueError, OverflowError):
                print("Invalid input.")

    finally:
        db.close()


if __name__ == "__main__":
    main()
