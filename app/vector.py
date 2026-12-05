"""SeekDB 向量检索封装。

职责边界：
  - BGE 只负责“文本 → 512 维向量”；
  - SeekDB 只负责“存向量、建 HNSW 索引、按 L2 距离取 Top-K”；
  - 业务字段（类别、馆藏、价格…）始终来自 SQLite 关系表，检索结果只带回 book_id。

一致性：book 表每次增删改后，由 services/library.py 在同一业务动作中调用
upsert_book()/delete_book()，并用 book_index 台账记录 content_hash，
scripts/sync_check.py 可按哈希对账并修复。
"""
import gc
import hashlib
from pathlib import Path

_MODEL = None
_CLIENT = None
_COLLECTION = None


def _config():
    from flask import current_app

    return current_app.config


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_book_text(book, authors: str, category: str) -> str:
    """参与向量化的文本：书名 + 作者 + 类别 + 简介，保证语义检索能覆盖主题。"""
    parts = [
        f"书名：{book['title']}",
        f"作者：{authors or '未知'}",
        f"类别：{category or '未分类'}",
        f"简介：{book['summary'] or ''}",
    ]
    return "。".join(parts)


def _model():
    global _MODEL
    if _MODEL is None:
        # 延迟导入：没有安装向量依赖时，业务功能仍可启动，只有检索不可用
        from sentence_transformers import SentenceTransformer

        path = Path(_config()["BGE_MODEL_PATH"])
        if not path.exists():
            raise RuntimeError(f"找不到本地 BGE 模型：{path}")
        _MODEL = SentenceTransformer(str(path), device="cpu", local_files_only=True)
    return _MODEL


def encode(texts, is_query: bool = False):
    model = _model()
    instruction = _config()["QUERY_INSTRUCTION"] if is_query else ""
    inputs = [instruction + t for t in texts] if is_query else list(texts)
    return model.encode(
        inputs,
        batch_size=32,
        show_progress_bar=False,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )


def _collection():
    global _CLIENT, _COLLECTION
    if _COLLECTION is not None:
        return _COLLECTION
    # 延迟导入：导入本模块不要求环境里已装 pyseekdb
    import pyseekdb
    from pyseekdb import HNSWConfiguration

    cfg = _config()
    path = Path(cfg["VECTOR_DIR"])
    path.mkdir(parents=True, exist_ok=True)

    client = pyseekdb.Client(path=str(path), database=cfg["VECTOR_DATABASE"])
    try:
        collection = client.get_collection(
            name=cfg["VECTOR_COLLECTION"], embedding_function=None
        )
    except Exception:
        admin = pyseekdb.AdminClient(path=str(path))
        try:
            admin.create_database(cfg["VECTOR_DATABASE"])
        except Exception:
            pass
        del admin
        gc.collect()
        client = pyseekdb.Client(path=str(path), database=cfg["VECTOR_DATABASE"])
        collection = client.create_collection(
            name=cfg["VECTOR_COLLECTION"],
            configuration=HNSWConfiguration(
                dimension=cfg["VECTOR_DIM"], distance="l2"
            ),
            embedding_function=None,
        )
    _CLIENT, _COLLECTION = client, collection
    return collection


def reset_collection():
    """重建索引时清空集合。"""
    global _CLIENT, _COLLECTION
    cfg = _config()
    collection = _collection()
    try:
        collection.delete(where={})
    except Exception:
        pass
    del collection
    _COLLECTION = None
    _CLIENT = None
    gc.collect()
    return _collection()


def upsert_book(book_id: int, text: str):
    coll = _collection()
    vec = encode([text])[0].tolist()
    coll.upsert(
        ids=[str(book_id)],
        documents=[text],
        embeddings=[vec],
        metadatas=[{"book_id": int(book_id)}],
    )
    coll.refresh_index()


def delete_book(book_id: int):
    coll = _collection()
    try:
        coll.delete(ids=[str(book_id)])
        coll.refresh_index()
    except Exception:
        pass


def search(query: str, top_k: int = 20):
    """返回 [(book_id, distance), ...]，由调用方回关系表取业务字段。"""
    coll = _collection()
    vec = encode([query], is_query=True)[0].tolist()
    res = coll.query(
        query_embeddings=vec,
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )
    out = []
    for rid, dist in zip(res["ids"][0], res["distances"][0]):
        try:
            out.append((int(rid), float(dist)))
        except (TypeError, ValueError):
            continue
    return out


def get_embedding(book_id: int):
    coll = _collection()
    try:
        res = coll.get(ids=[str(book_id)], include=["embeddings", "documents"])
        return res["embeddings"][0]
    except Exception:
        return None


def similar_by_vector(vec, top_k: int = 6):
    coll = _collection()
    res = coll.query(
        query_embeddings=list(vec),
        n_results=top_k,
        include=["metadatas", "distances"],
    )
    out = []
    for rid, dist in zip(res["ids"][0], res["distances"][0]):
        try:
            out.append((int(rid), float(dist)))
        except (TypeError, ValueError):
            continue
    return out


def count():
    try:
        return _collection().count()
    except Exception:
        return 0
