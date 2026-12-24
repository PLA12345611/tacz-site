ALTER TABLE hits ADD COLUMN rule_state TEXT;
CREATE INDEX IF NOT EXISTS idx_hits_rule ON hits(rule_state);
