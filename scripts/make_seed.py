"""生成 sql/seed.sql（可重复生成，固定种子数据）。

用法：
    python scripts/make_seed.py
"""
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.security import hash_password  # noqa: E402

TODAY = date.today()

CATEGORIES = [
    ("计算机与人工智能", "算法、机器学习、数据库与系统类"),
    ("科幻文学", "科学幻想、未来社会与太空题材"),
    ("计算机系统", "体系结构、操作系统与底层实现"),
    ("文学小说", "中外长篇小说与短篇集"),
    ("历史与人文", "历史、社会与人类文明"),
    ("经济管理", "经济学、管理学与商业分析"),
    ("数学", "代数、分析与概率统计"),
    ("科学科普", "物理、天文与科学史"),
]

AUTHORS = [
    ("刘慈欣", "中国", "科幻作家，《三体》作者"),
    ("阿西莫夫", "美国", "科幻黄金时代代表作家"),
    ("弗兰克·赫伯特", "美国", "《沙丘》作者"),
    ("特德·姜", "美国", "华裔科幻作家"),
    ("威廉·吉布森", "美国", "赛博朋克奠基人"),
    ("斯图尔特·罗素", "美国", "人工智能研究者"),
    ("彼得·诺维格", "美国", "人工智能教材作者"),
    ("伊恩·古德费洛", "加拿大", "深度学习研究者"),
    ("周志华", "中国", "机器学习学者"),
    ("兰德尔·布莱恩特", "美国", "计算机系统教材作者"),
    ("亚伯拉罕·西尔伯沙茨", "美国", "数据库系统教材作者"),
    ("余华", "中国", "当代作家"),
    ("加西亚·马尔克斯", "哥伦比亚", "魔幻现实主义作家"),
    ("路遥", "中国", "当代作家"),
    ("黄仁宇", "美国", "历史学家"),
    ("尤瓦尔·赫拉利", "以色列", "历史学者"),
    ("曼昆", "美国", "经济学家"),
    ("谢尔登·阿克斯勒", "美国", "数学教材作者"),
    ("史蒂芬·霍金", "英国", "理论物理学家"),
    ("曹天元", "中国", "科普作家"),
]

# (isbn, title, category_index, [author_index...], publisher, year, price, copies, shelf, summary)
BOOKS = [
    ("9787536692930", "三体", 1, [0], "重庆出版社", 2008, 23.00, 4, "C-01-01",
     "地球文明与三体文明的信息交流与生死搏杀，涉及人类面对外星文明时的社会结构、技术爆炸与黑暗森林法则。"),
    ("9787536692947", "球状闪电", 1, [0], "重庆出版社", 2005, 28.00, 3, "C-01-02",
     "以球状闪电这一物理现象为线索的科幻小说，探讨量子世界、科学研究伦理与个人命运。"),
    ("9787536693968", "银河帝国：基地", 1, [1], "天地出版社", 2012, 45.00, 3, "C-01-03",
     "银河帝国衰落之际，心理史学家建立基地以缩短黑暗时代，讨论文明、预测科学与政治博弈。"),
    ("9787539963189", "沙丘", 1, [2], "江苏凤凰文艺出版社", 2017, 68.00, 2, "C-01-04",
     "沙漠行星上的家族兴衰与生态政治，涉及宗教、资源争夺与人类对极端环境的适应。"),
    ("9787539963196", "神经漫游者", 1, [4], "江苏凤凰文艺出版社", 2017, 49.00, 2, "C-01-05",
     "赛博朋克经典，描绘网络空间、人工智能与人体改造交织的未来社会。"),
    ("9787539963202", "你一生的故事", 1, [3], "译林出版社", 2019, 42.00, 3, "C-01-06",
     "以语言学与时间感知为核心的科幻短篇集，讨论语言如何塑造思维与命运。"),
    ("9787111639350", "人工智能：现代方法", 0, [5, 6], "机械工业出版社", 2022, 168.00, 3, "A-01-01",
     "人工智能经典教材，覆盖搜索、知识表示、机器学习、自然语言处理与智能体设计。"),
    ("9787115470980", "深度学习", 0, [7], "人民邮电出版社", 2017, 128.00, 2, "A-01-02",
     "深度学习基础与前沿，包括神经网络、卷积网络、循环网络、生成模型与优化方法。"),
    ("9787302423287", "机器学习", 0, [8], "清华大学出版社", 2016, 88.00, 4, "A-01-03",
     "西瓜书，系统讲解监督学习、无监督学习、集成学习与模型评估。"),
    ("9787111544937", "深入理解计算机系统", 2, [9], "机械工业出版社", 2016, 139.00, 3, "A-02-01",
     "从程序员视角讲解计算机系统：数据表示、汇编、处理器、存储层次、链接、异常控制流与并发。"),
    ("9787111407010", "数据库系统概念", 2, [10], "机械工业出版社", 2013, 99.00, 3, "A-02-02",
     "数据库系统经典教材，涵盖关系模型、SQL、事务、并发控制、恢复与索引结构。"),
    ("9787111641247", "操作系统导论", 2, [9], "机械工业出版社", 2019, 89.00, 2, "A-02-03",
     "以虚拟化、并发与持久化三条主线讲解操作系统原理与实现。"),
    ("9787506365437", "活着", 3, [11], "作家出版社", 2012, 28.00, 5, "B-01-01",
     "通过农民福贵的一生，呈现中国近现代历史变迁中的个体命运与生存韧性。"),
    ("9787544253994", "百年孤独", 3, [12], "南海出版公司", 2011, 39.50, 3, "B-01-02",
     "布恩迪亚家族七代人的兴衰，魔幻现实主义代表作，讨论孤独、时间与历史循环。"),
    ("9787530216781", "平凡的世界", 3, [13], "北京十月文艺出版社", 2017, 108.00, 4, "B-01-03",
     "以孙少安、孙少平兄弟为中心，展现改革开放时期普通人的奋斗与选择。"),
    ("9787108009821", "万历十五年", 4, [14], "生活·读书·新知三联书店", 1997, 18.00, 3, "B-02-01",
     "以 1587 年为切面，分析明代政治制度、官僚体系与人物命运的关系。"),
    ("9787508647357", "人类简史", 4, [15], "中信出版社", 2014, 68.00, 4, "B-02-02",
     "从认知革命、农业革命到科学革命，讨论人类社会的形成、宗教、帝国与未来。"),
    ("9787301256909", "经济学原理", 5, [16], "北京大学出版社", 2015, 88.00, 3, "B-03-01",
     "微观与宏观经济学入门，讲解供求、市场结构、货币政策与经济增长。"),
    ("9787111585237", "线性代数应该这样学", 6, [17], "机械工业出版社", 2018, 59.00, 2, "A-03-01",
     "以向量空间与线性映射为主线讲解线性代数，强调证明与几何直觉。"),
    ("9787535732309", "时间简史", 7, [18], "湖南科学技术出版社", 2010, 45.00, 4, "C-02-01",
     "介绍宇宙起源、黑洞、时间箭头与量子引力，面向大众的物理学读物。"),
    ("9787535732316", "上帝掷骰子吗", 7, [19], "北京联合出版公司", 2013, 49.80, 3, "C-02-02",
     "量子物理发展史，讲述从普朗克到量子信息时代的科学争论。"),
    ("9787115470997", "统计学习方法", 0, [8], "清华大学出版社", 2019, 78.00, 2, "A-01-04",
     "统计学习的基本方法：感知机、K 近邻、朴素贝叶斯、决策树、支持向量机与提升方法。"),
    ("9787121310928", "推荐系统实践", 0, [8], "电子工业出版社", 2012, 59.00, 2, "A-01-05",
     "推荐系统工程实践，涵盖协同过滤、特征工程、冷启动与在线评估。"),
    ("9787532776771", "沙丘之子", 1, [2], "江苏凤凰文艺出版社", 2019, 62.00, 1, "C-01-07",
     "《沙丘》续作，延续厄拉科斯星球的生态与政治叙事。"),
]

READERS = [
    ("R2026001", "李明", "student", 5, 100, "13800000001", "liming@example.com"),
    ("R2026002", "王芳", "student", 5, 100, "13800000002", "wangfang@example.com"),
    ("R2026003", "张伟", "student", 3, 92, "13800000003", "zhangwei@example.com"),
    ("R2026004", "陈静", "teacher", 10, 100, "13800000004", "chenjing@example.com"),
    ("R2026005", "赵磊", "student", 5, 100, "13800000005", "zhaolei@example.com"),
    ("R2026006", "孙悦", "student", 5, 88, "13800000006", "sunyue@example.com"),
]


def q(value):
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def main():
    lines = ["-- 由 scripts/make_seed.py 生成，请勿手工修改", "PRAGMA foreign_keys = ON;", ""]
    lines.append("-- 类别")
    for name, desc in CATEGORIES:
        lines.append(f"INSERT INTO category (name, description) VALUES ({q(name)}, {q(desc)});")
    lines.append("")
    lines.append("-- 作者")
    for name, country, bio in AUTHORS:
        lines.append(
            f"INSERT INTO author (name, country, bio) VALUES ({q(name)}, {q(country)}, {q(bio)});")
    lines.append("")

    lines.append("-- 用户（管理员 1 个 + 读者 6 个，密码均为 123456）")
    pwd = hash_password("123456", salt="library-demo")  # 固定盐，便于种子可重复
    lines.append(
        "INSERT INTO user (username, password_hash, role, display_name) VALUES "
        f"({q('admin')}, {q(pwd)}, 'admin', {q('图书馆管理员')});")
    for i, (card, name, rtype, maxb, credit, phone, email) in enumerate(READERS, start=1):
        lines.append(
            "INSERT INTO user (username, password_hash, role, display_name) VALUES "
            f"({q('reader0' + str(i))}, {q(pwd)}, 'reader', {q(name)});")
    lines.append("")

    lines.append("-- 读者档案（user_id 依次为 2..7）")
    for i, (card, name, rtype, maxb, credit, phone, email) in enumerate(READERS, start=1):
        lines.append(
            "INSERT INTO reader (user_id, card_no, name, phone, email, reader_type, max_borrow, credit) "
            f"VALUES ({i + 1}, {q(card)}, {q(name)}, {q(phone)}, {q(email)}, {q(rtype)}, {maxb}, {credit});")
    lines.append("")

    lines.append("-- 图书")
    for isbn, title, cidx, aids, pub, year, price, copies, shelf, summary in BOOKS:
        lines.append(
            "INSERT INTO book (isbn, title, category_id, publisher, publish_year, price, summary, "
            "total_copies, available_copies, shelf_location) VALUES "
            f"({q(isbn)}, {q(title)}, {cidx + 1}, {q(pub)}, {year}, {price:.2f}, {q(summary)}, "
            f"{copies}, {copies}, {q(shelf)});")
    lines.append("")

    lines.append("-- 图书—作者")
    for bidx, (isbn, title, cidx, aids, pub, year, price, copies, shelf, summary) in enumerate(BOOKS, start=1):
        for seq, aidx in enumerate(aids, start=1):
            lines.append(
                f"INSERT INTO book_author (book_id, author_id, seq) VALUES ({bidx}, {aidx + 1}, {seq});")
    lines.append("")

    # 借阅历史：(book_id, reader_id, 借出天数前, 状态, 归还距今天数前或 None, 续借次数)
    borrows = [
        (1, 1, 40, "returned", 12, 0),
        (1, 2, 20, "borrowed", None, 0),
        (1, 3, 70, "returned", 38, 0),
        (2, 1, 120, "returned", 95, 0),
        (3, 4, 35, "borrowed", None, 1),
        (4, 2, 15, "borrowed", None, 0),
        (5, 3, 5, "borrowed", None, 0),
        (6, 5, 200, "returned", 165, 0),
        (7, 4, 25, "borrowed", None, 0),
        (8, 6, 300, "returned", 270, 0),
        (9, 1, 60, "returned", 28, 0),
        (9, 3, 10, "borrowed", None, 0),
        (10, 5, 90, "returned", 55, 0),
        (11, 6, 45, "returned", 14, 0),
        (12, 2, 8, "borrowed", None, 0),
        (13, 4, 150, "returned", 118, 0),
        (14, 1, 33, "borrowed", None, 0),
        (15, 5, 70, "returned", 33, 0),
        (16, 3, 55, "borrowed", None, 2),
        (17, 6, 400, "returned", 360, 0),
        (18, 4, 210, "returned", 180, 0),
        (19, 2, 12, "borrowed", None, 0),
        (20, 1, 95, "returned", 60, 0),
        (21, 5, 26, "borrowed", None, 0),
        (22, 6, 300, "returned", 275, 0),
        (23, 3, 65, "returned", 36, 0),
        (24, 4, 40, "lost", None, 0),
        (2, 5, 80, "returned", 50, 0),
        (6, 2, 18, "borrowed", None, 1),
        (11, 1, 130, "returned", 101, 0),
    ]
    lines.append("-- 借阅记录（borrow_date 相对当天生成，便于演示逾期）")
    open_by_book = {}
    for book_id, reader_id, days_ago, status, returned_days_ago, renew in borrows:
        bdate = TODAY - timedelta(days=days_ago)
        due = bdate + timedelta(days=30)
        rdate = "NULL" if returned_days_ago is None else q((TODAY - timedelta(days=returned_days_ago)).isoformat())
        fine = 0.0
        if status == "lost":
            price = BOOKS[book_id - 1][6]
            overdue = max(0, (TODAY - due).days)
            fine = round(price + overdue * 0.2, 2)
        elif status == "returned" and returned_days_ago is not None:
            ret = TODAY - timedelta(days=returned_days_ago)
            overdue = max(0, (ret - due).days)
            fine = round(overdue * 0.2, 2)
        lines.append(
            "INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, return_date, renew_count, "
            "status, fine, operator_id) VALUES "
            f"({book_id}, {reader_id}, {q(bdate.isoformat())}, {q(due.isoformat())}, {rdate}, "
            f"{renew}, {q(status)}, {fine:.2f}, 1);")
        if status == "borrowed":
            open_by_book[book_id] = open_by_book.get(book_id, 0) + 1
    lines.append("")

    lines.append("-- 按在借数量回写可借数（保证 available = total - 在借）")
    for book_id, cnt in open_by_book.items():
        lines.append(f"UPDATE book SET available_copies = total_copies - {cnt} WHERE id = {book_id};")
    lines.append("UPDATE book SET available_copies = 0 WHERE id = 24;")
    lines.append("UPDATE book SET status = 'offline' WHERE id IN (22, 23);")
    lines.append("")

    out = ROOT / "sql" / "seed.sql"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"written {out} ({len(lines)} lines)")
    print(f"books={len(BOOKS)} readers={len(READERS)} borrows={len(borrows)}")


if __name__ == "__main__":
    main()
