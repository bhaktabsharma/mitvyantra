#!/bin/sh
# Download the three YouNiverse files (CC BY 4.0) from Zenodo, resume after failures and verify checksums.
mkdir -p "$(dirname "$0")/../data/raw" && cd "$(dirname "$0")/../data/raw" || exit 1

fetch() {
  name=$1 sum=$2
  for try in 1 2 3 4 5 6 7 8; do
    echo "$sum  $name" | md5sum -c --status 2>/dev/null && { echo "OK $name"; return 0; }
    curl -fL -C - -o "$name" "https://zenodo.org/records/4650046/files/$name?download=1" && continue
    echo "Attempt $try failed for $name, waiting $((try * 5)) minutes"
    sleep $((try * 300))
  done
  echo "FAILED $name: run again later. If the file is complete but wrong, delete it first."
  return 1
}

fetch df_channels_en.tsv.gz aa4d90892aeaae40089b5825c87607c8 &&
fetch df_timeseries_en.tsv.gz 689cf552e2a2c906ab7e41c01b2a8627 &&
fetch yt_metadata_en.jsonl.gz 0514b2ee52ffaa2c9c27c539038feb60
