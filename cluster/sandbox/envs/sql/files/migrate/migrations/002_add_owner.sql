ALTER TABLE services ADD COLUMN owner TEXT;
UPDATE services SET owner = 'nobody yet';
