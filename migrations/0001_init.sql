CREATE TABLE IF NOT EXISTS hits (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  epoch INTEGER NOT NULL,
  method TEXT NOT NULL,
  host TEXT,
  path TEXT NOT NULL,
  query TEXT,
  ua TEXT,
  ip TEXT,
  country TEXT,
  city TEXT,
  region TEXT,
  asn INTEGER,
  as_org TEXT,
  colo TEXT,
  referer TEXT,
  accept TEXT,
  lang TEXT,
  ch_ua TEXT,
  proto TEXT,
  tls TEXT,
  bot_score REAL,
  verified_bot INTEGER,
  status INTEGER,
  kind TEXT,
  ua_class TEXT,
  extra TEXT
);
CREATE INDEX IF NOT EXISTS idx_hits_ts ON hits(ts);
CREATE INDEX IF NOT EXISTS idx_hits_class ON hits(ua_class);
CREATE INDEX IF NOT EXISTS idx_hits_ip ON hits(ip);
