-- ============================================================
-- 演示用 SQL 集合：在 data/library.db 上执行
--   sqlite3 data/library.db < sql/queries.sql
-- 覆盖：多表 JOIN、聚合统计、视图、事务、约束验证
-- ============================================================

-- 1. 图书目录（book × category × book_author × author 四表 JOIN）
SELECT b.id, b.title, c.name AS category,
       (SELECT GROUP_CONCAT(a.name, ' / ')
          FROM book_author ba JOIN author a ON a.id = ba.author_id
         WHERE ba.book_id = b.id) AS authors,
       b.available_copies || '/' || b.total_copies AS stock
FROM book b
JOIN category c ON c.id = b.category_id
ORDER BY b.id;

-- 2. 借阅流水（borrow × book × reader，含逾期天数）
SELECT br.id, b.title, r.name AS reader, r.card_no,
       br.borrow_date, br.due_date, br.return_date,
       br.status, br.fine,
       CAST(julianday(date('now','localtime')) - julianday(br.due_date) AS INTEGER) AS overdue_days
FROM borrow br
JOIN book b   ON b.id = br.book_id
JOIN reader r ON r.id = br.reader_id
ORDER BY br.id DESC;

-- 3. 聚合：热门图书 Top 8
SELECT b.title, c.name AS category, COUNT(br.id) AS borrow_times
FROM borrow br
JOIN book b ON b.id = br.book_id
JOIN category c ON c.id = b.category_id
GROUP BY b.id
ORDER BY borrow_times DESC, b.id
LIMIT 8;

-- 4. 聚合：类别分布（LEFT JOIN 保留零借阅类别）
SELECT c.name,
       COUNT(DISTINCT b.id) AS book_kinds,
       COALESCE(SUM(b.total_copies), 0) AS copies,
       COUNT(br.id) AS borrow_times
FROM category c
LEFT JOIN book b    ON b.category_id = c.id
LEFT JOIN borrow br ON br.book_id = b.id
GROUP BY c.id
ORDER BY borrow_times DESC, c.name;

-- 5. 聚合：读者借阅排行
SELECT r.name, r.card_no, r.reader_type,
       COUNT(br.id) AS borrow_times,
       SUM(CASE WHEN br.status = 'borrowed' THEN 1 ELSE 0 END) AS open_count
FROM reader r
LEFT JOIN borrow br ON br.reader_id = r.id
GROUP BY r.id
ORDER BY borrow_times DESC;

-- 6. 视图：未归还借阅 + 逾期天数
SELECT * FROM v_open_borrow ORDER BY overdue_days DESC;

-- 7. 事务演示：借一本书（应扣库存、插记录、写审计，三者同时成功）
BEGIN IMMEDIATE;
UPDATE book SET available_copies = available_copies - 1
 WHERE id = 2 AND status = 'available' AND available_copies > 0;
-- 若上一步 rowcount = 1，再执行：
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, operator_id)
VALUES (2, 1, date('now','localtime'), date('now','localtime','+30 day'), 1);
INSERT INTO audit_log (user_id, action, entity, entity_id, detail)
VALUES (1, 'BORROW', 'borrow', last_insert_rowid(), 'demo');
COMMIT;

-- 8. 约束验证：可用数不能超过总数（应报 CHECK constraint failed）
-- UPDATE book SET available_copies = total_copies + 1 WHERE id = 1;

-- 9. 一致性检查：有图书但没有向量台账
SELECT b.id, b.title
FROM book b LEFT JOIN book_index bi ON bi.book_id = b.id
WHERE bi.book_id IS NULL;
