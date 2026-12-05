"""Generate fictional INR product listings with repeatable data-quality issues."""
import random

FIELDS = "product_id product_name category list_price sale_price rating review_count".split()
CATALOG = [
    ("Electronics", "Wireless earbuds", 3200), ("Home & Kitchen", "Electric kettle", 1500),
    ("Books", "Study guide", 420), ("Beauty", "Skin care kit", 800),
    ("Apparel", "Cotton shirt", 950), ("Sports", "Training mat", 1200),
    ("Toys", "Puzzle set", 600), ("Office", "Desk organizer", 550),
    ("Automotive", "Car vacuum", 1650), ("Grocery", "Coffee sampler", 400),
    ("Garden", "Planter set", 750), ("Footwear", "Walking shoes", 2100),
]


def generate():
    rng = random.Random(712)
    for i in range(1, 1441):
        category, item, base = CATALOG[(i - 1) % len(CATALOG)]
        list_price = round(base * rng.uniform(.55, 1.8))
        discount = rng.uniform(.03, .44) + (.12 if category == "Electronics" else 0)
        row = [f"P{i:05}", f"{item} · Model {(i-1)//12+1:03}", category,
               f"₹{list_price:,}", f"₹{round(list_price * (1-discount)):,}",
               round(rng.triangular(2.5, 5, 4.25), 1), f"{int(rng.lognormvariate(4.5, 1.2)):,}"]
        if i % 19 == 0:
            row[5] = ""
        if i % 53 == 0:
            row[6] = ""
        if i % 7 == 0:
            row[2] = f" {category.upper()} "
        yield row
        if i % 40 == 0:
            yield row.copy()
