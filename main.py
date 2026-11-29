
# ============================================================
# MARKETING AND SALES MANAGEMENT SYSTEM
# Class XII Computer Science Project (2026-2027)
# Python + MySQL Console Application
# ============================================================

import mysql.connector
from mysql.connector import Error
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date, datetime

# ---------------- DATABASE CONFIGURATION ----------------

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "YOUR_MYSQL_PASSWORD",
    "database": "salesdb"
}

CENT = Decimal("0.01")


# ---------------- COMMON FUNCTIONS ----------------

def money(value):
    return Decimal(str(value)).quantize(
        CENT, rounding=ROUND_HALF_UP
    )


def connect_db():
    return mysql.connector.connect(**DB_CONFIG)


def ask_int(prompt, minimum=1):
    while True:
        try:
            value = int(input(prompt).strip())

            if value < minimum:
                print("Enter a value of at least", minimum)
            else:
                return value

        except ValueError:
            print("Please enter a whole number.")


def ask_text(prompt):
    while True:
        value = input(prompt).strip()

        if value:
            return value

        print("This field cannot be empty.")


def ask_money(prompt, allow_zero=False):
    while True:
        try:
            value = money(input(prompt).strip())

            if value < 0 or (value == 0 and not allow_zero):
                print("Enter a valid positive amount.")
            else:
                return value

        except (InvalidOperation, ValueError):
            print("Enter a valid amount, e.g. 99.50.")


# ---------------- PRODUCT MANAGEMENT ----------------

def add_product(cur, con):
    try:
        name = ask_text("Product name: ")
        category = ask_text("Category: ")
        price = ask_money("Unit price (Rs.): ")
        stock = ask_int("Opening stock (0 or more): ", 0)

        cur.execute(
            """
            INSERT INTO products(name, category, price, stock)
            VALUES (%s, %s, %s, %s)
            """,
            (name, category, price, stock)
        )

        con.commit()
        print("Product added. Product ID:", cur.lastrowid)

    except Error as exc:
        con.rollback()
        print("Could not add product:", exc)


def list_products(cur):
    cur.execute(
        """
        SELECT product_id, name, category, price, stock
        FROM products
        ORDER BY product_id
        """
    )

    rows = cur.fetchall()

    if not rows:
        print("No products found.")
        return

    print("\n--------------- PRODUCT LIST ---------------")

    for pid, name, category, price, stock in rows:
        print(
            f"{pid:>4} | {name[:22]:22} | "
            f"{category[:14]:14} | Rs.{price:>9} | Stock: {stock}"
        )


def search_product(cur):
    term = ask_text("Enter product name/category to search: ")

    cur.execute(
        """
        SELECT product_id, name, category, price, stock
        FROM products
        WHERE name LIKE %s OR category LIKE %s
        ORDER BY name
        """,
        (f"%{term}%", f"%{term}%")
    )

    rows = cur.fetchall()

    if not rows:
        print("No matching product found.")
        return

    for row in rows:
        print(row)


def update_product(cur, con):
    list_products(cur)

    pid = ask_int("Product ID to update: ")

    cur.execute(
        "SELECT product_id FROM products WHERE product_id = %s",
        (pid,)
    )

    if not cur.fetchone():
        print("Product not found.")
        return

    name = ask_text("New product name: ")
    category = ask_text("New category: ")
    price = ask_money("New unit price (Rs.): ")
    stock = ask_int("Set stock quantity (0 or more): ", 0)

    try:
        cur.execute(
            """
            UPDATE products
            SET name = %s, category = %s, price = %s, stock = %s
            WHERE product_id = %s
            """,
            (name, category, price, stock, pid)
        )

        con.commit()
        print("Product updated successfully.")

    except Error as exc:
        con.rollback()
        print("Update failed:", exc)


def delete_product(cur, con):
    list_products(cur)

    pid = ask_int("Product ID to delete: ")

    cur.execute(
        "SELECT product_id FROM products WHERE product_id = %s",
        (pid,)
    )

    if not cur.fetchone():
        print("Product not found.")
        return

    cur.execute(
        "SELECT COUNT(*) FROM sale_details WHERE product_id = %s",
        (pid,)
    )

    if cur.fetchone()[0]:
        print(
            "Cannot delete: product appears in sales history. "
            "Set stock to 0 instead."
        )
        return

    confirm = input("Type YES to confirm deletion: ").strip()

    if confirm == "YES":
        try:
            cur.execute(
                "DELETE FROM products WHERE product_id = %s",
                (pid,)
            )

            con.commit()
            print("Product deleted.")

        except Error as exc:
            con.rollback()
            print("Delete failed:", exc)

    else:
        print("Deletion cancelled.")


# ---------------- CUSTOMER MANAGEMENT ----------------

def register_customer(cur, con):
    try:
        name = ask_text("Customer name: ")
        phone = ask_text("Phone/contact: ")
        email = input("Email (optional): ").strip() or None

        cur.execute(
            """
            INSERT INTO customers(name, phone, email)
            VALUES (%s, %s, %s)
            """,
            (name, phone, email)
        )

        con.commit()
        print("Customer registered. Customer ID:", cur.lastrowid)

    except Error as exc:
        con.rollback()
        print("Could not register customer:", exc)


def search_customer(cur):
    term = ask_text("Enter customer name/phone to search: ")

    cur.execute(
        """
        SELECT customer_id, name, phone, email
        FROM customers
        WHERE name LIKE %s OR phone LIKE %s
        ORDER BY name
        """,
        (f"%{term}%", f"%{term}%")
    )

    rows = cur.fetchall()

    if not rows:
        print("No matching customer found.")
        return

    for row in rows:
        print(row)


# ---------------- MARKETING CAMPAIGNS ----------------

def choose_campaign(cur):
    today = date.today()

    cur.execute(
        """
        SELECT campaign_id, campaign_name, discount_percent,
               start_date, end_date
        FROM marketing_campaigns
        WHERE active = 1
        AND start_date <= %s
        AND end_date >= %s
        ORDER BY discount_percent DESC
        """,
        (today, today)
    )

    rows = cur.fetchall()

    if not rows:
        print("No active campaigns today.")
        return None

    print("\nActive campaigns:")

    for cid, name, pct, start, end in rows:
        print(
            f"{cid}: {name} - {pct}% "
            f"(Valid: {start} to {end})"
        )

    raw = input("Campaign ID (blank for no campaign): ").strip()

    if not raw:
        return None

    try:
        cid = int(raw)
    except ValueError:
        print("Invalid campaign ID. No campaign applied.")
        return None

    for row in rows:
        if row[0] == cid:
            return row

    print("Campaign not active/valid. No campaign applied.")
    return None


def add_campaign(cur, con):
    try:
        name = ask_text("Campaign name: ")

        pct = ask_money(
            "Discount percentage (0 to 100): ",
            allow_zero=True
        )

        if pct > 100:
            print("Discount cannot exceed 100%.")
            return

        start = date.fromisoformat(
            ask_text("Start date (YYYY-MM-DD): ")
        )

        end = date.fromisoformat(
            ask_text("End date (YYYY-MM-DD): ")
        )

        if end < start:
            print("End date cannot be before start date.")
            return

        cur.execute(
            """
            INSERT INTO marketing_campaigns
            (campaign_name, discount_percent, start_date, end_date, active)
            VALUES (%s, %s, %s, %s, 1)
            """,
            (name, pct, start, end)
        )

        con.commit()
        print("Campaign created successfully.")

    except (ValueError, InvalidOperation):
        print("Invalid date or percentage.")

    except Error as exc:
        con.rollback()
        print("Could not create campaign:", exc)


def list_campaigns(cur):
    cur.execute(
        """
        SELECT campaign_id, campaign_name, discount_percent,
               start_date, end_date, active
        FROM marketing_campaigns
        ORDER BY start_date DESC
        """
    )

    rows = cur.fetchall()

    if not rows:
        print("No campaigns found.")
        return

    for row in rows:
        print(row)


# ---------------- SALES MANAGEMENT ----------------

def record_sale(cur, con):
    try:
        con.start_transaction()

        customer_id = ask_int("Customer ID: ")

        cur.execute(
            """
            SELECT name
            FROM customers
            WHERE customer_id = %s
            """,
            (customer_id,)
        )

        customer = cur.fetchone()

        if not customer:
            print("Customer not found.")
            con.rollback()
            return

        cart = {}

        while True:
            list_products(cur)

            pid = ask_int("Product ID (0 to finish): ", 0)

            if pid == 0:
                break

            qty = ask_int("Quantity: ")

            cur.execute(
                """
                SELECT name, price, stock
                FROM products
                WHERE product_id = %s
                FOR UPDATE
                """,
                (pid,)
            )

            product = cur.fetchone()

            if not product:
                print("Product not found.")
                continue

            already_added = cart.get(pid, {}).get("qty", 0)

            if qty > product[2] - already_added:
                print("Insufficient stock. Item not added.")
                continue

            if pid in cart:
                cart[pid]["qty"] += qty

            else:
                cart[pid] = {
                    "name": product[0],
                    "price": money(product[1]),
                    "qty": qty
                }

            print("Added to bill:", product[0], "x", qty)

        if not cart:
            print("No items selected. Sale cancelled.")
            con.rollback()
            return

        subtotal = sum(
            (
                item["price"] * item["qty"]
                for item in cart.values()
            ),
            Decimal("0.00")
        )

        campaign = choose_campaign(cur)

        discount_pct = (
            Decimal(str(campaign[2]))
            if campaign else Decimal("0")
        )

        discount = money(
            subtotal * discount_pct / Decimal("100")
        )

        total = money(subtotal - discount)

        cur.execute(
            """
            INSERT INTO sales
            (customer_id, subtotal, discount_amount,
             total_amount, campaign_id)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                customer_id,
                subtotal,
                discount,
                total,
                campaign[0] if campaign else None
            )
        )

        sale_id = cur.lastrowid

        bill_no = f"INV-{datetime.now():%Y%m%d}-{sale_id:05d}"

        for pid, item in cart.items():

            line_total = money(
                item["price"] * item["qty"]
            )

            cur.execute(
                """
                INSERT INTO sale_details
                (sale_id, product_id, quantity, unit_price, line_total)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    sale_id,
                    pid,
                    item["qty"],
                    item["price"],
                    line_total
                )
            )

            cur.execute(
                """
                UPDATE products
                SET stock = stock - %s
                WHERE product_id = %s AND stock >= %s
                """,
                (item["qty"], pid, item["qty"])
            )

            if cur.rowcount != 1:
                raise ValueError(
                    "Stock changed during billing. Sale cancelled."
                )

        cur.execute(
            """
            UPDATE sales
            SET bill_no = %s
            WHERE sale_id = %s
            """,
            (bill_no, sale_id)
        )

        con.commit()

        # Display the bill only after successful database commit
        print("\n" + "=" * 48)
        print("       MARKETING AND SALES MANAGEMENT")
        print("Bill:", bill_no, "| Customer:", customer[0])
        print("-" * 48)

        for item in cart.values():
            line = money(item["price"] * item["qty"])

            print(
                f'{item["name"][:20]:20}'
                f'{item["qty"]:>3} x '
                f'{item["price"]:>8} = Rs.{line}'
            )

        print("-" * 48)
        print("Subtotal:             Rs.", money(subtotal))
        print(f"Discount ({discount_pct}%):       Rs.", discount)
        print("TOTAL:                Rs.", money(total))
        print("=" * 48)
        print("Sale saved and inventory updated.")

    except (ValueError, InvalidOperation) as exc:
        con.rollback()
        print("Sale cancelled:", exc)

    except Error as exc:
        con.rollback()
        print("Database error. Sale rolled back:", exc)


def sales_history(cur):
    cur.execute(
        """
        SELECT s.bill_no, c.name, s.sale_date,
               s.subtotal, s.discount_amount, s.total_amount
        FROM sales s
        JOIN customers c
        ON s.customer_id = c.customer_id
        ORDER BY s.sale_date DESC
        LIMIT 50
        """
    )

    rows = cur.fetchall()

    if not rows:
        print("No sales recorded.")
        return

    for row in rows:
        print(" | ".join(str(x) for x in row))


# ---------------- SALES REPORTS ----------------

def sales_summary(cur):
    print("\n1. Daily summary")
    print("2. Monthly summary")

    choice = input("Choose report: ").strip()

    if choice == "1":

        cur.execute(
            """
            SELECT DATE(sale_date), COUNT(*), SUM(total_amount)
            FROM sales
            WHERE DATE(sale_date) = CURDATE()
            GROUP BY DATE(sale_date)
            """
        )

    elif choice == "2":

        cur.execute(
            """
            SELECT DATE_FORMAT(sale_date, '%Y-%m'),
                   COUNT(*), SUM(total_amount)
            FROM sales
            WHERE YEAR(sale_date) = YEAR(CURDATE())
            AND MONTH(sale_date) = MONTH(CURDATE())
            GROUP BY DATE_FORMAT(sale_date, '%Y-%m')
            """
        )

    else:
        print("Invalid report choice.")
        return

    row = cur.fetchone()

    if row:
        print(
            "Period:", row[0],
            "| Bills:", row[1],
            "| Revenue: Rs.", row[2]
        )
    else:
        print("No sales for this period.")


def low_stock_report(cur):
    threshold = ask_int(
        "Show products with stock at/below: ", 0
    )

    cur.execute(
        """
        SELECT product_id, name, stock
        FROM products
        WHERE stock <= %s
        ORDER BY stock, name
        """,
        (threshold,)
    )

    rows = cur.fetchall()

    if not rows:
        print("No low-stock products.")
        return

    print("\nLOW STOCK PRODUCTS")

    for row in rows:
        print(row)


def best_sellers_report(cur):
    cur.execute(
        """
        SELECT p.name,
               SUM(d.quantity) AS units,
               SUM(d.line_total) AS sales_value
        FROM sale_details d
        JOIN products p
        ON p.product_id = d.product_id
        GROUP BY p.product_id, p.name
        ORDER BY units DESC
        LIMIT 10
        """
    )

    rows = cur.fetchall()

    if not rows:
        print("No sales data available.")
        return

    print("\nBEST SELLING PRODUCTS")

    for name, units, value in rows:
        print(f"{name}: {units} units | Rs. {value}")


# ---------------- MAIN MENU ----------------

def menu():
    print("\n" + "=" * 55)
    print("       MARKETING AND SALES MANAGEMENT SYSTEM")
    print("=" * 55)

    print("1.  Add product             2.  View products")
    print("3.  Search product          4.  Update product")
    print("5.  Delete product          6.  Register customer")
    print("7.  Search customer         8.  Record multi-product sale")
    print("9.  Sales history           10. Daily/monthly sales report")
    print("11. Low-stock report        12. Best-selling products")
    print("13. Add marketing campaign  14. View campaigns")
    print("15. Exit")

    print("=" * 55)


# ---------------- MAIN FUNCTION ----------------

def main():
    con = None
    cur = None

    try:
        con = connect_db()
        cur = con.cursor()

        print("\nConnected to salesdb successfully!")

        while True:

            menu()

            choice = input("Enter choice (1-15): ").strip()

            if choice == "1":
                add_product(cur, con)

            elif choice == "2":
                list_products(cur)

            elif choice == "3":
                search_product(cur)

            elif choice == "4":
                update_product(cur, con)

            elif choice == "5":
                delete_product(cur, con)

            elif choice == "6":
                register_customer(cur, con)

            elif choice == "7":
                search_customer(cur)

            elif choice == "8":
                record_sale(cur, con)

            elif choice == "9":
                sales_history(cur)

            elif choice == "10":
                sales_summary(cur)

            elif choice == "11":
                low_stock_report(cur)

            elif choice == "12":
                best_sellers_report(cur)

            elif choice == "13":
                add_campaign(cur, con)

            elif choice == "14":
                list_campaigns(cur)

            elif choice == "15":
                print("\nThank you for using the system!")
                break

            else:
                print("Invalid choice. Enter a number from 1 to 15.")

    except Error as exc:
        print("\nCould not connect to MySQL:", exc)
        print("Check MySQL service, database setup and DB_CONFIG.")

    finally:
        if cur is not None:
            cur.close()

        if con is not None and con.is_connected():
            con.close()

        print("Database connection closed.")


# ---------------- PROGRAM EXECUTION ----------------

if __name__ == "__main__":
    main()
