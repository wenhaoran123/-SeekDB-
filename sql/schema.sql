-- ============================================================
-- 智能图书馆管理系统  schema.sql
-- 关系型数据库：SQLite 3（业务数据与事务）
-- 向量检索：SeekDB（pyseekdb 嵌入式，见 app/vector.py）
-- 说明：不能使用 Collection metadata 代替关系模式，
--       因此所有业务字段都在下列关系表中，向量库只保存 book_id 与文本向量。
-- ============================================================

PRAGMA foreign_keys = ON;

-- 类别（自关联，支持二级分类）
CREATE TABLE IF NOT EXISTS category (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    parent_id   INTEGER REFERENCES category(id) ON DELETE SET NULL,
    description TEXT    DEFAULT ''
);

-- 作者
CREATE TABLE IF NOT EXISTS author (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT    NOT NULL UNIQUE,
    country TEXT    DEFAULT '',
    bio     TEXT    DEFAULT ''
);

-- 图书（核心业务表）
CREATE TABLE IF NOT EXISTS book (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn             TEXT    NOT NULL UNIQUE,
    title            TEXT    NOT NULL,
    category_id      INTEGER NOT NULL REFERENCES category(id) ON DELETE RESTRICT,
    publisher        TEXT    DEFAULT '',
    publish_year     INTEGER CHECK (publish_year IS NULL OR publish_year BETWEEN 1900 AND 2100),
    price            REAL    NOT NULL DEFAULT 0 CHECK (price >= 0),
    summary          TEXT    NOT NULL DEFAULT '',
    total_copies     INTEGER NOT NULL DEFAULT 1 CHECK (total_copies >= 0),
    available_copies INTEGER NOT NULL DEFAULT 1
                     CHECK (available_copies >= 0 AND available_copies <= total_copies),
    shelf_location   TEXT    DEFAULT '',
    status           TEXT    NOT NULL DEFAULT 'available'
                     CHECK (status IN ('available', 'offline')),
    created_at       TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at       TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 图书—作者 多对多
CREATE TABLE IF NOT EXISTS book_author (
    book_id   INTEGER NOT NULL REFERENCES book(id) ON DELETE CASCADE,
    author_id INTEGER NOT NULL REFERENCES author(id) ON DELETE RESTRICT,
    seq       INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (book_id, author_id)
);

-- 用户（登录与角色）
CREATE TABLE IF NOT EXISTS user (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL CHECK (role IN ('admin', 'reader')),
    display_name  TEXT    NOT NULL,
    status        TEXT    NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'frozen')),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 读者档案（与 user 一对一；管理员也可以没有读者档案）
CREATE TABLE IF NOT EXISTS reader (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL UNIQUE REFERENCES user(id) ON DELETE CASCADE,
    card_no     TEXT    NOT NULL UNIQUE,
    name        TEXT    NOT NULL,
    phone       TEXT    DEFAULT '',
    email       TEXT    DEFAULT '',
    reader_type TEXT    NOT NULL DEFAULT 'student' CHECK (reader_type IN ('student', 'teacher')),
    max_borrow  INTEGER NOT NULL DEFAULT 5 CHECK (max_borrow BETWEEN 1 AND 20),
    credit      INTEGER NOT NULL DEFAULT 100 CHECK (credit BETWEEN 0 AND 100)
);

-- 借阅记录（业务流水）
CREATE TABLE IF NOT EXISTS borrow (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id     INTEGER NOT NULL REFERENCES book(id) ON DELETE RESTRICT,
    reader_id   INTEGER NOT NULL REFERENCES reader(id) ON DELETE RESTRICT,
    borrow_date TEXT    NOT NULL,
    due_date    TEXT    NOT NULL,
    return_date TEXT,
    renew_count INTEGER NOT NULL DEFAULT 0 CHECK (renew_count BETWEEN 0 AND 2),
    status      TEXT    NOT NULL DEFAULT 'borrowed'
                CHECK (status IN ('borrowed', 'returned', 'lost')),
    fine        REAL    NOT NULL DEFAULT 0 CHECK (fine >= 0),
    operator_id INTEGER REFERENCES user(id) ON DELETE SET NULL
);

-- 审计日志（关键业务动作留痕，配合事务写入）
CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER REFERENCES user(id) ON DELETE SET NULL,
    action     TEXT    NOT NULL,
    entity     TEXT    NOT NULL,
    entity_id  INTEGER,
    detail     TEXT    DEFAULT '',
    created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 向量索引同步状态（业务库与 SeekDB 的一致性台账）
CREATE TABLE IF NOT EXISTS book_index (
    book_id      INTEGER PRIMARY KEY REFERENCES book(id) ON DELETE CASCADE,
    content_hash TEXT    NOT NULL,
    indexed_at   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- ---------------- 索引设计 ----------------
-- 按书名精确/前缀查询、排序
CREATE INDEX IF NOT EXISTS idx_book_title        ON book(title);
-- 按类别浏览与类别统计
CREATE INDEX IF NOT EXISTS idx_book_category     ON book(category_id);
-- 检索结果按“在架且可借”过滤（覆盖索引，避免回表）
CREATE INDEX IF NOT EXISTS idx_book_status_avail ON book(status, available_copies);
-- 读者查自己的借阅（reader_id + 状态）
CREATE INDEX IF NOT EXISTS idx_borrow_reader_status ON borrow(reader_id, status);
-- 还书时按 book + 状态定位未归还记录
CREATE INDEX IF NOT EXISTS idx_borrow_book_status   ON borrow(book_id, status);
-- 逾期统计：只索引未归还记录（部分索引，体积小）
CREATE INDEX IF NOT EXISTS idx_borrow_due_open      ON borrow(due_date) WHERE status = 'borrowed';
-- 审计按时间倒序
CREATE INDEX IF NOT EXISTS idx_audit_created        ON audit_log(created_at);

-- ---------------- 视图：多表关联的常用形态 ----------------
CREATE VIEW IF NOT EXISTS v_book_detail AS
SELECT b.id,
       b.isbn,
       b.title,
       b.category_id,
       c.name                                            AS category_name,
       b.publisher,
       b.publish_year,
       b.price,
       b.summary,
       b.total_copies,
       b.available_copies,
       b.shelf_location,
       b.status,
       (SELECT GROUP_CONCAT(a.name, ' / ')
          FROM book_author ba
          JOIN author a ON a.id = ba.author_id
         WHERE ba.book_id = b.id)                        AS authors
FROM book b
JOIN category c ON c.id = b.category_id;

CREATE VIEW IF NOT EXISTS v_open_borrow AS
SELECT br.id,
       br.book_id,
       b.title,
       br.reader_id,
       r.name  AS reader_name,
       r.card_no,
       br.borrow_date,
       br.due_date,
       br.renew_count,
       julianday(date('now', 'localtime')) - julianday(br.due_date) AS overdue_days
FROM borrow br
JOIN book   b ON b.id = br.book_id
JOIN reader r ON r.id = br.reader_id
WHERE br.status = 'borrowed';
