#!/bin/sh
# Lệnh chung của repo trên macOS: ./t3lab.sh doctor | list | run TÊN | test | check.
# Trên Windows dùng t3lab.cmd. Đặt T3LAB_PYTHON để chọn Python khác.
here=$(cd "$(dirname "$0")" && pwd)
python=${T3LAB_PYTHON:-$(command -v python3 || command -v python)}
exec "$python" "$here/scripts/t3lab.py" "$@"
