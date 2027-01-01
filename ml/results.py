"""One command from the raw YouNiverse files to results/, which holds aggregates only."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from ml.synthetic import is_synthetic

AGGREGATES = {"processed/quality.json": "data_quality.json", "model/evaluation.json": "evaluation.json",
              "model/plan_test.json": "plan_test.json", "model/ranking.json": "ranking.json", "model/ablation.json": "ablation.json",
              "model/llm_baseline.json": "llm_baseline.json"}


def steps(raw, data, categories, channels):
    sample, posts = data / "raw" / "sample.jsonl.gz", data / "processed" / "posts.csv"
    yield ["ml.sample_youniverse", "--channels", raw / "df_channels_en.tsv.gz", "--videos", raw / "yt_metadata_en.jsonl.gz",
           "--out", sample, "--categories", *categories, "--n-channels", str(channels)]
    yield ["ml.ingest", "--input", sample, "--outdir", data / "processed"]
    yield ["ml.ablate", "--posts", posts, "--outdir", data / "model"]
    yield ["ml.train", "--posts", posts, "--outdir", data / "model"]
    yield ["ml.followers", "--timeseries", raw / "df_timeseries_en.tsv.gz", "--posts", posts,
           "--out", data / "processed" / "followers.csv"]
    yield ["ml.plantest", "--data", data]
    yield ["ml.stats", "--data", data]
    if os.environ.get("ANTHROPIC_API_KEY"):
        yield ["ml.llm_baseline", "--data", data]


def export(data, out):
    if is_synthetic(data):
        raise ValueError("This is synthetic demo data. It is never written to results.")
    out.mkdir(parents=True, exist_ok=True)
    for source, name in AGGREGATES.items():
        (out / name).unlink(missing_ok=True)  # never leave a number from an older run
        if (data / source).exists():
            shutil.copy(data / source, out / name)
    return sorted(f.name for f in out.glob("*.json"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, default=Path("data/raw"))
    p.add_argument("--data", type=Path, default=Path("data"))
    p.add_argument("--out", type=Path, default=Path("results"))
    p.add_argument("--categories", nargs="+", default=["Howto & Style"])
    p.add_argument("--n-channels", type=int, default=500)
    p.add_argument("--export-only", action="store_true")
    a = p.parse_args()
    if not a.export_only:
        (a.data / "model" / "llm_baseline.json").unlink(missing_ok=True)
        for step in steps(a.raw, a.data, a.categories, a.n_channels):
            print(f"== {step[0]}", flush=True)
            subprocess.run([sys.executable, "-m", *map(str, step)], check=True)
    print("Wrote", ", ".join(export(a.data, a.out)))


if __name__ == "__main__":
    main()
