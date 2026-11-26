"""FLEURS: inspect the repository, select sentences, extract only the WAV files that are needed.

Repository layout (google/fleurs): data/<lang>/<split>.tsv holds one recording per line,
data/<lang>/audio/<split>.tar.gz holds the WAV files. The TSV files have no header; their
seven tab-separated fields are listed in TSV_COLUMNS.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tarfile
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from huggingface_hub import HfApi, hf_hub_download  # noqa: E402

TSV_COLUMNS = ("id", "file_name", "raw_transcription", "transcription", "characters", "num_samples", "gender")
_SAFE_WAV_NAME = re.compile(r"^[A-Za-z0-9_-]+\.wav$")
DOWNLOAD_ATTEMPTS = 6


@dataclass(frozen=True)
class Recording:
    lang: str
    sentence_id: int
    file_name: str
    raw_transcription: str
    num_samples: int
    gender: str


def tsv_repo_path(lang: str, split: str) -> str:
    return f"data/{lang}/{split}.tsv"


def archive_repo_path(lang: str, split: str) -> str:
    return f"data/{lang}/audio/{split}.tar.gz"


def sha256_file(path: str | Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def read_tsv(path: str | Path, lang: str) -> list[Recording]:
    rows = []
    with open(path, encoding="utf-8", newline="") as f:
        for lineno, line in enumerate(f, 1):
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) != len(TSV_COLUMNS):
                raise ValueError(f"{path}:{lineno}: expected {len(TSV_COLUMNS)} fields, got {len(fields)}")
            rows.append(Recording(lang, int(fields[0]), fields[1], fields[2], int(fields[5]), fields[6]))
    return rows


def selection_key(seed: int, sentence_id: int) -> str:
    return hashlib.sha256(f"{seed}:{sentence_id}".encode("ascii")).hexdigest()


def select_sentence_ids(ids_by_lang: dict[str, set[int]], n: int, seed: int) -> list[int]:
    """The n sentence IDs present in every language with the smallest SHA-256("<seed>:<id>").

    Stable across Python and NumPy versions. Returned in that (pseudo-random) order.
    """
    common = set.intersection(*(set(ids) for ids in ids_by_lang.values()))
    if len(common) < n:
        raise ValueError(f"only {len(common)} sentence IDs are shared by all languages, need {n}")
    return sorted(common, key=lambda i: (selection_key(seed, i), i))[:n]


def first_recording(recordings: list[Recording], sentence_id: int) -> Recording:
    """Exactly one recording per sentence and language: the first by file name."""
    candidates = [r for r in recordings if r.sentence_id == sentence_id]
    if not candidates:
        raise KeyError(sentence_id)
    return min(candidates, key=lambda r: r.file_name)


def download(ds: dict, repo_path: str, log: Callable[[str], None] = print) -> Path:
    """Download into the Hugging Face cache, retrying on network errors (partial files are resumed)."""
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            return Path(hf_hub_download(ds["repo_id"], repo_path, repo_type="dataset", revision=ds["revision"]))
        except OSError as exc:  # requests' connection errors derive from OSError
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if attempt == DOWNLOAD_ATTEMPTS or (status is not None and status < 500):
                raise
            log(f"download of {repo_path} failed ({type(exc).__name__}); retry {attempt}/{DOWNLOAD_ATTEMPTS - 1}")
            time.sleep(10 * attempt)
    raise AssertionError("unreachable")


def lfs_sha256(ds: dict, repo_paths: list[str]) -> dict[str, str]:
    infos = HfApi().get_paths_info(ds["repo_id"], repo_paths, repo_type="dataset", revision=ds["revision"])
    return {i.path: i.lfs.sha256 for i in infos if getattr(i, "lfs", None)}


def extract_members(archive: Path, wanted: set[str], out_dir: Path) -> set[str]:
    """Stream through a .tar.gz and write only the members whose base name is in ``wanted``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    found: set[str] = set()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            if not member.isfile():
                continue
            name = PurePosixPath(member.name).name
            if name not in wanted or name in found:
                continue
            if not _SAFE_WAV_NAME.match(name):
                raise ValueError(f"unexpected member name in {archive}: {member.name!r}")
            src = tar.extractfile(member)
            tmp = out_dir / (name + ".part")
            with open(tmp, "wb") as dst:
                shutil.copyfileobj(src, dst)
            os.replace(tmp, out_dir / name)
            found.add(name)
            if found == wanted:
                break
    return found


def inspect(cfg: dict, log: Callable[[str], None] = print) -> None:
    """Show repository layout, download sizes and the columns of one transcript file."""
    ds = cfg["dataset"]
    langs = list(cfg["languages"])
    paths = [tsv_repo_path(l, ds["split"]) for l in langs] + [archive_repo_path(l, ds["split"]) for l in langs]
    infos = {i.path: i for i in HfApi().get_paths_info(ds["repo_id"], paths, repo_type="dataset",
                                                         revision=ds["revision"])}
    log(f"{ds['repo_id']} @ {ds['revision']}  split={ds['split']}")
    log(f"{'language':9s} {'transcripts':>12s} {'audio archive':>14s}")
    total = 0
    for l in langs:
        t, a = infos[tsv_repo_path(l, ds["split"])], infos[archive_repo_path(l, ds["split"])]
        total += a.size
        flag = "  > 1 GB!" if a.size > 1e9 else ""
        log(f"{l:9s} {t.size / 1e3:9.0f} kB {a.size / 1e6:11.1f} MB{flag}")
    log(f"total audio download: {total / 1e9:.2f} GB")
    ref = cfg["reference_language"]
    path = download(ds, tsv_repo_path(ref, ds["split"]), log)
    first = path.read_text(encoding="utf-8").splitlines()[0].split("\t")
    log(f"columns of {tsv_repo_path(ref, ds['split'])} (no header row):")
    for name, value in zip(TSV_COLUMNS, first):
        log(f"  {name:18s} {value[:80]!r}")


def prepare(cfg: dict, data_dir: Path, log: Callable[[str], None] = print) -> tuple[list[dict], dict]:
    """Select the sentences and make sure their WAV files exist locally.

    Returns the selection (one entry per language and sentence, in selection order) and
    source metadata (revision, file hashes, number of shared IDs).
    """
    ds = cfg["dataset"]
    split = ds["split"]
    langs = list(cfg["languages"])
    sel = cfg["selection"]
    meta_path = data_dir / "source.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    if meta.get("revision") != ds["revision"]:
        meta = {}

    recordings: dict[str, list[Recording]] = {}
    tsv_hashes = {}
    for lang in langs:
        path = download(ds, tsv_repo_path(lang, split), log)
        recordings[lang] = read_tsv(path, lang)
        tsv_hashes[tsv_repo_path(lang, split)] = sha256_file(path)

    ids_by_lang = {lang: {r.sentence_id for r in recs} for lang, recs in recordings.items()}
    n_common = len(set.intersection(*ids_by_lang.values()))
    ids = select_sentence_ids(ids_by_lang, int(sel["n_sentences"]), int(sel["seed"]))

    archive_hashes = dict(meta.get("archive_sha256", {}))
    selection = []
    for lang in langs:
        chosen = [first_recording(recordings[lang], sid) for sid in ids]
        out_dir = data_dir / "audio" / lang
        missing = {r.file_name for r in chosen if not (out_dir / r.file_name).is_file()}
        repo_path = archive_repo_path(lang, split)
        if missing:
            expected = lfs_sha256(ds, [repo_path])[repo_path]
            log(f"{lang}: fetching {repo_path} (Hugging Face cache) ...")
            archive = download(ds, repo_path, log)
            digest = sha256_file(archive)
            if digest != expected:
                raise RuntimeError(f"{repo_path}: SHA-256 {digest} does not match the LFS hash {expected}")
            archive_hashes[repo_path] = digest
            found = extract_members(archive, missing, out_dir)
            if found != missing:
                raise RuntimeError(f"{repo_path}: missing members {sorted(missing - found)}")
            log(f"{lang}: extracted {len(found)} WAV files to {out_dir}")
        for index, r in enumerate(chosen):
            wav = out_dir / r.file_name
            selection.append({
                "lang": lang, "sentence_id": r.sentence_id, "sentence_index": index,
                "file_name": r.file_name, "raw_transcription": r.raw_transcription,
                "num_samples": r.num_samples, "gender": r.gender,
                "wav": str(wav), "wav_sha256": sha256_file(wav),
            })

    if any(archive_repo_path(l, split) not in archive_hashes for l in langs):
        archive_hashes.update(lfs_sha256(ds, [archive_repo_path(l, split) for l in langs]))
    meta = {
        "repo_id": ds["repo_id"], "revision": ds["revision"], "split": split,
        "shared_sentence_ids": n_common, "tsv_sha256": tsv_hashes,
        "archive_sha256": {archive_repo_path(l, split): archive_hashes[archive_repo_path(l, split)] for l in langs},
    }
    data_dir.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return selection, meta
