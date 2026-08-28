-- ============================================================
-- TP高定工坊 · PostgreSQL 建表脚本（对应 PRD §8.4）
-- 执行： psql -U <user> -d <db> -f sql/init.sql
-- 说明：MVP 也可不改此脚本，由 app 启动时 AUTO_CREATE_TABLES=true 自动建表；
--       本脚本为生产环境提供更完整的索引（含 JSONB GIN）。
-- ============================================================

-- 扩展（JSONB 无需额外扩展；如需全文检索可开启 pg_trgm）
-- CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ---------------- 后台用户（多用户 + RBAC + 部门关联） ----------------
CREATE TYPE IF NOT EXISTS user_role AS ENUM ('admin', 'editor', 'viewer');

CREATE TABLE IF NOT EXISTS departments (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(120) NOT NULL,
    parent_id  INTEGER      NOT NULL DEFAULT 0,      -- 0 = 顶级部门
    leader     VARCHAR(80),
    phone      VARCHAR(40),
    email      VARCHAR(120),
    sort_order INTEGER      NOT NULL DEFAULT 0,
    status     BOOLEAN      NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_departments_parent  ON departments (parent_id);
CREATE INDEX IF NOT EXISTS ix_departments_status  ON departments (status);

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          user_role    NOT NULL DEFAULT 'viewer',   -- admin/editor/viewer
    is_active     BOOLEAN      NOT NULL DEFAULT true,
    department_id INTEGER      REFERENCES departments(id) ON DELETE SET NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    last_login    TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_users_username  ON users (username);
CREATE INDEX IF NOT EXISTS ix_users_role     ON users (role);
CREATE INDEX IF NOT EXISTS ix_users_active   ON users (is_active);
CREATE INDEX IF NOT EXISTS ix_users_dept     ON users (department_id);

-- ---------------- 系列 / 灵感集 ----------------
CREATE TABLE IF NOT EXISTS series (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(120) NOT NULL,
    slug        VARCHAR(160) NOT NULL UNIQUE,
    scene       VARCHAR(40),                -- 婚礼/红毯/晚宴/典礼/通用
    cover       TEXT,
    description TEXT,
    sort_order  INTEGER      NOT NULL DEFAULT 0,
    status      VARCHAR(16)  NOT NULL DEFAULT 'online',  -- online/offline
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_series_slug   ON series (slug);
CREATE INDEX IF NOT EXISTS ix_series_status ON series (status);

-- ---------------- 作品 / 单品 ----------------
CREATE TABLE IF NOT EXISTS work (
    id              SERIAL PRIMARY KEY,
    series_id       INTEGER REFERENCES series(id) ON DELETE SET NULL,
    name            VARCHAR(160) NOT NULL,
    scene           VARCHAR(40),            -- 婚礼/红毯/晚宴/典礼
    fabric          VARCHAR(120),
    craft_highlights JSONB,                 -- ["手工珠绣","法式刺绣","立体剪裁"]
    images          JSONB,                  -- ["/static/uploads/xxx.jpg", ...]
    status          VARCHAR(16)  NOT NULL DEFAULT 'online',
    sort_order      INTEGER      NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_work_series_id ON work (series_id);
CREATE INDEX IF NOT EXISTS ix_work_scene    ON work (scene);
CREATE INDEX IF NOT EXISTS ix_work_status   ON work (status);
CREATE INDEX IF NOT EXISTS ix_work_sort     ON work (sort_order);
-- JSONB 数组检索加速（可选）
CREATE INDEX IF NOT EXISTS ix_work_images  ON work USING gin (images);

-- ---------------- 预约 / 询盘 ----------------
CREATE TABLE IF NOT EXISTS appointment (
    id               SERIAL PRIMARY KEY,
    type             VARCHAR(20)  NOT NULL,  -- 定制询盘/预约量体/预约试穿
    name             VARCHAR(80)  NOT NULL,
    phone            VARCHAR(40)  NOT NULL,
    wechat           VARCHAR(80),
    scene            VARCHAR(40),           -- 婚礼/红毯/晚宴/典礼
    expected_date    DATE,
    budget           VARCHAR(40),
    message          TEXT,
    reference_images JSONB,                  -- ["/static/references/xxx.jpg", ...]
    status           VARCHAR(16)  NOT NULL DEFAULT 'pending',  -- pending/processing/done
    note             TEXT,                   -- 管理员内部备注
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_appointment_type     ON appointment (type);
CREATE INDEX IF NOT EXISTS ix_appointment_status   ON appointment (status);
CREATE INDEX IF NOT EXISTS ix_appointment_scene    ON appointment (scene);
CREATE INDEX IF NOT EXISTS ix_appointment_phone    ON appointment (phone);
CREATE INDEX IF NOT EXISTS ix_appointment_created  ON appointment (created_at DESC);

-- ---------------- 客户故事 ----------------
CREATE TABLE IF NOT EXISTS customer_story (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    client_name VARCHAR(120),
    cover       TEXT,
    content     TEXT,
    images      JSONB,
    status      VARCHAR(16)  NOT NULL DEFAULT 'online',
    sort_order  INTEGER      NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_story_status ON customer_story (status);

-- ---------------- 媒体图库 ----------------
CREATE TABLE IF NOT EXISTS media (
    id         SERIAL PRIMARY KEY,
    category   VARCHAR(40)  NOT NULL,   -- 作品图/品牌图/客户故事图
    filename   VARCHAR(255) NOT NULL,
    url        TEXT         NOT NULL,
    size       INTEGER,
    mime       VARCHAR(80),
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_media_category ON media (category);
CREATE INDEX IF NOT EXISTS ix_media_created  ON media (created_at DESC);

-- ---------------- 内容管理 ----------------
CREATE TABLE IF NOT EXISTS content_block (
    id          SERIAL PRIMARY KEY,
    page_key    VARCHAR(60)  NOT NULL,  -- home/story/journey/contact
    section_key VARCHAR(60)  NOT NULL,
    title       VARCHAR(200),
    content     TEXT,
    images      JSONB,
    sort_order  INTEGER      NOT NULL DEFAULT 0,
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_content_page    ON content_block (page_key);
CREATE INDEX IF NOT EXISTS ix_content_section ON content_block (page_key, section_key);

-- ---------------- 站点设置 ----------------
CREATE TABLE IF NOT EXISTS site_setting (
    id    SERIAL PRIMARY KEY,
    key   VARCHAR(80) NOT NULL UNIQUE,
    value TEXT
);
CREATE INDEX IF NOT EXISTS ix_site_setting_key ON site_setting (key);

-- ---------------- 操作日志 ----------------
CREATE TABLE IF NOT EXISTS operation_log (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER,
    action      VARCHAR(40)  NOT NULL,  -- login/create/update/delete/status/export/change_password
    target_type VARCHAR(40),
    target_id   INTEGER,
    detail      TEXT,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_log_user     ON operation_log (user_id);
CREATE INDEX IF NOT EXISTS ix_log_action   ON operation_log (action);
CREATE INDEX IF NOT EXISTS ix_log_created  ON operation_log (created_at DESC);

-- ============================================================
-- 初始数据（可选）：插入默认管理员与站点设置
-- 注意：密码为 bcrypt 哈希，请通过后端首次启动自动创建，或下方占位替换。
-- 下方示例仅在确认时执行；生产请改用环境变量 ADMIN_PASSWORD 由程序生成。
-- ============================================================
-- INSERT INTO users (username, password_hash, role, is_active)
-- VALUES ('admin', '$2b$12$REPLACE_WITH_BCRYPT_HASH', 'admin', true)
-- ON CONFLICT (username) DO NOTHING;
