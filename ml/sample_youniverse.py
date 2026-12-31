"""Stream YouNiverse and keep the posts of a seeded random set of channels."""
import argparse
import gzip
import json
import pandas as pd

KEEP = ["channel_id", "display_id", "upload_date", "crawl_date", "view_count",
        "like_count", "dislike_count", "duration", "title", "tags", "categories"]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--channels", required=True, help="df_channels_en.tsv.gz")
    p.add_argument("--videos", required=True, help="yt_metadata_en.jsonl.gz")
    p.add_argument("--out", default="data/raw/sample.jsonl.gz")
    p.add_argument("--categories", nargs="+", default=["Howto & Style"])
    p.add_argument("--n-channels", type=int, default=500)
    p.add_argument("--since", default="2017-01-01")
    a = p.parse_args()

    ch = pd.read_csv(a.channels, sep="\t")
    pool = ch[ch.category_cc.isin(a.categories) & ch.videos_cc.between(30, 800)]
    if pool.empty:
        raise SystemExit(f"No channels. Categories: {sorted(ch.category_cc.dropna().unique())}")
    picked = set(pool.sample(min(a.n_channels, len(pool)), random_state=42).channel)

    kept = 0
    with gzip.open(a.videos, "rt", encoding="utf-8") as src, \
         gzip.open(a.out, "wt", encoding="utf-8") as out:
        for line in src:
            r = json.loads(line)
            if r.get("channel_id") in picked and (r.get("upload_date") or "") >= a.since:
                out.write(json.dumps({k: r.get(k) for k in KEEP}) + "\n")
                kept += 1
    print(f"channels={len(picked)} posts={kept} -> {a.out}")

if __name__ == "__main__":
    main()
