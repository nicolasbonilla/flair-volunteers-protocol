#!/bin/bash
# PROTOCOL_v6 section 16 (exploratory) on ONE machine, after steps 1 and 2; plus an internal check of the application.
#   A. e_rows.py on every saved scan of runs main-1 and pan-1 (E1, E2), and app_check/app_rule.py (the application's own rule:
#      product verification only, never in the paper). Read-only on the masks; FLAIR not needed.
#   B. E3: the 29 PAN people with two visits: mri_coreg (rigid, 6 dof) of the second FLAIR to the first, each tool's second-visit
#      mask moved with mri_vol2vol --nearest, then e3_rows.py count.
#   C. MSLesSeg price (E1, E2): SynthSeg 2.0 on the T1w of the 53 first visits (same command as the study), labels moved to the
#      FLAIR grid by the header (MSLesSeg distributes them co-registered), then mslesseg_rows.py on the gate's masks.
# Project mstool-research only; results under p1run/<run>/; resumable (finished items are skipped); the machine deletes itself.
exec > /var/log/job.log 2>&1
set -x
MD="http://metadata/computeMetadata/v1/instance"
meta(){ curl -sf -H "Metadata-Flavor: Google" "$MD/$1" 2>/dev/null || true; }
NAME=$(meta name); ZONE=$(meta zone | awk -F/ '{print $NF}'); RUN=$(meta attributes/run)
FS="freesurfer/freesurfer@sha256:5648104ca75a24f6ee5a8786146f99b405c2bda1da12bff723a15056da8ddf6b"        # 8.2.0, as the study
BK="gs://mstool-research-data"; OUT="$BK/p1run/$RUN"
export CLOUDSDK_STORAGE_PROCESS_COUNT=1
sync_out(){ gcloud storage rsync -r /w/out "$OUT/out" --quiet 2>/dev/null || true; gcloud storage cp /var/log/job.log "$OUT/logs/$NAME.log" --quiet 2>/dev/null || true; }
finish(){ sync_out; rm -rf /w/lic; gcloud compute instances delete "$NAME" --zone "$ZONE" --quiet; }
trap finish EXIT
[ -n "$RUN" ] || exit 1
mkdir -p /w/lic /w/out/e_rows /w/out/app_rule /w/out/e3 /w/out/mslesseg /w/masks/main-1 /w/masks/pan-1 && cd /w
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq docker.io unzip python3-venv python3-dev build-essential 2>&1 | tail -1
systemctl restart docker
fallocate -l 16G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile || exit 1
(for a in 1 2 3; do docker pull "$FS" && break; sleep 30; done) > /w/pull.log 2>&1 &
PULL=$!
set +x
gcloud storage cp "$BK/secrets/freesurfer/license.txt" /w/lic/license.txt --quiet && chmod 600 /w/lic/license.txt
set -x
gcloud storage rsync -r "$OUT/out" /w/out --quiet 2>/dev/null || true                    # resume: what is done stays done
gcloud storage cp "$OUT/code/bundle.tgz" /w/bundle.tgz --quiet || exit 1
mkdir -p /w/repo && tar -xzf /w/bundle.tgz -C /w/repo || exit 1
C=/w/repo/papers/P1_independent/code; APPRULE=/w/repo/papers/P1_independent/app_check/app_rule.py
python3 -m venv /opt/study && /opt/study/bin/pip install -q numpy==2.2.6 scipy==1.15.3 nibabel==5.4.2 || exit 1   # the study's versions
# The application's rule only with metadata app=1: on 2026-12-04 pip spent 48 min resolving backend/requirements.txt and held
# up every part (stopped by hand; parts A-C do not need it).
APP=$(meta attributes/app); APP=${APP:-0}
[ "$APP" = 1 ] && { python3 -m venv /opt/app && timeout 900 /opt/app/bin/pip install -q -r /w/repo/backend/requirements.txt > /w/pip_app.log 2>&1 || APP=0; tail -3 /w/pip_app.log; }
[ "$APP" = 1 ] && { NO_GCE_CHECK=True GCE_METADATA_HOST=127.0.0.1:9 GOOGLE_APPLICATION_CREDENTIALS=/nonexistent/none.json \
  GOOGLE_CLOUD_PROJECT=mstool-offline-tests /opt/app/bin/python -c "import sys; sys.path[:0] = ['/w/repo/backend']
import app.services.ms_region_classifier, app.services.lesion_analysis_service; print('app import ok')" || APP=0; }
echo "APP RULE AVAILABLE: $APP"
gcloud storage cp "$BK/p1run/main-1/list.tsv" /w/main.tsv --quiet && gcloud storage cp "$BK/p1run/pan-1/list.tsv" /w/pan.tsv --quiet || exit 1
gcloud storage cp "$BK/p1run/main-1/masks/*" /w/masks/main-1/ --quiet && gcloud storage cp "$BK/p1run/pan-1/masks/*" /w/masks/pan-1/ --quiet || exit 1
ls /w/masks/main-1 | wc -l; ls /w/masks/pan-1 | wc -l; df -h /
sync_out
(while sleep 300; do sync_out; done) &

# ---------- A: one scan = e_rows + the application's rule (2 workers) ----------
one_scan(){ local tgz=$1 scan; scan=$(basename "$tgz" .tgz)
  [ -s /w/out/e_rows/$scan.jsonl ] && { [ "$APP" = 0 ] || [ -s /w/out/app_rule/$scan.jsonl ]; } && return 0
  local d=/w/a/$scan; rm -rf $d && mkdir -p $d/x $d/t && cp "$tgz" $d/t/ && tar -xzf "$tgz" -C $d/x
  (cd $C && timeout 1800 /opt/study/bin/python e_rows.py $d/x $scan > $d/e.jsonl) && mv $d/e.jsonl /w/out/e_rows/$scan.jsonl \
    || echo "E_ROWS FAILED $scan"
  if [ "$APP" = 1 ]; then
    (cd /w/repo/papers/P1_independent/app_check && NO_GCE_CHECK=True GCE_METADATA_HOST=127.0.0.1:9 \
      GOOGLE_APPLICATION_CREDENTIALS=/nonexistent/none.json GOOGLE_CLOUD_PROJECT=mstool-offline-tests \
      timeout 1800 /opt/app/bin/python app_rule.py $d/t $d/app.jsonl > /dev/null 2>&1) && mv $d/app.jsonl /w/out/app_rule/$scan.jsonl \
      || echo "APP RULE FAILED $scan"
  fi
  rm -rf $d; echo "A DONE $scan"; }
export -f one_scan; export C APP
(ls /w/masks/main-1/*.tgz /w/masks/pan-1/*.tgz | xargs -P 2 -I{} bash -c 'one_scan {}'; echo "PART A FINISHED") &
LANE_A=$!

# ---------- B and C need FreeSurfer (one lane, 2 threads) ----------
wait $PULL; docker image inspect "$FS" > /dev/null || { echo "FREESURFER IMAGE MISSING"; wait $LANE_A; exit 1; }
fs(){ docker run --rm --network=none -v "$1":/work -v /w/lic/license.txt:/fs/license.txt:ro -e FS_LICENSE=/fs/license.txt \
        -e OMP_NUM_THREADS=2 --entrypoint /bin/bash "$FS" -c "source \$FREESURFER_HOME/SetUpFreeSurfer.sh >/dev/null 2>&1; $2"; }
export -f fs; export FS                     # timeout runs a new bash, which needs fs and its image
checked(){ local want=${2#*:}; [ -n "$want" ] || return 1; local got; got=$("${2%%:*}sum" "$1" | cut -c1-${#want}); [ "$got" = "$want" ]; }
TOOLS="FLAMeS LST-AI MindGlide WMH-SynthSeg SAMSEG"
# B: E3
grep -P "^PAN_[^\t]+_v2\t" /w/pan.tsv | cut -f1 | sed 's/_v2$//' > /w/e3_people.txt; wc -l < /w/e3_people.txt
while read -r P; do
  [ -s /w/out/e3/$P.jsonl ] && continue
  L1=$(grep -P "^${P}_v1\t" /w/pan.tsv); L2=$(grep -P "^${P}_v2\t" /w/pan.tsv)
  d=/w/b/$P; rm -rf $d && mkdir -p $d/v1 $d/v2 $d/moved && chmod -R 777 $d
  tar -xzf /w/masks/pan-1/${P}_v1.tgz -C $d/v1 && tar -xzf /w/masks/pan-1/${P}_v2.tgz -C $d/v2 || { echo "E3 MASKS MISSING $P"; continue; }
  U1=$(echo "$L1" | cut -f2); K1=$(echo "$L1" | cut -f4); U2=$(echo "$L2" | cut -f2); K2=$(echo "$L2" | cut -f4)
  curl -sfL --retry 3 "$U1" -o $d/flair1.nii.gz && curl -sfL --retry 3 "$U2" -o $d/flair2.nii.gz \
    && checked $d/flair1.nii.gz "$K1" && checked $d/flair2.nii.gz "$K2" || { echo "E3 FLAIR DOWNLOAD OR CHECK FAILED $P"; continue; }
  timeout 1800 bash -c 'fs "$1" "$2"' _ $d "mri_coreg --mov /work/flair2.nii.gz --ref /work/flair1.nii.gz --reg /work/v2_to_v1.lta --dof 6 --threads 2" \
    || { echo "E3 COREG FAILED $P"; continue; }
  (cd $C && /opt/study/bin/python e3_rows.py prepare $d/v2)
  for T in $TOOLS; do [ -s $d/v2/v2mask_$T.nii.gz ] && fs $d "mri_vol2vol --mov /work/v2/v2mask_$T.nii.gz --targ /work/v1/labels_on_flair.nii.gz --lta /work/v2_to_v1.lta --nearest --o /work/moved/v2on1_$T.nii.gz"; done
  (cd $C && /opt/study/bin/python e3_rows.py count $d/v1 $d/moved $P > $d/e3.jsonl) && cp $d/v2_to_v1.lta /w/out/e3/$P.lta && mv $d/e3.jsonl /w/out/e3/$P.jsonl
  rm -rf $d; echo "B DONE $P"
done < /w/e3_people.txt
echo "PART B FINISHED"
# C: MSLesSeg
mkdir -p /w/g /w/data
gcloud storage cp "$BK/flames-ensemble/cohort/mslesseg_P*_T1_*" "$BK/lstai/cohort/mslesseg_P*_T1_lstai_prob.nii.gz" "$BK/p1gate/samseg/mslesseg_P*_T1_samseg_seg.mgz" /w/g/ --quiet
gcloud storage cp "$BK/inputs/mslesseg_52771814.zip" /w/mslesseg.zip --quiet && sha256sum /w/mslesseg.zip && gcloud storage cat "$BK/inputs/mslesseg_52771814.zip.sha256"
[ "$(sha256sum /w/mslesseg.zip | cut -c1-64)" = "$(gcloud storage cat "$BK/inputs/mslesseg_52771814.zip.sha256" | cut -c1-64)" ] || { echo "MSLESSEG ZIP CHECK FAILED"; wait $LANE_A; exit 1; }
unzip -q -o /w/mslesseg.zip -d /w/data && rm -f /w/mslesseg.zip
/opt/study/bin/python - > /w/ms_cases.tsv <<'EOF'
import re
from pathlib import Path
files = [str(p) for p in Path("/w/data").rglob("*") if p.is_file()]
def find(person, kind):
    hits = [f for f in files if re.search(rf"(^|/)P{person}_T1_{kind}\.nii(\.gz)?$", f)]
    return hits[0] if len(hits) == 1 else ""
people = sorted({int(m.group(2)) for f in files for m in [re.search(r"(^|/)P(\d+)_T1_FLAIR\.nii", f)] if m})
for p in people:
    print(p, find(p, "T1"), find(p, "FLAIR"), sep="\t")
EOF
wc -l < /w/ms_cases.tsv
while IFS=$'\t' read -r N T1 FLAIR; do
  CASE="mslesseg_P${N}_T1"; [ -s /w/out/mslesseg/$CASE.jsonl ] && continue
  [ -n "$T1" ] && [ -n "$FLAIR" ] || { echo "MSLESSEG FILES NOT FOUND $CASE"; continue; }
  d=/w/c/$CASE; rm -rf $d && mkdir -p $d && chmod 777 $d && cp "$T1" $d/t1.nii.gz && cp "$FLAIR" $d/flair.nii.gz && cp /w/g/${CASE}_* $d/
  timeout 1800 bash -c 'fs "$1" "$2"' _ $d "mri_synthseg --i /work/t1.nii.gz --o /work/t1_synthseg.nii.gz --cpu --threads 2" \
    && fs $d "mri_vol2vol --mov /work/flair.nii.gz --targ /work/t1_synthseg.nii.gz --regheader --inv --nearest --o /work/labels_on_flair.nii.gz" \
    || { echo "MSLESSEG SYNTHSEG FAILED $CASE"; continue; }
  (cd $C && /opt/study/bin/python mslesseg_rows.py $d $CASE > $d/rows.jsonl) && cp $d/labels_on_flair.nii.gz /w/out/mslesseg/${CASE}_labels_on_flair.nii.gz \
    && mv $d/rows.jsonl /w/out/mslesseg/$CASE.jsonl
  rm -rf $d; echo "C DONE $CASE"
done < /w/ms_cases.tsv
echo "PART C FINISHED"
wait $LANE_A
ls /w/out/e_rows | wc -l; ls /w/out/app_rule | wc -l; ls /w/out/e3/*.jsonl | wc -l; ls /w/out/mslesseg/*.jsonl | wc -l
echo "ALL PARTS FINISHED"
