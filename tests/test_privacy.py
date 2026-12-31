import pandas as pd
import pytest
from ml.ingest import process, pseudonym
from ml.synthetic import fixture

def test_pseudonyms_are_deterministic_and_keyed():
    ids = pd.Series(["UC_x", "UC_y"])
    assert pseudonym(ids, "key-one").equals(pseudonym(ids, "key-one"))
    assert not set(pseudonym(ids, "key-one")) & set(pseudonym(ids, "key-two"))

def test_processed_output_has_no_raw_ids_or_key():
    raw = fixture(20)
    raw["channel_id"] = "UCraw-" + raw.channel_id
    raw["display_id"] = "VIDraw-" + raw.display_id
    text = process(raw, "secret-key-123456")[0].to_csv()
    assert not any(s in text for s in ("UCraw-", "VIDraw-", "secret-key-123456"))

def test_empty_and_invalid_input_is_rejected():
    for bad in (fixture(20).iloc[0:0], fixture(20).assign(view_count="n/a"),
                fixture(20).drop(columns="title")):
        with pytest.raises(ValueError):
            process(bad, "test-key-16chars")
