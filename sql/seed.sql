-- 由 scripts/make_seed.py 生成，请勿手工修改
PRAGMA foreign_keys = ON;

-- 类别
INSERT INTO category (name, description) VALUES ('计算机与人工智能', '算法、机器学习、数据库与系统类');
INSERT INTO category (name, description) VALUES ('科幻文学', '科学幻想、未来社会与太空题材');
INSERT INTO category (name, description) VALUES ('计算机系统', '体系结构、操作系统与底层实现');
INSERT INTO category (name, description) VALUES ('文学小说', '中外长篇小说与短篇集');
INSERT INTO category (name, description) VALUES ('历史与人文', '历史、社会与人类文明');
INSERT INTO category (name, description) VALUES ('经济管理', '经济学、管理学与商业分析');
INSERT INTO category (name, description) VALUES ('数学', '代数、分析与概率统计');
INSERT INTO category (name, description) VALUES ('科学科普', '物理、天文与科学史');

-- 作者
INSERT INTO author (name, country, bio) VALUES ('刘慈欣', '中国', '科幻作家，《三体》作者');
INSERT INTO author (name, country, bio) VALUES ('阿西莫夫', '美国', '科幻黄金时代代表作家');
INSERT INTO author (name, country, bio) VALUES ('弗兰克·赫伯特', '美国', '《沙丘》作者');
INSERT INTO author (name, country, bio) VALUES ('特德·姜', '美国', '华裔科幻作家');
INSERT INTO author (name, country, bio) VALUES ('威廉·吉布森', '美国', '赛博朋克奠基人');
INSERT INTO author (name, country, bio) VALUES ('斯图尔特·罗素', '美国', '人工智能研究者');
INSERT INTO author (name, country, bio) VALUES ('彼得·诺维格', '美国', '人工智能教材作者');
INSERT INTO author (name, country, bio) VALUES ('伊恩·古德费洛', '加拿大', '深度学习研究者');
INSERT INTO author (name, country, bio) VALUES ('周志华', '中国', '机器学习学者');
INSERT INTO author (name, country, bio) VALUES ('兰德尔·布莱恩特', '美国', '计算机系统教材作者');
INSERT INTO author (name, country, bio) VALUES ('亚伯拉罕·西尔伯沙茨', '美国', '数据库系统教材作者');
INSERT INTO author (name, country, bio) VALUES ('余华', '中国', '当代作家');
INSERT INTO author (name, country, bio) VALUES ('加西亚·马尔克斯', '哥伦比亚', '魔幻现实主义作家');
INSERT INTO author (name, country, bio) VALUES ('路遥', '中国', '当代作家');
INSERT INTO author (name, country, bio) VALUES ('黄仁宇', '美国', '历史学家');
INSERT INTO author (name, country, bio) VALUES ('尤瓦尔·赫拉利', '以色列', '历史学者');
INSERT INTO author (name, country, bio) VALUES ('曼昆', '美国', '经济学家');
INSERT INTO author (name, country, bio) VALUES ('谢尔登·阿克斯勒', '美国', '数学教材作者');
INSERT INTO author (name, country, bio) VALUES ('史蒂芬·霍金', '英国', '理论物理学家');
INSERT INTO author (name, country, bio) VALUES ('曹天元', '中国', '科普作家');

-- 用户（管理员 1 个 + 读者 6 个，密码均为 123456）
INSERT INTO user (username, password_hash, role, display_name) VALUES ('admin', 'pbkdf2$120000$library-demo$012a512665afa6bf01e7241af7f78c60b6d03c0a2e5f14e820d62a5216c75c0f', 'admin', '图书馆管理员');
INSERT INTO user (username, password_hash, role, display_name) VALUES ('reader01', 'pbkdf2$120000$library-demo$012a512665afa6bf01e7241af7f78c60b6d03c0a2e5f14e820d62a5216c75c0f', 'reader', '李明');
INSERT INTO user (username, password_hash, role, display_name) VALUES ('reader02', 'pbkdf2$120000$library-demo$012a512665afa6bf01e7241af7f78c60b6d03c0a2e5f14e820d62a5216c75c0f', 'reader', '王芳');
INSERT INTO user (username, password_hash, role, display_name) VALUES ('reader03', 'pbkdf2$120000$library-demo$012a512665afa6bf01e7241af7f78c60b6d03c0a2e5f14e820d62a5216c75c0f', 'reader', '张伟');
INSERT INTO user (username, password_hash, role, display_name) VALUES ('reader04', 'pbkdf2$120000$library-demo$012a512665afa6bf01e7241af7f78c60b6d03c0a2e5f14e820d62a5216c75c0f', 'reader', '陈静');
INSERT INTO user (username, password_hash, role, display_name) VALUES ('reader05', 'pbkdf2$120000$library-demo$012a512665afa6bf01e7241af7f78c60b6d03c0a2e5f14e820d62a5216c75c0f', 'reader', '赵磊');
INSERT INTO user (username, password_hash, role, display_name) VALUES ('reader06', 'pbkdf2$120000$library-demo$012a512665afa6bf01e7241af7f78c60b6d03c0a2e5f14e820d62a5216c75c0f', 'reader', '孙悦');

-- 读者档案（user_id 依次为 2..7）
INSERT INTO reader (user_id, card_no, name, phone, email, reader_type, max_borrow, credit) VALUES (2, 'R2026001', '李明', '13800000001', 'liming@example.com', 'student', 5, 100);
INSERT INTO reader (user_id, card_no, name, phone, email, reader_type, max_borrow, credit) VALUES (3, 'R2026002', '王芳', '13800000002', 'wangfang@example.com', 'student', 5, 100);
INSERT INTO reader (user_id, card_no, name, phone, email, reader_type, max_borrow, credit) VALUES (4, 'R2026003', '张伟', '13800000003', 'zhangwei@example.com', 'student', 3, 92);
INSERT INTO reader (user_id, card_no, name, phone, email, reader_type, max_borrow, credit) VALUES (5, 'R2026004', '陈静', '13800000004', 'chenjing@example.com', 'teacher', 10, 100);
INSERT INTO reader (user_id, card_no, name, phone, email, reader_type, max_borrow, credit) VALUES (6, 'R2026005', '赵磊', '13800000005', 'zhaolei@example.com', 'student', 5, 100);
INSERT INTO reader (user_id, card_no, name, phone, email, reader_type, max_borrow, credit) VALUES (7, 'R2026006', '孙悦', '13800000006', 'sunyue@example.com', 'student', 5, 88);

-- 图书
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787536692930', '三体', 2, '重庆出版社', 2008, 23.00, '地球文明与三体文明的信息交流与生死搏杀，涉及人类面对外星文明时的社会结构、技术爆炸与黑暗森林法则。', 4, 4, 'C-01-01');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787536692947', '球状闪电', 2, '重庆出版社', 2005, 28.00, '以球状闪电这一物理现象为线索的科幻小说，探讨量子世界、科学研究伦理与个人命运。', 3, 3, 'C-01-02');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787536693968', '银河帝国：基地', 2, '天地出版社', 2012, 45.00, '银河帝国衰落之际，心理史学家建立基地以缩短黑暗时代，讨论文明、预测科学与政治博弈。', 3, 3, 'C-01-03');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787539963189', '沙丘', 2, '江苏凤凰文艺出版社', 2017, 68.00, '沙漠行星上的家族兴衰与生态政治，涉及宗教、资源争夺与人类对极端环境的适应。', 2, 2, 'C-01-04');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787539963196', '神经漫游者', 2, '江苏凤凰文艺出版社', 2017, 49.00, '赛博朋克经典，描绘网络空间、人工智能与人体改造交织的未来社会。', 2, 2, 'C-01-05');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787539963202', '你一生的故事', 2, '译林出版社', 2019, 42.00, '以语言学与时间感知为核心的科幻短篇集，讨论语言如何塑造思维与命运。', 3, 3, 'C-01-06');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787111639350', '人工智能：现代方法', 1, '机械工业出版社', 2022, 168.00, '人工智能经典教材，覆盖搜索、知识表示、机器学习、自然语言处理与智能体设计。', 3, 3, 'A-01-01');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787115470980', '深度学习', 1, '人民邮电出版社', 2017, 128.00, '深度学习基础与前沿，包括神经网络、卷积网络、循环网络、生成模型与优化方法。', 2, 2, 'A-01-02');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787302423287', '机器学习', 1, '清华大学出版社', 2016, 88.00, '西瓜书，系统讲解监督学习、无监督学习、集成学习与模型评估。', 4, 4, 'A-01-03');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787111544937', '深入理解计算机系统', 3, '机械工业出版社', 2016, 139.00, '从程序员视角讲解计算机系统：数据表示、汇编、处理器、存储层次、链接、异常控制流与并发。', 3, 3, 'A-02-01');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787111407010', '数据库系统概念', 3, '机械工业出版社', 2013, 99.00, '数据库系统经典教材，涵盖关系模型、SQL、事务、并发控制、恢复与索引结构。', 3, 3, 'A-02-02');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787111641247', '操作系统导论', 3, '机械工业出版社', 2019, 89.00, '以虚拟化、并发与持久化三条主线讲解操作系统原理与实现。', 2, 2, 'A-02-03');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787506365437', '活着', 4, '作家出版社', 2012, 28.00, '通过农民福贵的一生，呈现中国近现代历史变迁中的个体命运与生存韧性。', 5, 5, 'B-01-01');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787544253994', '百年孤独', 4, '南海出版公司', 2011, 39.50, '布恩迪亚家族七代人的兴衰，魔幻现实主义代表作，讨论孤独、时间与历史循环。', 3, 3, 'B-01-02');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787530216781', '平凡的世界', 4, '北京十月文艺出版社', 2017, 108.00, '以孙少安、孙少平兄弟为中心，展现改革开放时期普通人的奋斗与选择。', 4, 4, 'B-01-03');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787108009821', '万历十五年', 5, '生活·读书·新知三联书店', 1997, 18.00, '以 1587 年为切面，分析明代政治制度、官僚体系与人物命运的关系。', 3, 3, 'B-02-01');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787508647357', '人类简史', 5, '中信出版社', 2014, 68.00, '从认知革命、农业革命到科学革命，讨论人类社会的形成、宗教、帝国与未来。', 4, 4, 'B-02-02');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787301256909', '经济学原理', 6, '北京大学出版社', 2015, 88.00, '微观与宏观经济学入门，讲解供求、市场结构、货币政策与经济增长。', 3, 3, 'B-03-01');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787111585237', '线性代数应该这样学', 7, '机械工业出版社', 2018, 59.00, '以向量空间与线性映射为主线讲解线性代数，强调证明与几何直觉。', 2, 2, 'A-03-01');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787535732309', '时间简史', 8, '湖南科学技术出版社', 2010, 45.00, '介绍宇宙起源、黑洞、时间箭头与量子引力，面向大众的物理学读物。', 4, 4, 'C-02-01');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787535732316', '上帝掷骰子吗', 8, '北京联合出版公司', 2013, 49.80, '量子物理发展史，讲述从普朗克到量子信息时代的科学争论。', 3, 3, 'C-02-02');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787115470997', '统计学习方法', 1, '清华大学出版社', 2019, 78.00, '统计学习的基本方法：感知机、K 近邻、朴素贝叶斯、决策树、支持向量机与提升方法。', 2, 2, 'A-01-04');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787121310928', '推荐系统实践', 1, '电子工业出版社', 2012, 59.00, '推荐系统工程实践，涵盖协同过滤、特征工程、冷启动与在线评估。', 2, 2, 'A-01-05');
INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, total_copies, available_copies, shelf_location) VALUES ('9787532776771', '沙丘之子', 2, '江苏凤凰文艺出版社', 2019, 62.00, '《沙丘》续作，延续厄拉科斯星球的生态与政治叙事。', 1, 1, 'C-01-07');

-- 图书—作者
INSERT INTO book_author (book_id, author_id, seq) VALUES (1, 1, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (2, 1, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (3, 2, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (4, 3, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (5, 5, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (6, 4, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (7, 6, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (7, 7, 2);
INSERT INTO book_author (book_id, author_id, seq) VALUES (8, 8, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (9, 9, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (10, 10, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (11, 11, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (12, 10, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (13, 12, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (14, 13, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (15, 14, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (16, 15, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (17, 16, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (18, 17, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (19, 18, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (20, 19, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (21, 20, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (22, 9, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (23, 9, 1);
INSERT INTO book_author (book_id, author_id, seq) VALUES (24, 3, 1);

-- 借阅记录（borrow_date 相对当天生成，便于演示逾期）
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (1, 1, '2026-10-23', '2026-11-22', '2026-11-20', 0, 'returned', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (1, 2, '2026-11-12', '2026-12-12', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (1, 3, '2026-09-23', '2026-10-23', '2026-10-25', 0, 'returned', 0.40, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (2, 1, '2026-08-04', '2026-09-03', '2026-08-29', 0, 'returned', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (3, 4, '2026-10-28', '2026-11-27', NULL, 1, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (4, 2, '2026-11-17', '2026-12-17', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (5, 3, '2026-11-27', '2026-12-27', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (6, 5, '2026-05-16', '2026-06-15', '2026-06-20', 0, 'returned', 1.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (7, 4, '2026-11-07', '2026-12-07', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (8, 6, '2026-02-05', '2026-03-07', '2026-03-07', 0, 'returned', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (9, 1, '2026-10-03', '2026-11-02', '2026-11-04', 0, 'returned', 0.40, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (9, 3, '2026-11-22', '2026-12-22', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (10, 5, '2026-09-03', '2026-10-03', '2026-10-08', 0, 'returned', 1.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (11, 6, '2026-10-18', '2026-11-17', '2026-11-18', 0, 'returned', 0.20, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (12, 2, '2026-11-24', '2026-12-24', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (13, 4, '2026-07-05', '2026-08-04', '2026-08-06', 0, 'returned', 0.40, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (14, 1, '2026-10-30', '2026-11-29', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (15, 5, '2026-09-23', '2026-10-23', '2026-10-30', 0, 'returned', 1.40, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (16, 3, '2026-10-08', '2026-11-07', NULL, 2, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (17, 6, '2025-10-28', '2025-11-27', '2025-12-07', 0, 'returned', 2.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (18, 4, '2026-05-06', '2026-06-05', '2026-06-05', 0, 'returned', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (19, 2, '2026-11-20', '2026-12-20', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (20, 1, '2026-08-29', '2026-09-28', '2026-10-03', 0, 'returned', 1.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (21, 5, '2026-11-06', '2026-12-06', NULL, 0, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (22, 6, '2026-02-05', '2026-03-07', '2026-03-02', 0, 'returned', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (23, 3, '2026-09-28', '2026-10-28', '2026-10-27', 0, 'returned', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (24, 4, '2026-10-23', '2026-11-22', NULL, 0, 'lost', 64.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (2, 5, '2026-09-13', '2026-10-13', '2026-10-13', 0, 'returned', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (6, 2, '2026-11-14', '2026-12-14', NULL, 1, 'borrowed', 0.00, 1);
INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, status, fine, operator_id) VALUES (11, 1, '2026-07-25', '2026-08-24', '2026-08-23', 0, 'returned', 0.00, 1);

-- 按在借数量回写可借数（保证 available = total - 在借）
UPDATE book SET available_copies = total_copies - 1 WHERE id = 1;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 3;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 4;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 5;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 7;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 9;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 12;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 14;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 16;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 19;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 21;
UPDATE book SET available_copies = total_copies - 1 WHERE id = 6;
UPDATE book SET available_copies = 0 WHERE id = 24;
UPDATE book SET status = 'offline' WHERE id IN (22, 23);

