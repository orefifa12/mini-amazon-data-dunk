--- WAIT UNTIL PUSHES FOR SELLER AND PRODUCT FEEDBACK ARE IN ---
--- Trigger for recomputing average reviews for product ---
-- CREATE OR REPLACE FUNCTION update_product_review_data()
-- RETURNS TRIGGER AS $$
-- BEGIN
--   UPDATE Products
--   SET review_count = COALESCE(review_count, 0) + 1,
--       review_score = COALESCE(review_score, 0) + NEW.rating
--   WHERE id = NEW.pid;

--   RETURN NEW;
-- END;
-- $$ LANGUAGE plpgsql;

-- CREATE TRIGGER trigger_update_product_rev_data
-- AFTER INSERT ON 