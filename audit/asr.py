"""Transcription with faster-whisper. One JSON line per recording, written immediately; reruns skip finished work."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf

from . import degrade, system


def decoding_config(cfg: dict) -> dict:
    m = cfg["model"]
    keys = ("repo_id", "revision", "device", "compute_type", "cpu_threads", "beam_size",
            "condition_on_previous_text", "vad_filter", "sampling_seed", "language_id")
    return {k: m[k] for k in keys}


def condition_id(cfg: dict, condition: str) -> str:
    """Fingerprint of everything that changes the model output for this condition."""
    params = cfg["telefon"] if condition == "telefon" else {}
    blob = json.dumps({"decoding": decoding_config(cfg), "condition": condition, "params": params}, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def record_seed(base: int, *parts: object) -> int:
    """Per-recording seed, independent of processing order (so resumed runs draw the same numbers)."""
    text = ":".join(str(p) for p in (base, *parts))
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:4], "big")


def load_audio(path: str | Path, expected_sr: int) -> np.ndarray:
    """Read a WAV with soundfile (not PyAV) and return mono float32 at the dataset rate."""
    data, sr = sf.read(str(path), dtype="float32", always_2d=False)
    if sr != expected_sr:
        raise ValueError(f"{path}: sample rate {sr}, expected {expected_sr}")
    if data.ndim == 2:
        data = data.mean(axis=1)
    return np.ascontiguousarray(data, dtype=np.float32)


def record_key(rec: dict) -> tuple[str, str, int]:
    return rec["condition"], rec["lang"], int(rec["sentence_id"])


class ResultStore:
    """Append-only JSONL file of per-recording results."""

    def __init__(self, path: Path, log: Callable[[str], None] = print):
        self.path = Path(path)
        self.records: dict[tuple[str, str, int], dict] = {}
        self._log = log
        self._load()

    def _add(self, rec: dict, where: str) -> None:
        key = record_key(rec)
        if key in self.records:
            raise ValueError(f"{self.path}: duplicate record {key} ({where})")
        self.records[key] = rec

    def _load(self) -> None:
        if not self.path.exists():
            return
        data = self.path.read_bytes()
        lines = data.split(b"\n")
        tail = lines.pop()  # empty if the file ends with a newline
        for n, line in enumerate(lines, 1):
            if line.strip():
                self._add(json.loads(line), f"line {n}")
        if tail.strip():
            try:
                rec = json.loads(tail)
            except json.JSONDecodeError:
                self._log(f"note: dropping the incomplete last line of {self.path} (interrupted write)")
                with open(self.path, "r+b") as f:
                    f.truncate(len(data) - len(tail))
            else:
                self._add(rec, f"line {len(lines) + 1}")
                with open(self.path, "ab") as f:
                    f.write(b"\n")

    def append(self, rec: dict) -> None:
        self._add(rec, "new")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def finalize(self, cfg: dict) -> list[dict]:
        """Rewrite the file in canonical order (condition, language, selection order) and return the records."""
        conds = {c: i for i, c in enumerate(cfg["conditions"])}
        langs = {l: i for i, l in enumerate(cfg["languages"])}
        recs = sorted(self.records.values(), key=lambda r: (conds.get(r["condition"], len(conds)),
                                                            langs.get(r["lang"], len(langs)),
                                                            r["sentence_index"]))
        tmp = self.path.with_name(self.path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            for rec in recs:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        os.replace(tmp, self.path)
        return recs


class Transcriber:
    def __init__(self, cfg: dict):
        import ctranslate2
        from faster_whisper import WhisperModel
        from huggingface_hub import snapshot_download

        m = cfg["model"]
        self.m = m
        self._ct2 = ctranslate2
        try:
            self.model_dir = snapshot_download(m["repo_id"], revision=m["revision"], local_files_only=True)
        except Exception:  # not cached yet
            self.model_dir = snapshot_download(m["repo_id"], revision=m["revision"])
        t0 = time.perf_counter()
        self.model = WhisperModel(self.model_dir, device=m["device"], compute_type=m["compute_type"],
                                  cpu_threads=int(m["cpu_threads"]))
        self.load_seconds = time.perf_counter() - t0

    def transcribe(self, audio: np.ndarray, language: str, seed: int) -> tuple[str, list[dict], float]:
        self._ct2.set_random_seed(seed)
        t0 = time.perf_counter()
        segments, _info = self.model.transcribe(
            audio, language=language, task="transcribe", beam_size=int(self.m["beam_size"]),
            condition_on_previous_text=bool(self.m["condition_on_previous_text"]),
            vad_filter=bool(self.m["vad_filter"]),
        )
        segs = [{
            "start": round(s.start, 2), "end": round(s.end, 2), "text": s.text,
            "temperature": s.temperature, "avg_logprob": round(s.avg_logprob, 4),
            "compression_ratio": round(s.compression_ratio, 3), "no_speech_prob": round(s.no_speech_prob, 4),
        } for s in segments]
        seconds = time.perf_counter() - t0
        return "".join(s["text"] for s in segs).strip(), segs, seconds

    def detect_language(self, audio: np.ndarray) -> dict:
        t0 = time.perf_counter()
        language, probability, all_probs = self.model.detect_language(audio=audio)
        top = sorted(all_probs, key=lambda x: -x[1])[:5]
        return {"language": language, "probability": round(float(probability), 4),
                "top5": [[code, round(float(p), 4)] for code, p in top],
                "seconds": round(time.perf_counter() - t0, 3)}


def run(cfg: dict, selection: list[dict], store: ResultStore, limit: int,
        log: Callable[[str], None] = print) -> None:
    sr = int(cfg["dataset"]["sample_rate"])
    langs = list(cfg["languages"])
    entries = {(s["lang"], s["sentence_id"]): s for s in selection}
    ids = [s["sentence_id"] for s in sorted((s for s in selection if s["lang"] == langs[0]),
                                            key=lambda s: s["sentence_index"])][:limit]
    todo = []
    for cond in cfg["conditions"]:
        cid = condition_id(cfg, cond)
        for sid in ids:  # sentence-major, so an interrupted run still has complete parallel sets
            for lang in langs:
                rec = store.records.get((cond, lang, sid))
                if rec is None:
                    todo.append((cond, cid, sid, lang))
                elif rec["config_id"] != cid:
                    raise RuntimeError(
                        f"{store.path} holds results from a different model/condition configuration "
                        f"({rec['config_id']} vs {cid}). Use another --results-dir or remove the file.")
    done = len(ids) * len(langs) * len(cfg["conditions"]) - len(todo)
    if not todo:
        log(f"all {done} recordings already transcribed")
        return
    log(f"{done} recordings already done, {len(todo)} to go; loading model {cfg['model']['repo_id']} ...")
    env = system.environment()
    env_short = {"cpu": env["cpu"], "cpu_threads": int(cfg["model"]["cpu_threads"]),
                 "faster_whisper": env["packages"]["faster-whisper"], "ctranslate2": env["packages"]["ctranslate2"]}
    tr = Transcriber(cfg)
    log(f"model loaded in {tr.load_seconds:.1f} s")
    started = time.perf_counter()
    with system.keep_awake():
        for k, (cond, cid, sid, lang) in enumerate(todo, 1):
            entry = entries[(lang, sid)]
            audio = load_audio(entry["wav"], sr)
            if cond == "telefon":
                audio = degrade.telephone(audio, sr, cfg["telefon"], record_seed(cfg["telefon"]["seed"], lang, sid))
            whisper_lang = cfg["languages"][lang]["whisper"]
            text, segs, asr_seconds = tr.transcribe(
                audio, whisper_lang, record_seed(cfg["model"]["sampling_seed"], cond, lang, sid))
            lid = tr.detect_language(audio) if cfg["model"]["language_id"] else None
            store.append({
                "condition": cond, "lang": lang, "whisper_language": whisper_lang,
                "sentence_id": sid, "sentence_index": entry["sentence_index"],
                "file_name": entry["file_name"], "wav_sha256": entry["wav_sha256"], "gender": entry["gender"],
                "audio_seconds": round(len(audio) / sr, 3),
                "reference": entry["raw_transcription"], "hypothesis": text, "segments": segs,
                "asr_seconds": round(asr_seconds, 3), "lid": lid,
                "config_id": cid, "env": env_short,
            })
            elapsed = time.perf_counter() - started
            eta = elapsed / k * (len(todo) - k)
            log(f"[{k:4d}/{len(todo)}] {cond} {lang} id={sid:<5d} audio {len(audio) / sr:5.1f} s"
                f"  asr {asr_seconds:5.1f} s  eta {eta / 60:5.1f} min")
