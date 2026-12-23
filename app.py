"""Dealership manager: a command-line app using Python and SQLite."""
import sqlite3
from pathlib import Path

BASE = Path(__file__).parent


def connect(path=BASE / "dealership.db"):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript((BASE / "schema.sql").read_text(encoding="utf-8"))
    return db


def show(cursor):
    rows = cursor.fetchall()
    if not rows:
        print("No records found.")
        return
    print(" | ".join(column[0] for column in cursor.description))
    for row in rows:
        print(" | ".join(str(value) for value in row))


def add_car(db):
    values = (input("Model: ").strip() or None, int(input("Year: ")), float(input("Price: ")))
    with db:
        db.execute("INSERT INTO cars (model, year, price) VALUES (?, ?, ?)", values)
    print("Car added.")


def add_customer(db):
    values = (input("Name: ").strip() or None, input("Email: ").strip().lower() or None)
    with db:
        db.execute("INSERT INTO customers (name, email) VALUES (?, ?)", values)
    print("Customer added.")


def list_available(db):
    show(db.execute("""
        SELECT c.id, c.model, c.year, c.price
        FROM cars c LEFT JOIN sales s ON s.car_id = c.id
        WHERE s.id IS NULL ORDER BY c.price"""))


def list_customers(db):
    show(db.execute("SELECT id, name, email FROM customers ORDER BY name"))


def sell_car(db):
    values = (int(input("Car id: ")), int(input("Customer id: ")))
    with db:
        db.execute("INSERT INTO sales (car_id, customer_id) VALUES (?, ?)", values)
    print("Sale recorded.")


def sales_report(db):
    show(db.execute("""
        SELECT s.sold_at AS date, c.model, cu.name AS customer, c.price
        FROM sales s
        JOIN cars c ON c.id = s.car_id
        JOIN customers cu ON cu.id = s.customer_id
        ORDER BY s.sold_at DESC"""))
    show(db.execute("""
        SELECT COUNT(*) AS cars_sold, COALESCE(SUM(c.price), 0) AS revenue
        FROM sales s JOIN cars c ON c.id = s.car_id"""))


MENU = {
    "1": ("Add car", add_car),
    "2": ("Add customer", add_customer),
    "3": ("Available cars", list_available),
    "4": ("Customers", list_customers),
    "5": ("Sell car", sell_car),
    "6": ("Sales report", sales_report),
}


def main():
    db = connect()
    while True:
        print()
        for key, (label, _) in MENU.items():
            print(f"{key}. {label}")
        choice = input("0. Exit\n> ").strip()
        if choice == "0":
            break
        if choice not in MENU:
            print("Invalid option.")
            continue
        try:
            MENU[choice][1](db)
        except (ValueError, OverflowError):
            print("Invalid number.")
        except sqlite3.IntegrityError as error:
            print(f"Rejected by the database: {error}")
    db.close()


if __name__ == "__main__":
    main()
