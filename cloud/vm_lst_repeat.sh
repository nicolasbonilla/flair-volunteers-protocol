#!/bin/bash
# PROTOCOL_v6 section 6, secondary (4): "LST-AI and any tool whose two runs differ: three runs of these people give the noise floor".
# These people: the 29 PAN people with two visits (58 scans, worklists/pan_lst3.tsv). Not done in the study for lack of credit; run on
# 2026-12-08 with the owner's OK on cost (2.5 USD ceiling, lent project mstool-p2-gemini-1206). The study's run folder was deleted with
# its project; its masks survive in the private Kaggle archive and are used for the anatomy when the inputs are identical (below).
# The LST-AI inputs are prepared exactly as in cloud/vm_scans.sh (same pinned FreeSurfer 8.2.0 and LST-AI v1.2.0
# containers, same commands, same SynthStrip --no-csf inputs, same decision code), then LST-AI runs THREE times on the same inputs and
# each run gets its own decision row (field "run": 1, 2, 3). Rows: p1run/<run>/rows/<scan>.jsonl; masks: p1run/<run>/masks/<scan>.tgz.
# Safety as in vm_scans.sh: --max-run-duration + DELETE, deletes itself at the end, --network=none, licence read-only and never printed.
exec > /var/log/job.log 2>&1
set -x
MD="http://metadata/computeMetadata/v1/instance"
meta(){ curl -sf -H "Metadata-Flavor: Google" "$MD/$1" 2>/dev/null || true; }
NAME=$(meta name); ZONE=$(meta zone | awk -F/ '{print $NF}')
LIST=$(meta attributes/list); RUN=$(meta attributes/run)
SHARD=$(meta attributes/shard); SHARD=${SHARD:-0}; SHARDS=$(meta attributes/shards); SHARDS=${SHARDS:-1}
TH=$(meta attributes/threads); TH=${TH:-4}
FS="freesurfer/freesurfer@sha256:5648104ca75a24f6ee5a8786146f99b405c2bda1da12bff723a15056da8ddf6b"        # 8.2.0
LST="jqmcginnis/lst-ai@sha256:2b2a0d6454e6efff60a350df3c650ae9584f1926338dec7842f9e71912cc6c85"             # v1.2.0
BK=$(meta attributes/bucket); [ -n "$BK" ] || exit 1; OUT="$BK/p1run/$RUN"
export CLOUDSDK_STORAGE_PROCESS_COUNT=1
upload_log(){ gcloud storage cp /var/log/job.log "$OUT/logs/$NAME.log" --quiet 2>/dev/null || true; }
finish(){ upload_log; rm -rf /w/lic; gcloud compute instances delete "$NAME" --zone "$ZONE" --quiet; }
trap finish EXIT
[ -n "$LIST" ] && [ -n "$RUN" ] || exit 1

LSSD=/dev/disk/by-id/google-local-nvme-ssd-0
if [ -e $LSSD ]; then
  mkfs.ext4 -q -F $LSSD && mkdir -p /mnt/ls && mount $LSSD /mnt/ls || exit 1
  mkdir -p /mnt/ls/w /mnt/ls/docker /etc/docker && rm -rf /w && ln -s /mnt/ls/w /w
  echo '{"data-root": "/mnt/ls/docker"}' > /etc/docker/daemon.json
  SWAPFILE=/mnt/ls/swapfile
else SWAPFILE=/swapfile; fi
mkdir -p /w/lic /w/models && cd /w
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq docker.io unzip python3-venv 2>&1 | tail -1
systemctl restart docker
[ ! -e $LSSD ] || [ "$(docker info -f '{{.DockerRootDir}}')" = /mnt/ls/docker ] || exit 1
fallocate -l $([ $SWAPFILE = /swapfile ] && echo 16G || echo 24G) $SWAPFILE && chmod 600 $SWAPFILE && mkswap $SWAPFILE && swapon $SWAPFILE || exit 1
[ "$(free -g | awk '/Swap/ {print $2}')" -ge 15 ] || exit 1
for img in "$FS" "$LST"; do for a in 1 2 3; do docker pull "$img" && break; sleep 30; done; docker image inspect "$img" > /dev/null || exit 1; done
set +x
gcloud storage cp "$BK/secrets/freesurfer/license.txt" /w/lic/license.txt --quiet && chmod 600 /w/lic/license.txt
set -x
python3 -m venv /opt/venv && . /opt/venv/bin/activate && pip install -q --upgrade pip
gcloud storage cp "$BK/env/requirements.lock" /w/requirements.lock --quiet || exit 1        # the study's environment
pip install -q -r /w/requirements.lock --extra-index-url https://download.pytorch.org/whl/cpu 2>&1 | tail -2
python3 -c "import nibabel, numpy, scipy; print('env ok')" || exit 1
mkdir -p /w/code && gcloud storage cp "$OUT/code/*.py" /w/code/ --quiet || exit 1
gcloud storage cp "$LIST" /w/list.tsv --quiet || exit 1
upload_log

fs(){ docker run --rm --network=none -v /w/s:/work -v /w/lic/license.txt:/fs/license.txt:ro -e FS_LICENSE=/fs/license.txt \
        -e OMP_NUM_THREADS=$TH --entrypoint /bin/bash "$FS" -c "source \$FREESURFER_HOME/SetUpFreeSurfer.sh >/dev/null 2>&1; $1"; }
export -f fs; export FS TH
step(){ local s=$(date +%s); timeout --kill-after=60 7200 bash -c '"$@"' step "$@"; local rc=$?
        [ $rc -eq 124 ] && { echo "STEP TIMEOUT $SCAN $1"; docker ps -q | xargs -r docker kill; }
        echo "STEP $SCAN $1 rc=$rc seconds=$(( $(date +%s) - s ))"; return $rc; }
checked(){ local want=${2#*:}; [ -n "$want" ] || return 1; local got; got=$("${2%%:*}sum" "$1" | cut -c1-${#want}); [ "$got" = "$want" ]; }
failed_rows(){ python3 -c 'import json,sys
for r in (1, 2, 3): print(json.dumps({"scan": sys.argv[1], "tool": "LST-AI", "run": r, "status": "failed", "error": sys.argv[2]}))' "$SCAN" "$1"; }

i=0
while IFS=$'\t' read -r SCAN FLAIR_URL T1_URL FLAIR_CK T1_CK; do
  T1_CK=${T1_CK%$'\r'}
  [ -z "$SCAN" ] || [ "${SCAN:0:1}" = "#" ] && continue
  i=$((i+1)); [ $(( (i-1) % SHARDS )) -eq "$SHARD" ] || continue
  if gcloud storage ls "$OUT/rows/$SCAN.jsonl" > /dev/null 2>&1; then echo "done before: $SCAN"; continue; fi
  rm -rf /w/s && mkdir -p /w/s && chmod 777 /w/s
  if ! { curl -sfL --retry 3 "$FLAIR_URL" -o /w/s/flair.nii.gz && curl -sfL --retry 3 "$T1_URL" -o /w/s/t1.nii.gz; }; then WHY="download failed"
  elif ! { checked /w/s/flair.nii.gz "$FLAIR_CK" && checked /w/s/t1.nii.gz "$T1_CK"; }; then WHY="checksum differs from the pinned version"
  else WHY=""; fi
  if [ -n "$WHY" ]; then echo "INPUT FAILED $SCAN: $WHY"; failed_rows "$WHY" > /w/s/rows.jsonl
    gcloud storage cp /w/s/rows.jsonl "$OUT/rows/$SCAN.jsonl" --quiet; upload_log; continue; fi
  sha256sum /w/s/flair.nii.gz /w/s/t1.nii.gz > /w/s/inputs.sha256
  # Anatomy and registration: the study's own (run pan-1 masks, recovered from the private Kaggle archive msr-01/02 with their MD5
  # and copied to $OUT/study_masks/) when its inputs.sha256 is identical to this download, so the three runs share the study's anatomy
  # and the study's LST-AI mask is kept beside them (lstai_study.nii.gz); otherwise rebuilt exactly as in vm_scans.sh.
  ANAT=rebuilt
  if gcloud storage cp "$OUT/study_masks/$SCAN.tgz" /w/s_study.tgz --quiet 2>/dev/null; then
    rm -rf /w/study && mkdir -p /w/study && tar -xzf /w/s_study.tgz -C /w/study
    if cmp -s /w/s/inputs.sha256 /w/study/inputs.sha256 && [ -s /w/study/labels_on_flair.nii.gz ]; then
      cp /w/study/labels_on_flair.nii.gz /w/study/flair_to_t1.lta /w/s/ && ANAT=study
      [ -s /w/study/lstai.nii.gz ] && cp /w/study/lstai.nii.gz /w/s/lstai_study.nii.gz
    else echo "STUDY ANATOMY NOT USED $SCAN: inputs differ or labels missing"; fi
  fi
  if [ $ANAT = rebuilt ]; then
    step fs "mri_synthseg --i /work/t1.nii.gz --o /work/t1_synthseg.nii.gz --cpu --threads $TH"
    step fs "mri_coreg --mov /work/flair.nii.gz --ref /work/t1.nii.gz --reg /work/flair_to_t1.lta --threads $TH"
    step fs "mri_vol2vol --mov /work/flair.nii.gz --targ /work/t1_synthseg.nii.gz --lta /work/flair_to_t1.lta --inv --nearest --o /work/labels_on_flair.nii.gz"
  fi
  # LST-AI inputs, as in vm_scans.sh
  step fs "mri_synthstrip -i /work/t1.nii.gz -o /work/t1_brain.nii.gz --no-csf --threads $TH"
  step fs "mri_synthstrip -i /work/flair.nii.gz -o /work/flair_brain.nii.gz --no-csf --threads $TH"
  : > /w/s/rows.jsonl
  for r in 1 2 3; do
    rm -rf /w/s/lst /w/s/tmp /w/s/lstai.nii.gz && mkdir -p /w/s/lst /w/s/tmp && chmod 777 /w/s/lst /w/s/tmp
    step docker run --rm --network=none -v /w/s:/work -e OMP_NUM_THREADS=$TH "$LST" --t1 /work/t1_brain.nii.gz --flair /work/flair_brain.nii.gz \
      --output /work/lst --temp /work/tmp --segment_only --stripped --device cpu \
      && cp "/w/s/lst/$(ls /w/s/lst | grep -i 'seg-lst\.nii\.gz$' | head -1)" /w/s/lstai.nii.gz
    [ -s /w/s/lstai.nii.gz ] && cp /w/s/lstai.nii.gz /w/s/lstai_run$r.nii.gz
    python3 /w/code/scan_decide.py /w/s "$SCAN" | python3 -c 'import json,sys
for l in sys.stdin:
    d = json.loads(l)
    if d["tool"] == "LST-AI": d["run"] = int(sys.argv[1]); d["anatomy"] = sys.argv[2]; print(json.dumps(d))' $r $ANAT >> /w/s/rows.jsonl
  done
  [ "$(wc -l < /w/s/rows.jsonl)" -eq 3 ] || { echo "DECISION FAILED $SCAN"; failed_rows "decision step wrote no row" > /w/s/rows.jsonl; }
  cut -c1-300 /w/s/rows.jsonl
  tar -czf /w/s_masks.tgz -C /w/s lstai_run1.nii.gz lstai_run2.nii.gz lstai_run3.nii.gz lstai_study.nii.gz labels_on_flair.nii.gz flair_to_t1.lta inputs.sha256 2>/dev/null
  gcloud storage cp /w/s_masks.tgz "$OUT/masks/$SCAN.tgz" --quiet
  gcloud storage cp /w/s/rows.jsonl "$OUT/rows/$SCAN.jsonl" --quiet           # last: a row means the scan is complete
  upload_log
done < /w/list.tsv
