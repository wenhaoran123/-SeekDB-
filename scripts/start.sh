#!/bin/bash
# 在 WSL 中启动智能图书馆系统（使用已装好依赖与模型的虚拟环境）
set -e
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$HERE")"
PY="${LIB_PY:-$HOME/seekdb-labs/lab3/.venv/bin/python}"
cd "$ROOT"
echo "项目目录：$ROOT"
echo "Python：$PY"
exec "$PY" run.py
