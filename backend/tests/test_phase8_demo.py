import pytest

from scripts import phase8_demo


def test_demo_selects_largest_verified_stage_without_using_partial_index(tmp_path, monkeypatch):
    attempted = []
    monkeypatch.setattr(phase8_demo, "stage_dir", lambda model, stage: tmp_path / model / stage)

    def verify(base, model, stage):
        attempted.append(stage)
        assert base == tmp_path / "e5-small" / stage
        assert model.model_id == "intfloat/multilingual-e5-small"
        if stage == "full":
            raise ValueError("Index does not cover the complete stage")

    monkeypatch.setattr(phase8_demo, "verify", verify)
    assert phase8_demo.select_stage() == ("pilot", tmp_path / "e5-small" / "pilot")
    assert attempted == ["full", "pilot"]
    with pytest.raises(RuntimeError, match="No requested"):
        phase8_demo.select_stage("full")
