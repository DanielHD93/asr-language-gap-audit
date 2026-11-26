"""Load and check config.yaml. Every run parameter comes from this file."""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

from .normalize import ZWNJ_MODES

CONDITIONS = ("sauber", "telefon")
SCRIPTS = ("latin", "cyrillic", "arabic")


class ConfigError(ValueError):
    pass


def load_config(path: str | Path) -> dict:
    path = Path(path)
    raw = path.read_bytes()
    cfg = yaml.safe_load(raw.decode("utf-8"))
    validate(cfg)
    cfg["_path"] = str(path)
    cfg["_sha256"] = hashlib.sha256(raw).hexdigest()
    return cfg


def _require(cfg: dict, *keys: str) -> None:
    for key in keys:
        if key not in cfg:
            raise ConfigError(f"config: missing key {key!r}")


def validate(cfg: dict) -> None:
    _require(cfg, "dataset", "selection", "reference_language", "languages", "model",
             "conditions", "telefon", "normalization", "script_fidelity", "statistics")
    _require(cfg["dataset"], "repo_id", "revision", "split", "sample_rate")
    _require(cfg["selection"], "n_sentences", "seed")
    _require(cfg["model"], "repo_id", "revision", "device", "compute_type", "cpu_threads", "beam_size",
             "condition_on_previous_text", "vad_filter", "sampling_seed", "language_id")
    _require(cfg["statistics"], "bootstrap_reps", "seed", "alpha", "delta_pp")

    langs = cfg["languages"]
    if not isinstance(langs, dict) or len(langs) < 2:
        raise ConfigError("config: 'languages' needs at least two entries")
    for code, spec in langs.items():
        _require(spec, "whisper", "name_de", "name_en", "script", "typical_letters")
        if spec["script"] not in SCRIPTS:
            raise ConfigError(f"config: {code}: unknown script {spec['script']!r}")
    if cfg["reference_language"] not in langs:
        raise ConfigError("config: reference_language must be one of the languages")
    if not cfg["conditions"] or any(c not in CONDITIONS for c in cfg["conditions"]):
        raise ConfigError(f"config: conditions must be a non-empty subset of {CONDITIONS}")
    if len(set(cfg["conditions"])) != len(cfg["conditions"]):
        raise ConfigError("config: duplicate condition")
    if int(cfg["selection"]["n_sentences"]) < 2:
        raise ConfigError("config: n_sentences must be at least 2")
    if cfg["normalization"].get("zwnj") not in ZWNJ_MODES:
        raise ConfigError(f"config: normalization.zwnj must be one of {ZWNJ_MODES}")
    share = float(cfg["script_fidelity"].get("min_share", -1))
    if not 0 < share <= 1:
        raise ConfigError("config: script_fidelity.min_share must be in (0, 1]")
    st = cfg["statistics"]
    if int(st["bootstrap_reps"]) < 100:
        raise ConfigError("config: bootstrap_reps must be at least 100")
    if not 0 < float(st["alpha"]) < 1:
        raise ConfigError("config: alpha must be in (0, 1)")


def language_codes(cfg: dict) -> list[str]:
    return list(cfg["languages"])


def comparison_languages(cfg: dict) -> list[str]:
    return [code for code in cfg["languages"] if code != cfg["reference_language"]]


def typical_letters(cfg: dict, code: str) -> list[str]:
    return cfg["languages"][code]["typical_letters"].split()
