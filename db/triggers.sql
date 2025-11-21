------ Triggers for Product Feedback ------
--- Trigger for recomputing average reviews for product insert ---
CREATE OR REPLACE FUNCTION product_review_insert()
RETURNS TRIGGER AS $$
BEGIN
  UPDATE Products
  SET review_count = COALESCE(review_count, 0) + 1,
      review_score = COALESCE(review_score, 0) + NEW.rating
  WHERE id = NEW.pid;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_product_review_insert
AFTER INSERT ON ProductFeedback
FOR EACH ROW
EXECUTE FUNCTION product_review_insert();

--- Trigger for recomputing average reviews for product update ---
CREATE OR REPLACE FUNCTION product_review_update()
RETURNS TRIGGER AS $$
BEGIN
  IF NEW.rating = OLD.rating THEN
    RETURN NEW;
  END IF;

  UPDATE Products
  SET review_score = review_score - OLD.rating + NEW.rating
  WHERE id = NEW.pid;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_product_review_update
AFTER UPDATE ON ProductFeedback
FOR EACH ROW
EXECUTE FUNCTION product_review_update();

--- Trigger for recomputing average reviews for product update ---
CREATE OR REPLACE FUNCTION product_review_delete()
RETURNS TRIGGER AS $$
BEGIN
  UPDATE Products
  SET review_count = COALESCE(review_count, 0) - 1,
      review_score = review_score - OLD.rating
  WHERE id = OLD.pid;

  RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_product_review_delete
AFTER DELETE ON ProductFeedback
FOR EACH ROW
EXECUTE FUNCTION product_review_delete();

--- TODO: WAIT UNTIL SELLERS ARRIVE ---
------ Triggers for Seller Feedback ------
--- Trigger for recomputing average reviews for product insert ---
-- CREATE OR REPLACE FUNCTION seller_review_insert()
-- RETURNS TRIGGER AS $$
-- BEGIN
--   UPDATE Products
--   SET review_count = COALESCE(review_count, 0) + 1,
--       review_score = COALESCE(review_score, 0) + NEW.rating
--   WHERE id = NEW.pid;

--   RETURN NEW;
-- END;
-- $$ LANGUAGE plpgsql;

-- CREATE TRIGGER trigger_product_review_insert
-- AFTER INSERT ON ProductFeedback
-- FOR EACH ROW
-- EXECUTE FUNCTION product_review_insert();

-- --- Trigger for recomputing average reviews for product update ---
-- CREATE OR REPLACE FUNCTION product_review_update()
-- RETURNS TRIGGER AS $$
-- BEGIN
--   IF NEW.rating = OLD.rating THEN
--     RETURN NEW;
--   ENDIF;

--   UPDATE Products
--   SET review_score = review_score - OLD.rating + NEW.rating
--   WHERE id = NEW.pid;

--   RETURN NEW;
-- END;
-- $$ LANGUAGE plpgsql;

-- CREATE TRIGGER trigger_product_review_update
-- AFTER INSERT ON ProductFeedback
-- FOR EACH ROW
-- EXECUTE FUNCTION product_review_update();

-- --- Trigger for recomputing average reviews for product update ---
-- CREATE OR REPLACE FUNCTION product_review_delete()
-- RETURNS TRIGGER AS $$
-- BEGIN
--   UPDATE Products
--   SET review_count = COALESCE(review_count, 0) - 1,
--       review_score = review_score - OLD.rating
--   WHERE id = NEW.pid;

--   RETURN NEW;
-- END;
-- $$ LANGUAGE plpgsql;

-- CREATE TRIGGER trigger_product_review_delete
-- AFTER INSERT ON ProductFeedback
-- FOR EACH ROW
-- EXECUTE FUNCTION product_review_delete();