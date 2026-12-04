"""Generate the large DataNarrator test dataset: demo/sahab_electronics_orders_2025.csv

The data is fictional ("Sahab Electronics", an online electronics store in
Saudi Arabia). It has exactly 12,000 rows so the app can be tested with a
heavier file than the 600-row coffee demo. A fixed random seed makes the
file identical every time the script runs.

Planted data-quality issues (so every cleaning feature can be shown):
  - Missing values written in different ways ("", "N/A", "unknown", "null")
    in city, customer_age, shipping_cost, total_amount and customer_rating
  - total_amount written with a currency label and commas ("SAR 1,250.00")
  - Dates written as DD/MM/YYYY or "Mar 05, 2025" instead of YYYY-MM-DD
  - Quantities written as words ("three")
  - product_code with leading zeros ("00417"), which must stay text
  - 60 exact duplicate rows

Planted stories (so every analysis type has a clear result):
  - Comparison: Riyadh orders are the largest, Abha the smallest
  - Trend: sales peak in March (Ramadan) and November (White Friday)
  - Relationship: bigger discounts come with bigger quantities
  - Distribution: delivery days are mostly 1-4 days with a longer tail
  - Outliers: a few business bulk orders are much larger than usual
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(1447)

OUTPUT_FILE = Path(__file__).resolve().parent / "sahab_electronics_orders_2025.csv"
TOTAL_ROWS = 12000
DUPLICATE_COUNT = 60
ORDER_COUNT = TOTAL_ROWS - DUPLICATE_COUNT

# City name -> spending multiplier
CITIES = {"Riyadh": 1.30, "Jeddah": 1.15, "Dammam": 1.05, "Makkah": 0.95,
          "Madinah": 0.90, "Khobar": 1.00, "Abha": 0.75}
CITY_WEIGHTS = [30, 22, 14, 11, 9, 8, 6]
# Category -> (typical unit price, product code range)
CATEGORIES = {
    "Smartphones": (2400.0, (100, 199)),
    "Laptops": (3900.0, (200, 299)),
    "Headphones": (420.0, (300, 399)),
    "Accessories": (85.0, (400, 499)),
    "Smart Watches": (1100.0, (500, 599)),
    "Gaming": (1800.0, (600, 699)),
}
CATEGORY_WEIGHTS = [22, 12, 18, 30, 10, 8]
PAYMENT_METHODS = ["Mada", "Credit Card", "Apple Pay", "Cash on Delivery", "Tabby"]
PAYMENT_WEIGHTS = [35, 20, 25, 10, 10]
SEGMENTS = ["Consumer", "Student", "Business"]
SEGMENT_WEIGHTS = [70, 20, 10]
# Extra demand per month (Ramadan was in March 2025, White Friday in November)
MONTH_DEMAND = {1: 0.85, 2: 0.9, 3: 1.45, 4: 1.0, 5: 0.9, 6: 0.85,
                7: 0.9, 8: 1.05, 9: 1.0, 10: 1.0, 11: 1.6, 12: 1.2}
NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
                6: "six", 7: "seven", 8: "eight", 10: "ten"}
MISSING_TOKENS = ["", "N/A", "unknown", "null"]


def random_order_date():
    """Pick a date in 2025, with more orders in busy months."""
    while True:
        day = date(2025, 1, 1) + timedelta(days=random.randint(0, 364))
        if random.random() < MONTH_DEMAND[day.month] / 1.6:
            return day


def build_order(number):
    """Build one clean order as a dictionary."""
    order_date = random_order_date()
    city = random.choices(list(CITIES), CITY_WEIGHTS)[0]
    category = random.choices(list(CATEGORIES), CATEGORY_WEIGHTS)[0]
    base_price, code_range = CATEGORIES[category]
    segment = random.choices(SEGMENTS, SEGMENT_WEIGHTS)[0]
    discount = random.choice([0, 0, 0, 5, 10, 15, 20, 25])
    # Bigger discounts lead to bigger quantities (the relationship story)
    quantity = max(1, round(random.gauss(1.2, 0.8) + discount * 0.12))
    if category == "Accessories":
        quantity += random.randint(0, 2)
    unit_price = round(base_price * random.uniform(0.85, 1.15), 2)
    shipping = 0 if unit_price * quantity >= 500 else random.choice([15, 25, 35])
    total = quantity * unit_price * (1 - discount / 100) * CITIES[city] * MONTH_DEMAND[order_date.month]
    age_low, age_high = (18, 25) if segment == "Student" else (24, 60)
    return {
        "order_id": f"SE-{number:05d}",
        "order_date": order_date.isoformat(),
        "city": city,
        "customer_segment": segment,
        "customer_age": random.randint(age_low, age_high),
        "product_category": category,
        "product_code": f"{random.randint(*code_range):05d}",
        "quantity": quantity,
        "unit_price": unit_price,
        "discount_pct": discount,
        "shipping_cost": shipping,
        "total_amount": round(total + shipping, 2),
        "payment_method": random.choices(PAYMENT_METHODS, PAYMENT_WEIGHTS)[0],
        "is_returning_customer": random.choice(["Yes", "Yes", "No"]),
        "customer_rating": random.choice([2, 3, 4, 4, 4, 5, 5, 5]),
        "delivery_days": min(14, max(1, round(random.expovariate(0.45)) + 1)),
    }


def add_bulk_orders(orders):
    """Make a few business bulk orders (the outlier story)."""
    for position in random.sample(range(len(orders)), 25):
        order = orders[position]
        order["customer_segment"] = "Business"
        order["quantity"] = random.randint(40, 120)
        order["discount_pct"] = 25
        order["shipping_cost"] = 0
        order["total_amount"] = round(order["quantity"] * order["unit_price"] * 0.75, 2)


def missing_token():
    """Return one of the different ways people write a missing value."""
    return random.choice(MISSING_TOKENS)


def add_quality_issues(orders):
    """Plant the data-quality problems that the Cleaning Studio fixes."""
    for position, order in enumerate(orders):
        order["total_amount"] = f"SAR {order['total_amount']:,.2f}"
        if position % 97 == 7:
            order["total_amount"] = missing_token()
        if position % 113 == 11:
            order["city"] = missing_token()
        if position % 71 == 5:
            order["customer_rating"] = missing_token()
        if position % 59 == 3:
            order["customer_age"] = missing_token()
        if position % 131 == 17:
            order["shipping_cost"] = missing_token()
        day = date.fromisoformat(order["order_date"])
        if position % 149 == 13 and day.day > 12:  # only unambiguous DD/MM/YYYY dates
            order["order_date"] = day.strftime("%d/%m/%Y")
        elif position % 211 == 19:
            order["order_date"] = day.strftime("%b %d, %Y")
        if position % 157 == 23 and order["quantity"] in NUMBER_WORDS:
            order["quantity"] = NUMBER_WORDS[order["quantity"]]


def main():
    orders = [build_order(number) for number in range(1, ORDER_COUNT + 1)]
    add_bulk_orders(orders)
    add_quality_issues(orders)
    # Exact duplicate rows (orders that were saved twice)
    for position in random.sample(range(ORDER_COUNT), DUPLICATE_COUNT):
        orders.insert(random.randint(position, len(orders)), dict(orders[position]))

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(orders[0]))
        writer.writeheader()
        writer.writerows(orders)
    print(f"Wrote {len(orders)} rows to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
