CREATE TABLE sessions (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    created_utc TEXT DEFAULT CURRENT_TIMESTAMP,
    state TEXT NOT NULL CHECK(state IN ('recording','complete','interrupted'))
);
CREATE TABLE channels (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id),
    device_key TEXT NOT NULL,
    sensor TEXT NOT NULL,
    unit TEXT NOT NULL,
    UNIQUE(session_id,device_key,sensor)
);
CREATE TABLE readings (
    channel_id INTEGER NOT NULL REFERENCES channels(id),
    elapsed_ms INTEGER NOT NULL CHECK(elapsed_ms >= 0),
    value REAL,
    quality TEXT NOT NULL CHECK(quality IN ('valid','missing','timeout','stale')),
    CHECK((quality='valid') = (value IS NOT NULL)),
    PRIMARY KEY(channel_id,elapsed_ms)
);
