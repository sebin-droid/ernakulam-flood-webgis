-- ML flood probability (0-1) from the Random Forest model, looked up when a report is submitted.
ALTER TABLE flood_reports ADD COLUMN IF NOT EXISTS ml_probability REAL;
