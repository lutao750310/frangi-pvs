#!/usr/bin/env bash
# Build anatomical search regions only. Run from a new, empty temporary directory.
set -euo pipefail
: "${FSLDIR:?Load FSL first}"
export FSLOUTPUTTYPE=NIFTI_GZ LC_NUMERIC=C
export PATH="$FSLDIR/share/fsl/bin:$FSLDIR/bin:$PATH"
: "${2:?Need physical CSF cutoff in voxels}"
WORK_DIR="$1"
OUT_DIR="$PWD"
T1_REST="$WORK_DIR/T1w_brain_restore.nii.gz"
PVE0="$WORK_DIR/T1w_brain_pve_0.nii.gz"
PVE2="$WORK_DIR/T1w_brain_pve_2.nii.gz"
FIRST_SEG="$WORK_DIR/T1_first_all_fast_firstseg.nii.gz"
FIRST_MAT="$WORK_DIR/T1w_brain_to_std_sub.mat"
HO_PROB="$FSLDIR/data/atlases/HarvardOxford/HarvardOxford-sub-prob-1mm.nii.gz"
CLUSTER="$FSLDIR/bin/fsl-cluster"
if [[ ! -x "$CLUSTER" ]]; then CLUSTER="$FSLDIR/bin/cluster"; fi
if [[ ! -x "$CLUSTER" || ! -f "$HO_PROB" ]]; then echo 'FSL cluster or Harvard-Oxford atlas missing' >&2; exit 2; fi
convert_xfm -omat "$OUT_DIR/tmp_std_to_t1.mat" -inverse "$FIRST_MAT"
fslroi "$HO_PROB" "$OUT_DIR/tmp_ho_lwm.nii.gz" 0 1
fslroi "$HO_PROB" "$OUT_DIR/tmp_ho_rwm.nii.gz" 11 1
fslmaths "$OUT_DIR/tmp_ho_lwm.nii.gz" -add "$OUT_DIR/tmp_ho_rwm.nii.gz" -thr 10 -bin "$OUT_DIR/tmp_std_cwm.nii.gz"
flirt -in "$OUT_DIR/tmp_std_cwm.nii.gz" -ref "$T1_REST" -applyxfm -init "$OUT_DIR/tmp_std_to_t1.mat" \
  -interp nearestneighbour -out "$OUT_DIR/tmp_cwm_native.nii.gz"
fslmaths "$OUT_DIR/tmp_cwm_native.nii.gz" -thr 0.5 -bin "$OUT_DIR/mask_supratentorial_CWM.nii.gz"
fslmaths "$PVE0" -thr 0.30 -bin "$OUT_DIR/tmp_csf_raw.nii.gz"
"$CLUSTER" --in="$OUT_DIR/tmp_csf_raw.nii.gz" --thresh=0.5 --connectivity=26 \
  --osize="$OUT_DIR/tmp_csf_size.nii.gz" --no_table
fslmaths "$OUT_DIR/tmp_csf_size.nii.gz" -thr "$2" -bin "$OUT_DIR/tmp_csf_large.nii.gz"
fslmaths "$OUT_DIR/tmp_csf_large.nii.gz" -kernel sphere 1.0 -dilF -bin "$OUT_DIR/mask_CSF_large_excl.nii.gz"
fslmaths "$FIRST_SEG" -thr 0.5 -bin "$OUT_DIR/tmp_first_any.nii.gz"
fslmaths "$FIRST_SEG" -mul 0 "$OUT_DIR/tmp_bg_raw.nii.gz"
for lab in 11 12 13 50 51 52; do
  L_LO="$(awk -v l="$lab" 'BEGIN{printf "%.1f", l - 0.5}')"
  L_HI="$(awk -v l="$lab" 'BEGIN{printf "%.1f", l + 0.5}')"
  fslmaths "$FIRST_SEG" -thr "$L_LO" -uthr "$L_HI" -bin -add "$OUT_DIR/tmp_bg_raw.nii.gz" "$OUT_DIR/tmp_bg_raw.nii.gz"
done
fslmaths "$OUT_DIR/tmp_bg_raw.nii.gz" -bin \
  -sub "$OUT_DIR/mask_CSF_large_excl.nii.gz" \
  -thr 0.5 -bin "$OUT_DIR/domain_BG.nii.gz"

# Keep filled FAST WM. The legacy erosion defines an internal comparison band.
fslmaths "$PVE2" -thr 0.50 -bin -fillh "$OUT_DIR/tmp_wm_filled.nii.gz"
fslmaths "$OUT_DIR/tmp_wm_filled.nii.gz" -kernel sphere 1.0 -ero "$OUT_DIR/tmp_wm_core.nii.gz"
fslmaths "$OUT_DIR/tmp_wm_filled.nii.gz" \
  -mul "$OUT_DIR/mask_supratentorial_CWM.nii.gz" \
  -sub "$OUT_DIR/tmp_first_any.nii.gz" \
  -sub "$OUT_DIR/mask_CSF_large_excl.nii.gz" \
  -thr 0.5 -bin "$OUT_DIR/domain_WM.nii.gz"
fslmaths "$OUT_DIR/domain_WM.nii.gz" -sub "$OUT_DIR/tmp_wm_core.nii.gz" -thr 0.5 -bin "$OUT_DIR/wm_boundary.nii.gz"
fslmaths "$PVE2" -thr 0.90 -bin \
  -mul "$OUT_DIR/mask_supratentorial_CWM.nii.gz" \
  -sub "$OUT_DIR/tmp_first_any.nii.gz" \
  -sub "$OUT_DIR/mask_CSF_large_excl.nii.gz" \
  -thr 0.5 -bin "$OUT_DIR/ref_WM.nii.gz"
