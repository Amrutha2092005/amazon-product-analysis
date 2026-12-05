-- name: catalog_overview
SELECT count(*) AS products, count(DISTINCT category) AS categories,
 round(avg(sale_price),2) AS mean_sale_inr, round(100*avg(discount),2) AS mean_discount_pct FROM catalog;
-- name: top_10_most_reviewed
SELECT product_id, product_name, category, review_count FROM catalog WHERE review_count IS NOT NULL
ORDER BY review_count DESC, product_id LIMIT 10;
-- name: category_pricing
SELECT category, count(*) AS products, round(avg(list_price),2) AS mean_list_inr,
 round(avg(sale_price),2) AS mean_sale_inr FROM catalog GROUP BY category ORDER BY mean_sale_inr DESC;
-- name: category_discounts
SELECT category, round(avg(discount)*100,2) AS mean_discount_pct FROM catalog GROUP BY category ORDER BY mean_discount_pct DESC;
-- name: category_engagement
SELECT category, sum(review_count) AS known_reviews, count(review_count) AS products_with_known_count,
 round(avg(review_count),1) AS mean_known_reviews FROM catalog GROUP BY category ORDER BY known_reviews DESC;
-- name: category_ratings
SELECT category, count(rating) AS rated_products, round(avg(rating),2) AS mean_rating FROM catalog GROUP BY category ORDER BY mean_rating DESC;
-- name: largest_savings
SELECT product_id, product_name, list_price-sale_price AS savings_inr FROM catalog ORDER BY savings_inr DESC, product_id LIMIT 10;
-- name: leaders_within_category
WITH ranked AS (SELECT category, product_name, product_id, review_count,
 row_number() OVER (PARTITION BY category ORDER BY review_count DESC, product_id) AS rank
 FROM catalog WHERE review_count IS NOT NULL)
SELECT * FROM ranked WHERE rank<=3 ORDER BY category, rank;
-- name: discount_bands
SELECT CASE WHEN discount<0.15 THEN '1. Under 15%' WHEN discount<0.30 THEN '2. 15 to under 30%' ELSE '3. 30% and above' END AS band,
 count(*) AS products, round(avg(rating),2) AS mean_rating, round(avg(review_count),1) AS mean_reviews FROM catalog GROUP BY band ORDER BY band;
-- name: above_category_average
WITH benchmarks AS (SELECT category_id, avg(sale_price) AS mean_price FROM products GROUP BY category_id)
SELECT c.category, count(*) AS above_average FROM products p JOIN benchmarks b USING(category_id)
 JOIN categories c USING(category_id) WHERE p.sale_price > b.mean_price GROUP BY c.category ORDER BY c.category;
-- name: reviewed_and_high_rated
SELECT product_id, product_name, rating, review_count FROM catalog WHERE rating>=4.5 AND review_count>=100
 ORDER BY review_count DESC, product_id LIMIT 10;
-- name: missing_values
SELECT count(*)-count(rating) AS missing_ratings, count(*)-count(review_count) AS missing_counts FROM products;
