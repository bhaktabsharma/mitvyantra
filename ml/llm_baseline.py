"""Ask a language model to guess test posts from the same facts the model gets."""
import argparse
import json
import os
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from ml.train import FEATURES, features, mae

PROMPT = ("Predict the view count of each YouTube post from these facts only. usual_views is the "
          "creator's recent median. momentum is the mean ln(views/usual) of the last 3 posts. "
          "fmt_lift is that figure for posts of the same format, shrunk toward 0; n_fmt counts "
          "them. Reply with only a JSON array of numbers, one per post, in order.\n")

def evaluate(posts, model, ask, n=200, batch=20):
    d = features(posts)
    test = d[d.split == "test"]
    test = test.sample(min(n, len(test)), random_state=42)
    facts = test[FEATURES].rename(columns={"usual_log_views": "usual_views"})
    facts["usual_views"] = np.expm1(test.usual_log_views).round()
    kept, guesses = [], []
    for start in range(0, len(test), batch):
        part = facts.iloc[start:start + batch]
        for _ in range(2):  # one retry for a malformed reply
            text = ask(PROMPT + part.round(3).to_json(orient="records"))
            try:
                values = json.loads(text[text.find("["):text.rfind("]") + 1])
            except json.JSONDecodeError:
                continue
            if len(values) == len(part) and all(
                    isinstance(v, (int, float)) and v >= 0 for v in values):
                kept += list(part.index)
                guesses += values
                break
    if not kept:
        raise ValueError("The language model returned no usable answers")
    t = test.loc[kept]
    y, usual = t.target.to_numpy(), t.usual_log_views.to_numpy()
    report = {"posts": len(kept), "skipped": len(test) - len(kept), "mae_log": {
        "model": mae(y, model["point"].predict(t[model["features"]])),
        "language_model": mae(y, np.log1p(guesses) - usual),
        "recent_average": mae(y, np.log1p(t.recent_avg_views.to_numpy()) - usual)}}
    return report, dict(zip(t.post, guesses))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    p.add_argument("--n", type=int, default=200)
    a = p.parse_args()
    import anthropic
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    name = os.environ.get("LLM_MODEL", "claude-haiku-5-5")

    def ask(prompt):
        reply = client.messages.create(model=name, max_tokens=4000,
                                       messages=[{"role": "user", "content": prompt}])
        return "".join(b.text for b in reply.content if b.type == "text")

    data = Path(a.data)
    report, guesses = evaluate(pd.read_csv(data / "processed" / "posts.csv"),
                               joblib.load(data / "model" / "intel.joblib"), ask, a.n)
    (data / "model" / "llm_baseline.json").write_text(json.dumps(
        {**report, "llm": name, "prompt": PROMPT, "guesses": guesses}, indent=2))
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
