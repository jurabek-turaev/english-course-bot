CREATE TABLE IF NOT EXISTS users (
    tg_id       INTEGER PRIMARY KEY,
    username    TEXT,
    full_name   TEXT    NOT NULL DEFAULT '',
    referrer_id INTEGER,
    trial_used  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS products (
    code          TEXT PRIMARY KEY,
    title         TEXT    NOT NULL,
    description   TEXT    NOT NULL DEFAULT '',
    price         INTEGER NOT NULL,
    cover_file_id TEXT
);

CREATE TABLE IF NOT EXISTS payments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    product_code    TEXT    NOT NULL,
    amount          INTEGER NOT NULL,
    receipt_file_id TEXT    NOT NULL,
    receipt_type    TEXT    NOT NULL,          -- photo | document
    status          TEXT    NOT NULL DEFAULT 'pending',  -- pending | approved | rejected
    created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    reviewed_at     TEXT
);
CREATE INDEX IF NOT EXISTS idx_payments_user ON payments (user_id, product_code, status);

-- Access rights. Bundle is expanded into its components, so only 'listening' and 'book' live here.
CREATE TABLE IF NOT EXISTS purchases (
    user_id      INTEGER NOT NULL,
    product_code TEXT    NOT NULL,
    source       TEXT    NOT NULL,             -- payment | referral
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, product_code)
);

CREATE TABLE IF NOT EXISTS referrals (
    referred_id INTEGER PRIMARY KEY,
    referrer_id INTEGER NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_referrals_referrer ON referrals (referrer_id);

CREATE TABLE IF NOT EXISTS teacher_questions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL,
    admin_message_id INTEGER,
    answered_at      TEXT,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_questions_admin_msg ON teacher_questions (admin_message_id);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

INSERT OR IGNORE INTO products (code, title, description, price) VALUES
    ('listening', 'Listening Marafon',
     '🎧 <b>Listening Marafon</b>

Marafon haqida tavsif shu yerda bo''ladi. Admin uni /admin → Mahsulotlar bo''limidan o''zgartiradi.',
     59000),
    ('book', 'Speaking Grammar Book',
     '📘 <b>Speaking Grammar Book</b>

Kitob haqida tavsif va mundarija shu yerda bo''ladi. Admin uni /admin → Mahsulotlar bo''limidan o''zgartiradi.',
     29000),
    ('bundle', 'Maxsus taklif',
     '🎁 <b>Maxsus taklif</b>

Listening Marafon + Speaking Grammar Book — ikkalasi bitta narxda!',
     69000);

-- Migration: Uzbek spelling "Marafon" for rows seeded by earlier versions.
UPDATE products SET title = 'Listening Marafon'
 WHERE code = 'listening' AND title = 'Listening Marathon';
UPDATE products SET description = replace(description, 'Listening Marathon', 'Listening Marafon')
 WHERE code = 'bundle';
