#!/usr/bin/env bash
set -eo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
if [[ -z "${FSLDIR:-}" ]]; then
  for prefix in "$HOME/fsl" /usr/local/fsl /opt/fsl; do
    if [[ -f "$prefix/etc/fslconf/fsl.sh" ]]; then export FSLDIR="$prefix"; break; fi
  done
fi
if [[ ! -f "${FSLDIR:-}/etc/fslconf/fsl.sh" || ! -x "${FSLDIR:-}/bin/python" ]]; then
  echo '未找到 FSL。请确认安装位置并设置 FSLDIR 后重试。' >&2
  exit 2
fi
source "$FSLDIR/etc/fslconf/fsl.sh"
set -u
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
case "${1:-}" in
  --batch) shift; exec "$FSLDIR/bin/python" "$here/batch.py" "$@" ;;
  --run) shift; exec "$FSLDIR/bin/python" "$here/run_frangi.py" "$@" ;;
  --compare|--help|-h) exec "$FSLDIR/bin/python" "$here/run_frangi.py" "$@" ;;
  --*) echo '可用选项为 --run、--compare、--batch、--help' >&2; exit 2 ;;
esac
if (( $# > 1 )); then echo '每次仅打开一个 work_pvs 文件夹。' >&2; exit 2; fi
export PVS_FRANGI_HOME="$here"
export PVS_FRANGI_WORK="$(cd -- "${1:-$here/../subjects/Sub01/work_pvs}" && pwd)" || exit 2
[[ -n "$PVS_FRANGI_WORK" ]] || exit 2
exec fsleyes --scene ortho --runscript "$here/Frangi.py"
