# 智能图书馆管理系统（SeekDB × SQLite × Flask）

数据库系统课程「数智系统综合应用实验」阶段三题目一：**基于 SeekDB 的智能图书馆管理系统**。

系统用 **SQLite 承担业务数据与事务**，用 **SeekDB（pyseekdb 嵌入式）承担图书语义向量索引**，BGE 中文小模型负责把图书文本编码成 512 维向量。关系表是唯一的事实来源，向量库只保存 `book_id` 与向量，检索结果一律回关系表补齐馆藏、价格、可借状态。

- 9 张业务表、7 个索引、2 个视图
- 两类角色（管理员 / 读者）、服务端权限与归属校验
- 借书、还书、续借、丢失赔偿全部在 `BEGIN IMMEDIATE` 显式事务中完成，并写审计日志
- 自然语言找书、图书详情相似推荐、向量索引自动同步与对账
- 20 个 pytest 用例覆盖权限、事务、异常与检索一致性

---

## 1. 快速开始

### 1.1 环境要求

| 项目 | 要求 |
| --- | --- |
| Python | 3.10+（开发验证用 3.12.3） |
| 依赖 | Flask 3.x、pyseekdb 1.4.0.post1、sentence-transformers 6.1.0、numpy、pytest |
| 模型 | 本地 BAAI/bge-small-zh-v1.5（512 维），默认 `~/seekdb-labs/models/bge-small-zh-v1.5` |
| 数据库 | 无需安装服务器：SQLite 为 Python 内置，SeekDB 为嵌入式库 |

安装依赖（建议在虚拟环境中）：

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

模型目录可用 `LIB_BGE_PATH` 指定；没有模型时业务功能仍可运行，只有“智能找书/相似推荐”会提示不可用。

### 1.2 初始化数据与向量索引

```bash
python scripts/init_db.py --reset     # 建表 + 导入 24 本图书、6 位读者、30 条借阅流水
python scripts/build_index.py         # 生成 24 条图书向量并写入 SeekDB
```

`--reset` 会删除旧的业务库与向量库后重建；不加该参数时，空库才导入种子数据，避免覆盖演示中产生的借阅记录。

### 1.3 启动

```bash
python run.py
```

浏览器打开 <http://127.0.0.1:5000>。

也可以直接双击项目根目录的 `启动系统.bat`（在 WSL Ubuntu-24.04 中调用 `scripts/start.sh` 启动）。

> **在 VSCode 中运行（重要）**
>
> 依赖和 BGE 模型都装在 WSL 的 `~/seekdb-labs/lab3/.venv` 里，Windows 自带的 Python 没有 pyseekdb/torch。若直接用 Windows Python 运行 `run.py`，会报 `ModuleNotFoundError: No module named 'pyseekdb'`。
>
> 正确做法：VSCode 按 `F1` → `WSL: Reopen Folder in WSL` → 打开 `智能图书馆系统` 目录 → `Python: Select Interpreter` 选择 `/home/skd35/seekdb-labs/lab3/.venv/bin/python` → 再运行 `run.py`。
>
> 或者不重开窗口，在 VSCode 终端里执行：
>
> ```bash
> wsl -d Ubuntu-24.04 --cd "C:\Users\skd35\Desktop\数据库项目\智能图书馆系统" bash scripts/start.sh
> ```

| 账号 | 密码 | 角色 | 说明 |
| --- | --- | --- | --- |
| `admin` | `123456` | 管理员 | 统计、图书维护、代办借还、读者冻结、索引重建、审计 |
| `reader01` | `123456` | 读者 | 李明，在借 1 本 |
| `reader02` | `123456` | 读者 | 王芳，已借满 5 本，用于演示借阅上限 |
| `reader03` | `123456` | 读者 | 张伟，在借 3 本且有一本逾期，用于演示续借/罚金 |
| `reader04`~`reader06` | `123456` | 读者 | 陈静（教师，上限 10 本）、赵磊、孙悦 |

### 1.4 运行测试

```bash
python -m pytest tests -v
```

20 个用例全部通过（约 10 秒），覆盖登录跳转、角色隔离、超借、重复借、冻结账号、重复归还、越权归还、逾期罚金、续借上限、丢失赔偿、馆藏下限、ISBN 校验、语义检索与向量一致性。

---

## 2. 目录结构

```
智能图书馆系统/
├── app/
│   ├── __init__.py            # 应用工厂、蓝图注册、403/404/500 处理
│   ├── config.py              # 路径、借阅规则、模型路径、向量参数
│   ├── db.py                  # 连接管理、BEGIN IMMEDIATE 事务、查询封装
│   ├── security.py            # pbkdf2 密码、会话、登录/角色装饰器、读者归属
│   ├── vector.py              # BGE 编码 + SeekDB 集合读写 + Top-K 检索
│   ├── services/library.py    # 全部业务规则与事务（借还、续借、丢失、CRUD、统计）
│   ├── routes/
│   │   ├── auth.py            # 登录、登出
│   │   ├── books.py           # 目录、详情、语义检索、我的借阅、借/还/续
│   │   └── admin.py           # 管理台、图书维护、代办借书、读者、审计、重建索引
│   ├── templates/             # 13 个 Jinja2 模板
│   └── static/style.css
├── sql/
│   ├── schema.sql             # 9 表 + 7 索引 + 2 视图
│   ├── seed.sql               # 由 scripts/make_seed.py 生成的种子数据
│   └── queries.sql            # 演示用 JOIN / 聚合 / 事务 SQL
├── scripts/
│   ├── make_seed.py           # 生成种子 SQL（借阅日期相对当天，保证总有逾期样本）
│   ├── init_db.py             # 建表 + 导入种子
│   ├── build_index.py         # 全量构建向量索引
│   └── sync_check.py          # 业务库与向量库对账（--fix 自动修复）
├── tests/test_app.py          # 20 个端到端用例
├── docs/                      # 需求、设计、功能、测试、演示材料与截图
├── data/                      # 运行期生成：library.db（业务库）
├── requirements.txt
└── run.py
```

> 向量库默认写入 `data/seekdb`。若在 WSL 中运行且项目位于 `/mnt/c/...`，SeekDB 嵌入式引擎无法在 DrvFs 上打开数据目录，程序会自动改用 `~/seekdb-labs/library_data/seekdb`；也可用 `LIB_VECTOR_DIR` 显式指定一个 Linux 原生路径。

---

## 3. 常用脚本

| 命令 | 作用 |
| --- | --- |
| `python scripts/make_seed.py` | 重新生成 `sql/seed.sql`（日期随当天滚动） |
| `python scripts/init_db.py --reset` | 清空并重建业务库、导入种子 |
| `python scripts/build_index.py` | 重建全部图书向量（管理台“重建向量索引”等价） |
| `python scripts/sync_check.py` | 检查缺向量、过期向量、孤儿向量 |
| `python scripts/sync_check.py --fix` | 按 `book_index` 台账自动补齐/删除 |
| `python -m pytest tests -v` | 运行测试 |

---

## 4. 设计要点

1. **关系库是事实来源**。图书、读者、借阅、日志全部在 SQLite；SeekDB 集合只存 `book_id + 文本 + 向量`，不使用 Collection metadata 代替关系模式。
2. **事务边界清晰**。借书 = 校验读者 → 校验上限/重复 → `UPDATE ... WHERE available_copies > 0` 并检查 `rowcount` → 插借阅 → 写审计，任一步失败整体回滚。
3. **一致性可对账**。`book_index` 记录每本书的 `content_hash`；图书增删改提交后同步向量并更新哈希，失败不阻塞业务，由 `sync_check.py` 或管理台重建修复。
4. **权限在服务端**。读者只能操作自己的借阅记录，管理员才能进入 `/admin/*`；伪造表单同样会被服务层拦截。
5. **可解释的检索**。查询侧加 BGE 指令前缀，图书侧不加；界面同时展示余弦相似度、L2 距离和馆藏状态，便于现场说明“向量负责召回、关系表负责业务”。

更完整的说明见 `docs/`：需求分析、数据库设计、功能说明、测试报告、演示与验收。
