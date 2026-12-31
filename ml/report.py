"""Build the competition PDF (5 pages at most) from real result files. Nothing is typed in."""
import argparse
import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table
from ml.disclosures import EVALUATION, SCOPE
from ml.synthetic import is_synthetic

def build(data="data", out="report.pdf"):
    data, st = Path(data), getSampleStyleSheet()
    def read(*parts):
        f = data.joinpath(*parts)
        return json.loads(f.read_text()) if f.exists() else {}
    story = []
    def head(t):
        story.append(Paragraph(t, st["Heading2"]))
    def text(t):
        story.append(Paragraph(t, st["BodyText"]))
    def table(rows):
        if len(rows) < 2:
            return text("<i>Not run yet.</i>")
        story.append(Table([[str(c) for c in r] for r in rows], hAlign="LEFT",
                           style=[("GRID", (0, 0), (-1, -1), .4, colors.grey),
                                  ("FONTSIZE", (0, 0), (-1, -1), 8)]))
    def num(x):
        return f"{x:.3f}" if isinstance(x, float) else x

    q, m = read("processed", "quality.json"), read("model", "evaluation.json")
    pt, llm = read("model", "plan_test.json"), read("model", "llm_baseline.json")
    story.append(Paragraph("Mitvyantra AI: Spend It Right", st["Title"]))
    fake = is_synthetic(data)
    if fake:
        text("<b>SYNTHETIC DEMO DATA. Not evidence. Do not submit this file.</b>")
    text(f"<b>{EVALUATION} {SCOPE}</b>")
    head("1. Data")
    text("Generated synthetic data that only exercises the software, not YouNiverse data. Prices are simulated." if fake else
         "YouNiverse (Ribeiro and West, ICWSM 2021), CC BY 4.0, zenodo.org/records/4650046. "
         "A seeded sample of Howto and Style channels, posts from 2017. Posts under 60 days old "
         "at crawl time are removed. Creator and video IDs are HMAC-SHA256 pseudonyms. Prices are simulated.")
    table([["Measure", "Value"]] + [[k, q[k]] for k in
          ("rows_in", "rows_out", "creators", "duplicates", "conflicting_duplicates", "negative_views", "crawled_before_upload",
           "too_new", "first", "last") if k in q])
    head("2. Model")
    text("Target: log views of a post minus the median log views of the creator's previous 10 posts "
         "(5 needed). Ridge, random forest and gradient boosting are compared on a validation period. "
         "The 80% range uses quantile boosting with conformal calibration on a later slice. "
         "Splits are by date: 60% train, 15% validation, 10% calibration, 15% test.")
    text("Prediction origin: a post's publication date. Known then: publication dates and counts "
         "of earlier posts. Recorded later: every view and like count used in history features, "
         "title, tags, duration, and the channel attributes used for sampling.")
    head("3. Retrospective test results")
    mae = m.get("test_mae_log", {})
    table([["Predictor (all test posts)", "MAE on log views"]] + [[k, num(v)] for k, v in mae.items()])
    if m:
        text(f"Chosen model: {m['chosen']}. Share of results inside the 80% range: "
             f"{m['coverage_of_80_range']:.1%}. RMSE {m['test_rmse_log']:.3f}, R2 {m['test_r2']:.3f}.")
        text(f"MAE without momentum and format features: {num(m.get('mae_log_without_momentum_and_format'))}.")
        table([["Format", "Posts", "Model MAE", "Median MAE", "Coverage"]] +
              [[f, v["n"], num(v["model_mae"]), num(v["median_mae"]), num(v["coverage"])]
               for f, v in m["by_format"].items()])
    head("Language-model baseline (same sampled posts)")
    table([["Predictor", "MAE on log views"]] + [[k, num(v)] for k, v in llm.get("mae_log", {}).items()])
    if llm:
        text(f"{llm['posts']} posts, {llm['skipped']} skipped, language model {llm['llm']}.")
    head("Plan backtest: later views at the same budget (two pool rules)")
    table([["Pool | price rule", "Compared with", "Our views", "Their views", "Cutoffs won"]] +
          [[rule, base, v["our_views"], v["their_views"], f"{v['cutoffs_won']}/{v['cutoffs']}"]
           for rule, group in pt.items() for base, v in group.items()])
    head("4. Agents and allocation")
    text("Trend Scout forecasts each topic's share of posts and is used only when it beats a no-change "
         "forecast in earlier backtest windows; its range is "
         "measured on later ones. Campaign Auditor checks like rate against the group, frequent view "
         "spikes, topic fit and terms to avoid. Integer programming allocates the budget: a creator "
         "flagged for checking or lacking data counts at the low estimate, gets one post and at most "
         "15% of budget, and such creators share at most 30%. A language model, when configured, reads "
         "intent and topics; it supplies no figures.")
    head("5. Limits and reproduction")
    text("English-only data ending in 2019. View counts were recorded at crawl time, after posting. "
         "No comments, reach or audience demographics. Sampled posts are ordinary uploads, not paid "
         "campaigns. The backtest is shown with a hindsight pool (two later posts) and an "
         "all-known pool; its windows overlap. Unusual numbers are something to check, not proof.")
    text("Reproduce: ml.sample_youniverse, ml/ingest.py, ml/train.py, ml.followers, ml.plantest, "
         "ml.llm_baseline, ml.report (see README).")
    doc = SimpleDocTemplate(str(out))
    def stamp(canvas, _):
        if fake:
            canvas.setFont("Helvetica-Bold", 10)
            canvas.drawString(72, 24, "SYNTHETIC DEMO DATA - NOT EVIDENCE")
    doc.build(story, onFirstPage=stamp, onLaterPages=stamp)
    if doc.page > 5:
        Path(out).unlink()
        raise ValueError(f"The report is {doc.page} pages; the limit is 5")
    return doc.page

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data")
    p.add_argument("--out", default="report.pdf")
    a = p.parse_args()
    print(f"{a.out}: {build(a.data, a.out)} page(s)")
