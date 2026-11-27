-- SQLite is STORAGE ONLY. It is read once at startup; graph logic never queries it.
-- Mirrors docs/pipeline/03-domain-schema.md.

CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    username       TEXT    NOT NULL UNIQUE
                   CHECK (username = lower(username) AND length(username) BETWEEN 3 AND 20),
    pw_salt        BLOB    NOT NULL,
    pw_hash        BLOB    NOT NULL,
    pw_iterations  INTEGER NOT NULL CHECK (pw_iterations > 0),
    name           TEXT    NOT NULL CHECK (length(name) BETWEEN 1 AND 60),
    programme      TEXT    NOT NULL CHECK (length(programme) BETWEEN 1 AND 60),
    year           INTEGER NOT NULL CHECK (year BETWEEN 1 AND 4),
    bio            TEXT    NOT NULL DEFAULT '' CHECK (length(bio) <= 280),
    skills         TEXT    NOT NULL DEFAULT '[]',   -- JSON array of strings
    created_at     INTEGER NOT NULL                 -- epoch milliseconds
);

-- One accepted (undirected) edge = one row, stored with user_low < user_high.
CREATE TABLE IF NOT EXISTS connections (
    user_low   INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    user_high  INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (user_low, user_high),
    CHECK (user_low < user_high)
);

-- A row exists only while the request is pending (directed edge sender -> receiver).
CREATE TABLE IF NOT EXISTS connection_requests (
    sender_id   INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    receiver_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at  INTEGER NOT NULL,
    PRIMARY KEY (sender_id, receiver_id),
    CHECK (sender_id <> receiver_id)
);

CREATE TABLE IF NOT EXISTS posts (
    post_id    INTEGER PRIMARY KEY AUTOINCREMENT,   -- AUTOINCREMENT: ids never reused
    author_id  INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    body       TEXT    NOT NULL CHECK (length(body) BETWEEN 1 AND 1000),
    created_at INTEGER NOT NULL
);
