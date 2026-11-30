#!/bin/bash
# PROTOCOL_v6 section 15, 2026-11-30: WMH-SynthSeg again on the scans of run main-1 where it was killed for lack of memory
# (swap cut from 16 to 8 GB on 2026-11-28). Same container, same command, same model; 24 GB of swap. For each scan: the saved
# masks (masks/<scan>.tgz), the FLAIR again (checksum of the pinned version), WMH-SynthSeg, then the five rows again with the frozen
# code/scan_decide.py. The rows of the first pass are kept under rows_before_wmh_rerun/ before anything is replaced.
# Project mstool-research only; bucket gs://mstool-research-data only. The VM deletes itself when it ends.
exec > /var/log/job.log 2>&1
set -x
MD="http://metadata/computeMetadata/v1/instance"
meta(){ curl -sf -H "Metadata-Flavor: Google" "$MD/$1" 2>/dev/null || true; }
NAME=$(meta name); ZONE=$(meta zone | awk -F/ '{print $NF}')
LIST=$(meta attributes/list); RUN=$(meta attributes/run)
SHARD=$(meta attributes/shard); SHARD=${SHARD:-0}; SHARDS=$(meta attributes/shards); SHARDS=${SHARDS:-1}
TH=$(meta attributes/threads); TH=${TH:-4}
FS="freesurfer/freesurfer@sha256:5648104ca75a24f6ee5a8786146f99b405c2bda1da12bff723a15056da8ddf6b"        # 8.2.0
BK="gs://mstool-research-data"; OUT="$BK/p1run/$RUN"
export CLOUDSDK_STORAGE_PROCESS_COUNT=1
upload_log(){ gcloud storage cp /var/log/job.log "$OUT/logs/$NAME.log" --quiet 2>/dev/null || true; }
finish(){ upload_log; rm -rf /w/lic; gcloud compute instances delete "$NAME" --zone "$ZONE" --quiet; }
trap finish EXIT
[ -n "$LIST" ] && [ -n "$RUN" ] || exit 1

mkdir -p /w/lic /w/models && cd /w
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq docker.io python3-venv 2>&1 | tail -1
systemctl start docker
fallocate -l 24G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile || exit 1
for a in 1 2 3; do docker pull "$FS" && break; sleep 30; done; docker image inspect "$FS" > /dev/null || exit 1
set +x
gcloud storage cp "$BK/secrets/freesurfer/license.txt" /w/lic/license.txt --quiet && chmod 600 /w/lic/license.txt
set -x
gcloud storage cp "$BK/inputs/WMH-SynthSeg_v10_231110.pth" "$BK/inputs/WMH-SynthSeg_v10_231110.pth.sha256" /w/models/ --quiet || exit 1
[ "$(sha256sum /w/models/WMH-SynthSeg_v10_231110.pth | cut -c1-64)" = "$(cut -c1-64 /w/models/WMH-SynthSeg_v10_231110.pth.sha256)" ] || exit 1
python3 -m venv /opt/venv && . /opt/venv/bin/activate && pip install -q --upgrade pip
gcloud storage cp "$BK/env/requirements.lock" /w/requirements.lock --quiet || exit 1        # same environment as run main-1
pip install -q -r /w/requirements.lock --extra-index-url https://download.pytorch.org/whl/cpu 2>&1 | tail -2
python3 -c "import nibabel, numpy, scipy; print('env ok')" || exit 1
mkdir -p /w/code && gcloud storage cp "$OUT/code/*.py" /w/code/ --quiet || exit 1
gcloud storage cp "$LIST" /w/list.tsv --quiet || exit 1
upload_log

fs(){ docker run --rm --network=none -v /w/s:/work -v /w/lic/license.txt:/fs/license.txt:ro -e FS_LICENSE=/fs/license.txt \
        -v /w/models:/fsmodels:ro -e OMP_NUM_THREADS=$TH --entrypoint /bin/bash "$FS" -c \
        "source \$FREESURFER_HOME/SetUpFreeSurfer.sh >/dev/null 2>&1; cp /fsmodels/WMH-SynthSeg_v10_231110.pth \$FREESURFER_HOME/models/; $1"; }
export -f fs; export FS TH
step(){ local s=$(date +%s); timeout --kill-after=60 7200 bash -c '"$@"' step "$@"; local rc=$?
        [ $rc -eq 124 ] && { echo "STEP TIMEOUT $SCAN $1"; docker ps -q | xargs -r docker kill; }
        [ $rc -eq 137 ] && echo "STEP KILLED $SCAN $1 (out of memory or time)"
        echo "STEP $SCAN $1 rc=$rc seconds=$(( $(date +%s) - s ))"; return $rc; }
checked(){ local want=${2#*:}; [ -n "$want" ] || return 1; local got; got=$("${2%%:*}sum" "$1" | cut -c1-${#want}); [ "$got" = "$want" ]; }

i=0
while IFS=$'\t' read -r SCAN FLAIR_URL T1_URL FLAIR_CK T1_CK; do
  T1_CK=${T1_CK%$'\r'}
  [ -z "$SCAN" ] || [ "${SCAN:0:1}" = "#" ] && continue
  i=$((i+1)); [ $(( (i-1) % SHARDS )) -eq "$SHARD" ] || continue
  if gcloud storage ls "$OUT/wmh_rerun_done/$SCAN" > /dev/null 2>&1; then echo "done before: $SCAN"; continue; fi
  rm -rf /w/s && mkdir -p /w/s && chmod 777 /w/s
  # only a scan whose WMH-SynthSeg row says its mask is missing (whatever list arrives, a good row is never touched)
  gcloud storage cp "$OUT/rows/$SCAN.jsonl" /w/row_now.jsonl --quiet || { echo "NO ROW $SCAN"; continue; }
  python3 -c 'import json,sys
r=[json.loads(l) for l in open(sys.argv[1]) if json.loads(l)["tool"]=="WMH-SynthSeg"][0]
sys.exit(0 if r["status"]=="failed" and "wmhsynthseg.nii.gz missing" in r.get("error","") else 1)' /w/row_now.jsonl \
    || { echo "NOT A WMH FAILURE, SKIPPED $SCAN"; continue; }
  gcloud storage cp "$OUT/masks/$SCAN.tgz" /w/s_old.tgz --quiet || { echo "NO MASKS $SCAN"; continue; }
  tar -xzf /w/s_old.tgz -C /w/s
  curl -sfL --retry 3 "$FLAIR_URL" -o /w/s/flair.nii.gz && checked /w/s/flair.nii.gz "$FLAIR_CK" || { echo "FLAIR FAILED $SCAN"; continue; }
  grep -q "$(sha256sum /w/s/flair.nii.gz | cut -c1-64)" /w/s/inputs.sha256 || { echo "FLAIR DIFFERS FROM FIRST PASS $SCAN"; continue; }
  step fs "mri_WMHsynthseg --i /work/flair.nii.gz --o /work/wmhsynthseg.nii.gz --device cpu --threads $TH"
  free -m | grep -i swap
  python3 /w/code/scan_decide.py /w/s "$SCAN" > /w/s/rows.jsonl
  cat /w/s/rows.jsonl | cut -c1-200
  gcloud storage ls "$OUT/rows_before_wmh_rerun/$SCAN.jsonl" > /dev/null 2>&1 || \
    gcloud storage cp "$OUT/rows/$SCAN.jsonl" "$OUT/rows_before_wmh_rerun/$SCAN.jsonl" --quiet || { echo "BACKUP FAILED $SCAN"; continue; }
  tar -czf /w/s_masks.tgz -C /w/s flames.nii.gz lstai.nii.gz mindglide.nii.gz wmhsynthseg.nii.gz samseg_on_flair.nii.gz labels_on_flair.nii.gz flair_to_t1.lta inputs.sha256 2>/dev/null
  gcloud storage cp /w/s_masks.tgz "$OUT/masks/$SCAN.tgz" --quiet
  gcloud storage cp /w/s/rows.jsonl "$OUT/rows/$SCAN.jsonl" --quiet
  echo done | gcloud storage cp - "$OUT/wmh_rerun_done/$SCAN" --quiet
  upload_log
done < /w/list.tsv
