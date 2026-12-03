-- Lets the admin take a verified report off the public map without changing its status
-- (verified reports stay usable as training data for the model).
ALTER TABLE flood_reports ADD COLUMN IF NOT EXISTS on_map boolean NOT NULL DEFAULT true;
