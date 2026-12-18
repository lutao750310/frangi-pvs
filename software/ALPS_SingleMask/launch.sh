#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
if [[ -z "${FSLDIR:-}" && -x "$HOME/fsl/bin/fsleyes" ]]; then export FSLDIR="$HOME/fsl"; fi
if [[ -n "${FSLDIR:-}" ]]; then
    export PATH="$FSLDIR/share/fsl/bin:$FSLDIR/bin:$PATH"
fi
command -v fsleyes >/dev/null || { echo "请先配置 FSLeyes。" >&2; exit 1; }
# Optional Ubuntu 22.04 software rendering for a Mesa/FSL libglapi mismatch.
if [[ "${ALPS_SOFTWARE_GL:-0}" == 1 && -e /usr/lib/x86_64-linux-gnu/libglapi.so.0 ]]; then
    export LIBGL_ALWAYS_SOFTWARE=1
    export LD_PRELOAD="/usr/lib/x86_64-linux-gnu/libglapi.so.0${LD_PRELOAD:+:$LD_PRELOAD}"
fi
args=()
if [[ $# -gt 0 ]]; then
    dir="$1"
    labels="$dir/roi_ALPS.nii.gz"
    for name in dti_tensor dti_FA dti_V1; do
        [[ -f "$dir/$name.nii.gz" ]] || { echo "缺少 $dir/$name.nii.gz，可无参数打开面板。" >&2; exit 1; }
    done
    args+=("$dir/dti_tensor.nii.gz" -d "$dir/dti_FA.nii.gz" "$dir/dti_V1.nii.gz" -ot rgbvector --modulateImage "$dir/dti_FA.nii.gz")
    if [[ -f "$labels" ]]; then args+=("$labels" -ot label); fi
fi
exec fsleyes --scene ortho --runscript "$here/ALPS_SingleMask.py" "${args[@]}"
