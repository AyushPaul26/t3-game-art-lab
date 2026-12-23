#!/bin/sh
# Cài Lab và con trỏ T3 cho Claude Code trên macOS. Mặc định chỉ xem trước.
#   ./setup.sh                    xem trước, không ghi gì
#   ./setup.sh --apply            ghi
#   ./setup.sh --check            kiểm bản đã cài
#   ./setup.sh --apply --rebind   chuyển từ thư mục cũ sang thư mục này
# Tùy chọn: --python ĐƯỜNG_DẪN, --home THƯ_MỤC, --host claude|both (mặc định claude).
# Skill T3 dạng bản chép cho Codex chỉ có trên Windows (setup.ps1); trên Mac, Codex
# chỉ nhận con trỏ Lab khi chọn --host both.
set -eu

root=$(cd "$(dirname "$0")" && pwd)
mode=plan
hostname=claude
python=""
home=""
rebind=""

while [ $# -gt 0 ]; do
  case "$1" in
    --apply) mode=apply ;;
    --check) mode=check ;;
    --rebind) rebind=1 ;;
    --host) hostname=${2:?--host cần claude hoặc both}; shift ;;
    --python) python=${2:?--python cần đường dẫn}; shift ;;
    --home) home=${2:?--home cần thư mục}; shift ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
    *) echo "Không hiểu tùy chọn: $1 (xem ./setup.sh --help)" >&2; exit 2 ;;
  esac
  shift
done

if [ -z "$python" ]; then
  python=$(command -v python3 || command -v python || true)
fi
if [ -z "$python" ]; then
  echo "Không thấy Python. Cài: brew install python@3.12" >&2
  exit 1
fi
if ! "$python" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "Cần Python 3.11 trở lên; $python là bản cũ hơn. Cài: brew install python@3.12, rồi chạy lại với --python \$(brew --prefix)/bin/python3.12" >&2
  exit 1
fi
# host_setup wants an absolute interpreter path without symlinks for the pointer it
# writes. macOS Pythons (Homebrew, python.org framework) are symlinks, so resolve it.
# After `brew upgrade python` the resolved folder changes: run ./setup.sh --apply again.
python=$("$python" -c 'import os, sys; print(os.path.realpath(sys.executable))')
export PYTHONUTF8=1

echo "== Lab và con trỏ T3 cho Claude Code =="
set -- "$root/lab/tools/host_setup.py" "$mode" --host "$hostname"
if [ "$mode" != check ]; then
  set -- "$@" --t3-source "$root/t3" --python "$python"
  if [ -n "$rebind" ]; then set -- "$@" --rebind; fi
fi
if [ -n "$home" ]; then set -- "$@" --home "$home"; fi
"$python" "$@"

if [ "$mode" = plan ]; then
  echo "Đây là xem trước, chưa ghi gì. Thêm --apply để ghi."
fi
