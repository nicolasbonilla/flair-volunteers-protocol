#!/bin/bash
# Launch one step of PROTOCOL_v6 section 9 on Spot machines, with a hard ceiling on cost.
# Usage: bash launch_study.sh <run> <gs list.tsv> <machines> <hours per machine> [--go]
# EXTRA_METADATA=hdbet=1 for the development people (LST-AI also with its own HD-BET).
# Without --go it only prints the plan and the worst-case cost (machines x hours x price) and creates nothing.
# The owner approves that figure before --go (feedback 2026-11-27: no cloud spend without his prior OK).
# Project mstool-research by default; P1_PROJECT / P1_BUCKET / P1_GCLOUD_CONFIG / P1_SA select another (2026-12-06: the lent project
# mstool-p2-gemini-1206 for posthoc/CONFIRMATION_PLAN_v2.md, owner's OK). Isolated gcloud configuration; never the global one.
set -euo pipefail
RUN=$1; LIST=$2; N=$3; H=$4; GO=${5:-}; ONLY=${7:-}       # [--go --only <shard>]: relaunch one shard (supervise.py)
export CLOUDSDK_CONFIG=${P1_GCLOUD_CONFIG:-C:/Users/Nicolas/.gcloud-mstool}
PROJECT=${P1_PROJECT:-mstool-research}; BUCKET=${P1_BUCKET:-mstool-research-data}
SA=${P1_SA:-mstool-runner@mstool-research.iam.gserviceaccount.com}; ZONES="us-central1-c us-central1-a us-central1-f"; MT=${MT:-n2-highmem-4}
# MT=n2-standard-4 (4 vCPU, 16 GB; same N2 processors and thread count) only for runs without WMH-SynthSeg and SAMSEG
# (EXTRA_METADATA=tools=flames, CONFIRMATION_PLAN_v2, 2026-12-05); the 24 GB swap on the local SSD stays.
# Amendment 3 (2026-12-06): NOT for tools=flames either: SynthSeg ran out of memory on 16 GB (TensorFlow ResourceExhausted) in the first
# person of run conf2-m; every run uses n2-highmem-4, the study's machine.
case $MT in n2-highmem-4) GB=32;; n2-standard-4) GB=16;; *) echo "machine type $MT not priced here"; exit 1;; esac
# Google Cloud catalog of 2026-11-27, us-central1: Spot N2 core 0.01896 USD/h, RAM 0.002542 USD/GiB-h; balanced disk 0.10 USD/GiB-month
# Disks: run main-1 used an 83 GB boot disk (80 GB had left under 3 GB free; the regional quota is 250 GB of SSD) and swap on it; 8 GB
# of swap killed WMH-SynthSeg in 138 of 300 scans. Step 2 started with swap on a 24 GB standard disk: WMH-SynthSeg took 36 min instead
# of about 4. Since 2026-12-01: a 375 GB local NVMe SSD (not in that quota) holds the work folder, the images and 24 GB of swap; boot 20 GB.
PRICE=$(python -c "print(round(4*0.01896 + $GB*0.002542 + 20*0.10/730 + 375*0.0478/730, 4))")   # + local SSD 375 GB, Spot 0.0478 USD/GiB-month (catalog 2026-12-01)
WORST=$(python -c "print(round($N*$H*$PRICE, 2))")
[ "$N" -le 3 ] || { echo "at most 3 machines (CPU quota 12)"; exit 1; }
echo "run=$RUN list=$LIST machines=$N x $MT Spot, at most $H h each, price $PRICE USD/h"
echo "WORST-CASE COST: $WORST USD (each machine deletes itself at the end or after $H h)"
[ "$GO" = "--go" ] || { echo "plan only: nothing created"; exit 0; }
cd "$(dirname "$0")"
for i in $(if [ -n "$ONLY" ]; then echo "$ONLY"; else seq 0 $((N-1)); fi); do
  if gcloud compute instances list --project=$PROJECT --filter="name=p1-$RUN-$i" --format="value(name)" | grep -q .; then echo "p1-$RUN-$i exists"; continue; fi
  made=0
  for z in $ZONES; do
    if gcloud compute instances create "p1-$RUN-$i" --project=$PROJECT --zone=$z --machine-type=$MT \
        --provisioning-model=SPOT --instance-termination-action=DELETE --max-run-duration=${H}h \
        --boot-disk-size=20GB --boot-disk-type=pd-balanced --local-ssd=interface=NVME --image-family=debian-12 --image-project=debian-cloud \
        --service-account=$SA --scopes=cloud-platform \
        --metadata=bucket=gs://$BUCKET,list=$LIST,run=$RUN,shard=$i,shards=$N,threads=4${EXTRA_METADATA:+,$EXTRA_METADATA} --metadata-from-file=startup-script=${STARTUP:-vm_scans.sh} \
        --format="value(name,zone)"; then made=1; break; fi
  done
  [ $made = 1 ] || { echo "p1-$RUN-$i: not created in any zone"; exit 1; }     # supervise.py stops on this (run main-1, quota)
done
# A Spot machine stopped by Google loses at most the scan in progress: run this again with the same arguments; finished scans are skipped.
