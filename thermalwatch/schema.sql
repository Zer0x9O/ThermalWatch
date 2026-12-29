-- One row records the source and lifecycle of a run. An interrupted run can still contain useful data.
CREATE TABLE sessions (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    created_utc TEXT DEFAULT CURRENT_TIMESTAMP,
    state TEXT NOT NULL CHECK(state IN ('recording','complete','interrupted'))
);
-- A single device can report several sensors. Keep each unit with its channel definition.
CREATE TABLE channels (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id),
    device_key TEXT NOT NULL,
    sensor TEXT NOT NULL,
    unit TEXT NOT NULL,
    -- A sensor name can recur on another device or in a later session.
    UNIQUE(session_id,device_key,sensor)
);
-- The same timestamp can hold observations from multiple channels.
-- ADR 0004: store missing observations without inventing numeric values.
CREATE TABLE readings (
    channel_id INTEGER NOT NULL REFERENCES channels(id),
    -- Elapsed time starts at the beginning of the session, independent of the wall clock.
    elapsed_ms INTEGER NOT NULL CHECK(elapsed_ms >= 0),
    value REAL,
    quality TEXT NOT NULL CHECK(quality IN ('valid','missing','timeout','stale')),
    -- Only valid observations have a numeric value. Missing, timed-out and stale samples use NULL.
    CHECK((quality='valid') = (value IS NOT NULL)),
    -- Prevent duplicate samples for the same channel at the same millisecond.
    PRIMARY KEY(channel_id,elapsed_ms)
);
