-- Stage contains text as supplied. Exact duplicate source rows collapse first.
-- Empty engagement fields stay NULL. Unknown categories and invalid prices fail validation.
CREATE TABLE categories (category_id INTEGER PRIMARY KEY, category TEXT UNIQUE NOT NULL);
INSERT INTO categories(category) VALUES
 ('Electronics'), ('Home & Kitchen'), ('Books'), ('Beauty'), ('Apparel'), ('Sports'),
 ('Toys'), ('Office'), ('Automotive'), ('Grocery'), ('Garden'), ('Footwear');

CREATE TABLE products (
 product_id TEXT PRIMARY KEY, product_name TEXT NOT NULL, category_id INTEGER NOT NULL REFERENCES categories,
 list_price REAL NOT NULL CHECK(list_price > 0), sale_price REAL NOT NULL CHECK(sale_price BETWEEN 0 AND list_price),
 rating REAL CHECK(rating BETWEEN 1 AND 5), review_count INTEGER CHECK(review_count >= 0)
);
INSERT INTO products
SELECT DISTINCT trim(s.product_id), trim(s.product_name), c.category_id,
 CAST(replace(replace(s.list_price,'₹',''),',','') AS REAL),
 CAST(replace(replace(s.sale_price,'₹',''),',','') AS REAL),
 CAST(nullif(trim(s.rating),'') AS REAL), CAST(nullif(replace(trim(s.review_count),',',''),'') AS INTEGER)
FROM stage s LEFT JOIN categories c ON lower(trim(s.category)) = lower(c.category);
CREATE INDEX products_category_ix ON products(category_id);
CREATE INDEX products_reviews_ix ON products(review_count DESC, product_id);
CREATE VIEW catalog AS
SELECT p.product_id, p.product_name, c.category, p.list_price, p.sale_price,
 round(1.0 - p.sale_price / p.list_price, 6) AS discount, p.rating, p.review_count
FROM products p JOIN categories c USING(category_id);
