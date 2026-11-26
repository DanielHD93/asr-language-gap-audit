"""Optional "telefon" condition: narrow-band channel plus white noise."""

from __future__ import annotations

from math import gcd

import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt


def bandlimit(audio: np.ndarray, sr: int, resample_hz: int, band_hz: tuple[float, float], order: int) -> np.ndarray:
    """Down to ``resample_hz``, zero-phase Butterworth band-pass, back up to ``sr``. Length is preserved."""
    g = gcd(sr, resample_hz)
    up, down = resample_hz // g, sr // g
    x = resample_poly(np.asarray(audio, dtype=np.float64), up, down)
    sos = butter(order, list(band_hz), btype="bandpass", fs=resample_hz, output="sos")
    x = sosfiltfilt(sos, x)
    x = resample_poly(x, down, up)
    if len(x) < len(audio):
        x = np.pad(x, (0, len(audio) - len(x)))
    return x[: len(audio)]


def add_white_noise(x: np.ndarray, snr_db: float, seed: int) -> np.ndarray:
    """Gaussian white noise at ``snr_db`` relative to the mean power of the whole clip."""
    power = float(np.mean(np.square(x)))
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(len(x)) * np.sqrt(power / 10 ** (snr_db / 10))
    return x + noise


def telephone(audio: np.ndarray, sr: int, params: dict, seed: int) -> np.ndarray:
    x = bandlimit(audio, sr, int(params["resample_hz"]), tuple(params["band_hz"]), int(params["filter_order"]))
    return add_white_noise(x, float(params["snr_db"]), seed).astype(np.float32)
