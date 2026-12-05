import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _default_vector_dir() -> Path:
    """向量库目录默认放在 data/seekdb。

    注意：SeekDB 嵌入式引擎无法在 WSL 的 /mnt/c（DrvFs）上打开数据目录，
    因此在 WSL 中运行且项目位于 /mnt/ 下时，自动改用 Linux 原生路径，
    可用环境变量 LIB_VECTOR_DIR 覆盖。
    """
    env = os.environ.get("LIB_VECTOR_DIR")
    if env:
        return Path(env)
    base = BASE_DIR / "data" / "seekdb"
    if str(base).startswith("/mnt/"):
        return Path.home() / "seekdb-labs" / "library_data" / "seekdb"
    return base


class Config:
    SECRET_KEY = os.environ.get("LIB_SECRET_KEY", "library-demo-secret-2026")
    DB_PATH = Path(os.environ.get("LIB_DB_PATH", BASE_DIR / "data" / "library.db"))
    VECTOR_DIR = _default_vector_dir()
    VECTOR_DATABASE = "library"
    VECTOR_COLLECTION = "book_vectors"
    VECTOR_DIM = 512
    BGE_MODEL_PATH = Path(
        os.environ.get(
            "LIB_BGE_PATH",
            Path.home() / "seekdb-labs" / "models" / "bge-small-zh-v1.5",
        )
    )
    QUERY_INSTRUCTION = "为这个句子生成表示以用于检索相关文章："
    BORROW_DAYS = 30
    RENEW_DAYS = 30
    MAX_RENEW = 2
    FINE_PER_DAY = 0.2
    SEARCH_TOP_K = 20
