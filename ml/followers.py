"""Keep dated subscriber counts for the sampled creators. Use the same ANON_SALT as ingest."""
import argparse
import os
import pandas as pd
from ml.ingest import pseudonym

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--timeseries", default="data/raw/df_timeseries_en.tsv.gz")
    p.add_argument("--posts", default="data/processed/posts.csv")
    p.add_argument("--out", default="data/processed/followers.csv")
    a = p.parse_args()
    salt = os.environ.get("ANON_SALT")
    if not salt:
        raise SystemExit("Set ANON_SALT to the value used for ingest")
    wanted = set(pd.read_csv(a.posts, usecols=["creator"]).creator)
    parts = []
    for chunk in pd.read_csv(a.timeseries, sep="\t", usecols=["channel", "datetime", "subs"],
                             chunksize=1_000_000):
        ids = pd.Series(chunk.channel.dropna().unique())
        chunk["creator"] = chunk.channel.map(dict(zip(ids, pseudonym(ids, salt))))
        parts.append(chunk.loc[chunk.creator.isin(wanted), ["creator", "datetime", "subs"]])
    out = pd.concat(parts).rename(columns={"datetime": "date"}).dropna()
    if out.empty:
        raise SystemExit("No matching creators. Check ANON_SALT.")
    out.to_csv(a.out, index=False)
    print(f"{out.creator.nunique()} of {len(wanted)} creators have subscriber counts")

if __name__ == "__main__":
    main()
