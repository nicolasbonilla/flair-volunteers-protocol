#!/bin/bash
# Step 2 of PROTOCOL_v6 section 9: the PAN sample (300 people, 329 scans with 29 second visits), size from the credit (section 15).
# 3 Spot machines, at most 70 h each; budget guard 40 USD (credit left about 43.4 EUR on 2026-11-30); expected about 34 USD.
# Approved by the author on 2026-11-30 ("si tenemos los creditos se lo mas eficiente posible").
set -u
cd "$(dirname "$0")"
export CLOUDSDK_CONFIG=C:/Users/Nicolas/.gcloud-mstool CLOUDSDK_STORAGE_PROCESS_COUNT=1
B=gs://mstool-research-data/p1run
for f in ../code/*.py; do timeout 120 gcloud storage cp "$f" "$B/pan-1/code/" --quiet || { echo "STOP: code not uploaded"; exit 1; }; done
timeout 120 gcloud storage cp ../worklists/pan.tsv "$B/pan-1/list.tsv" --quiet || { echo "STOP: list not uploaded"; exit 1; }
export P1_LIST_GS="$B/pan-1/list.tsv" P1_DONE_DIR=rows STARTUP=vm_scans.sh
python supervise.py pan-1 ../worklists/pan.tsv 3 70 40 0.6 || { echo "STOP: step 2 incomplete"; exit 1; }
echo "STEP 2 COMPLETE"
