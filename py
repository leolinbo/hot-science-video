#!/usr/bin/env bash
# 项目 Python 启动器：清理 Hermes 会话注入的 PYTHONPATH（指向 hermes venv），
# 强制使用本项目 .venv。用法（从项目根）:
#   ./py skills/hot-science-video-skill/scripts/transcribe.py --help
cd "$(dirname "$0")"
exec env -u PYTHONPATH -u PYTHONHOME .venv/Scripts/python.exe "$@"
