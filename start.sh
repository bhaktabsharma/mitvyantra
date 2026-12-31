#!/bin/sh
# Real posts if present (retrained here to avoid library version mismatches), else synthetic demo.
if [ -f data/processed/posts.csv ]; then
  [ -f data/model/intel.joblib ] || python -m ml.train
else
  export DATA_DIR=data_demo
  python -m app.demo
fi
exec uvicorn app.server:app --host "${HOST:-0.0.0.0}" --port "${PORT:-8000}"
