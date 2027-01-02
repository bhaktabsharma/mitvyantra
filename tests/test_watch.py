import pandas as pd

from ml.agents import audit


def test_jump_and_uneven_likes_are_noted_without_changing_status():
    posts = pd.DataFrame({"creator": "a", "upload_date": pd.date_range("2019-01-01", periods=20), "title": "sunscreen",
                          "tags": "", "target": [0.0] * 19 + [3.0], "view_count": 1000, "like_count": [10, 100] * 10})
    out = audit(posts, pd.Timestamp("2020-01-01"), ["sunscreen"]).loc["a"]
    assert "10x" in out.notes and "vary widely" in out.notes and out.status == "no unusual pattern"
