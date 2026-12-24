from __future__ import annotations

import json
from pathlib import Path

import pytest

from atidorem.audio_fx import AudioFxSettings
from atidorem.db import Repository
from atidorem.media_audio import build_media_audio_config
from atidorem.paths import AppPaths

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


def test_media_config_contains_reverb_and_channel_gains(tmp_path: Path) -> None:
    paths = AppPaths(tmp_path / "data")
    paths.ensure()
    repo = Repository(paths.db_path)
    fx = AudioFxSettings(
        reverb_preset="classroom",
        reverb_mix=0.18,
        crossfeed_preset="standard",
        balance=0.25,
        right_trim_db=-6.0,
    )
    config = build_media_audio_config(repo, None, None, fx)
    assert config["target"] is None
    assert config["sampleRate"] == 48000
    assert len(config["reverb"]["left"]) == len(config["reverb"]["right"]) > 20000
    assert config["reverb"]["mix"] == 0.18
    assert config["crossfeed"]["cutoff_hz"] == 3200.0
    assert config["leftGain"] == pytest.approx(0.75, rel=1e-4)
    assert config["rightGain"] == pytest.approx(10.0 ** (-6.0 / 20.0), rel=1e-4)
    json.dumps(config)
    repo.close()


def test_media_config_builds_target_fir_and_safe_preamp(tmp_path: Path) -> None:
    paths = AppPaths(tmp_path / "data")
    paths.ensure()
    repo = Repository(paths.db_path)
    source = repo.add_headphone(
        "Media source", FIXTURES / "Sennheiser HD 480 Pro L.csv", 500, 20, 20000
    )
    target = repo.add_headphone(
        "Media target", FIXTURES / "Sennheiser HD 660S2.csv", 500, 20, 20000
    )
    config = build_media_audio_config(
        repo,
        source.id,
        target.id,
        AudioFxSettings(reverb_preset="off", crossfeed_preset="off"),
    )
    target_config = config["target"]
    assert target_config is not None
    assert target_config["name"].startswith("Media source")
    assert len(target_config["fir"]) >= 4096
    assert 0.0 < target_config["preamp"] <= 1.0
    assert config["reverb"] is None
    assert config["crossfeed"] is None
    json.dumps(config)
    repo.close()
