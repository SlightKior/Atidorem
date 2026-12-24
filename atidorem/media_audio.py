"""Build the real-time WebAudio configuration used by Atidorem video mode.

The video path deliberately runs inside Chromium's audio graph, so audio stays
sample-locked to the video element.  It reuses Atidorem's curve/FIR and room
impulse generators; the offline music renderer is left untouched.
"""

from __future__ import annotations

import math

import numpy as np

from .audio_fx import AudioFxSettings, _room_impulse
from .curves import correction_curve, load_curve_file
from .dsp import design_minimum_phase_fir

MEDIA_SAMPLE_RATE = 48000


def _peak_preamp(fir: np.ndarray) -> float:
    """Attenuate only when needed so a target FIR cannot exceed 0 dBFS."""
    size = 1
    while size < len(fir) * 2:
        size <<= 1
    magnitude = np.abs(np.fft.rfft(fir, n=size))
    peak = float(np.max(magnitude)) if magnitude.size else 1.0
    if not math.isfinite(peak) or peak <= 0.0:
        return 1.0
    return min(1.0, 1.0 / peak)


def build_media_audio_config(
    repository,
    source_id: int | None,
    target_id: int | None,
    fx: AudioFxSettings | None,
    sample_rate: int = MEDIA_SAMPLE_RATE,
) -> dict:
    """Serialize only data WebAudio needs for the current Atidorem rig."""
    config: dict = {
        "sampleRate": int(sample_rate),
        "target": None,
        "crossfeed": None,
        "reverb": None,
        "leftGain": 1.0,
        "rightGain": 1.0,
    }
    if source_id is not None and target_id is not None:
        source = repository.get_headphone(source_id)
        target = repository.get_headphone(target_id)
        if source is not None and target is not None:
            try:
                correction = correction_curve(
                    load_curve_file(source.curve_path),
                    load_curve_file(target.curve_path),
                )
                fir = design_minimum_phase_fir(correction, sample_rate)
                config["target"] = {
                    "name": f"{source.name} → {target.name}",
                    "fir": np.asarray(fir, dtype=np.float32).round(7).tolist(),
                    "preamp": float(_peak_preamp(fir)),
                }
            except Exception:
                config["target"] = None

    fx = fx or AudioFxSettings(reverb_preset="off")
    if fx.crossfeed_enabled:
        level_db, delay_ms, cutoff_hz = fx.crossfeed_params
        config["crossfeed"] = {
            "gain": float(10.0 ** (level_db / 20.0)),
            "delay_ms": float(delay_ms),
            "cutoff_hz": float(cutoff_hz),
        }
    if fx.reverb_enabled:
        config["reverb"] = {
            "mix": float(fx.reverb_mix),
            "left": np.asarray(_room_impulse(sample_rate, fx.reverb_preset, 0)).round(7).tolist(),
            "right": np.asarray(_room_impulse(sample_rate, fx.reverb_preset, 1)).round(7).tolist(),
        }

    left_gain = 10.0 ** (fx.left_trim_db / 20.0)
    right_gain = 10.0 ** (fx.right_trim_db / 20.0)
    if fx.balance > 0.0:
        left_gain *= max(0.0, 1.0 - fx.balance)
    elif fx.balance < 0.0:
        right_gain *= max(0.0, 1.0 + fx.balance)
    config["leftGain"] = float(left_gain)
    config["rightGain"] = float(right_gain)
    return config
