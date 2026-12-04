"""
Skill relationship model in the app (Stage 2, 6 Oct): does the student's skill cover the job's skill?

The trained cross-encoder (scripts/skill_relations/train_relation_model.ipynb) reads "student skill -> job skill"
and gives p_satisfies = P(SAME or NARROWER), i.e. the student's skill is the job's skill or a more specific one.
On both blind test sets it gave far fewer false "has it" than the cosine >= 0.7 rule (references.md, "Relationship
model vs the live rule").

How matching uses it (app/services/skill_profile.py, match_matrix):
  1. same skill (A8 canonical key)                    -> has it, no model needed
  2. SBERT cosine >= CANDIDATE_FLOOR (0.55)           -> the model decides: p_satisfies >= SATISFIES_CUTOFF
  3. cosine below the floor                           -> a gap
SBERT picks the candidates and the model re-ranks them ("retrieve, then re-rank": Nogueira & Cho 2019). On both
blind sets no real match had a cosine below 0.55 (lowest 0.551), so the floor loses no tested match.

A model folder can hold one model or a seed ensemble (seed_*/ sub-folders, run 6 on): the members' probabilities
are averaged (app/services/model_folder.py).

Off unless RELATION_MODEL_DIR is set in backend/.env (e.g. data/relation_model_esco_onet_v1_skillmap_v2_nli_rw3x20).
Off, or the folder missing, = the old rule (cosine >= 0.7), so the app never breaks because of the model.

Every scored pair is kept in data/relation_cache.json (not in git, like embedding_cache.npz), shared by all
students: module skills repeat across students and job skills across jobs, so after the first pages almost every
pair is already known. The cache is tied to the model folder name: a new model starts a new cache.
"""
import json
import os
import threading

import numpy as np

from app.config import settings
from app.services.model_folder import members

CANDIDATE_FLOOR = 0.55     # below: never the same skill on either blind set; the model is not asked
CACHE_FILE = "data/relation_cache.json"
BATCH = 64
MAX_LEN = 64
SATISFIES = 0              # class order of the training notebook: SATISFIES, RELATED, NOT (checked on load, below)


def _satisfies_index(model) -> int | None:
    """4 Dec (audit): the column of SATISFIES, read from the model's own labels (config.id2label). The two older model
    folders say LABEL_0..2, so a wrong RELATION_MODEL_DIR would otherwise be read at column 0 without any warning.
    None = the labels do not name SATISFIES: the model is refused."""
    labels = {int(k): str(v).strip().upper() for k, v in (getattr(model.config, "id2label", None) or {}).items()}
    hits = [i for i, v in labels.items() if v == "SATISFIES"]
    return hits[0] if len(hits) == 1 else None

_lock = threading.Lock()
_model = None              # [(tokeniser, model), ...] once loaded (one per seed); False = could not load
_cache: dict[str, float] | None = None
_cache_model = None


def model_dir() -> str:
    return (settings.relation_model_dir or "").strip()


def cutoff() -> float:
    return settings.relation_cutoff


def _load():
    """Load the model once. Any problem = False (the cosine rule is used), with one line in the server log."""
    global _model
    if _model is not None:
        return _model
    path = model_dir()
    if not path:
        _model = False
        return _model
    folders = members(path)
    if not folders:
        print(f"[relation] RELATION_MODEL_DIR={path} has no config.json (nor seed_*/ folders): using the cosine >= 0.7 rule")
        _model = False
        return _model
    try:
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        # 26 Oct (Bandit B615): our own trained model, read from local folders only. local_files_only=True means it can
        # never download (or silently replace) a model from the Hugging Face Hub, so there is no revision to pin.
        # Bandit B615: reviewed, local folder, no download
        _model = [(AutoTokenizer.from_pretrained(f, local_files_only=True),  # local model folder only (local_files_only=True), nothing downloaded  # nosec B615
                   AutoModelForSequenceClassification.from_pretrained(f, local_files_only=True).eval())  # local model folder only (local_files_only=True), nothing downloaded  # nosec B615
                  for f in folders]
        found = {_satisfies_index(m) for _, m in _model}
        if found != {SATISFIES}:
            print(f"[relation] {path}: the model's labels do not put SATISFIES at column {SATISFIES} ({found}). "
                  f"Using the cosine >= 0.7 rule")
            _model = False
            return _model
        print(f"[relation] model loaded: {os.path.basename(os.path.normpath(path))}"
              f"{f' ({len(folders)} seeds averaged)' if len(folders) > 1 else ''}, cut-off {cutoff()}")
    except Exception as e:                      # a broken download must not take the app down
        print(f"[relation] could not load {path}: {type(e).__name__}: {e}. Using the cosine >= 0.7 rule")
        _model = False
    return _model


def warm_up():
    """Load the model and its score cache now (8 Oct). Called once at start-up in a background thread
    (app/main.py), so the first student after a restart doesn't wait while three DeBERTa models load."""
    with _lock:
        if _load():
            _load_cache()


def enabled() -> bool:
    with _lock:
        return bool(_load())


def _key(a: str, b: str) -> str:
    return f"{a.strip().lower()}\x1f{b.strip().lower()}"


def _load_cache():
    global _cache, _cache_model
    name = os.path.basename(os.path.normpath(model_dir()))
    if _cache is not None and _cache_model == name:
        return
    _cache, _cache_model = {}, name
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            saved = json.load(f)
        if saved.get("model") == name:          # another model's scores are useless: start again
            _cache = saved.get("pairs", {})
    except (OSError, ValueError):
        pass


def _save_cache():
    # 26 Nov (deployment test): a cache that can't be written (read-only or full disk) must not break Job Matches; the
    # scores stay in memory and the next save tries again, as the embedding cache does (app/nlp/embedder.py)
    tmp = CACHE_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"model": _cache_model, "pairs": _cache}, f)
        os.replace(tmp, CACHE_FILE)             # never a half-written cache
    except OSError as e:
        print(f"[relation] could not save the score cache ({type(e).__name__}: {e}); will retry later")


def _score(a: list[str], b: list[str]) -> np.ndarray:
    """p_satisfies for each pair a[i] -> b[i] (same as evaluate_reference.py: softmax over the 3 classes, averaged
    over the seeds of an ensemble)."""
    import torch
    if not a:
        return np.zeros(0)
    total = np.zeros(len(a))
    with torch.no_grad():
        for tok, model in _model:
            out = []
            for i in range(0, len(a), BATCH):
                batch = tok(a[i:i + BATCH], b[i:i + BATCH], padding=True, truncation=True, max_length=MAX_LEN,
                            return_tensors="pt")
                out.append(torch.softmax(model(**batch).logits, dim=-1)[:, SATISFIES])
            total += torch.cat(out).numpy()
    return total / len(_model)


def p_satisfies(pairs: list[tuple[str, str]]) -> np.ndarray:
    """P(the student's skill a covers the job's skill b) for each (a, b); cached pairs are not scored again.
    Call only when enabled()."""
    with _lock:
        if not _load():
            raise RuntimeError("relationship model is off: check enabled() first")
        _load_cache()
        todo = sorted({_key(a, b): (a, b) for a, b in pairs if _key(a, b) not in _cache}.values())  # once per pair,
        # whatever the capitals ("Python -> SQL" and "python -> sql" are one pair)
        if todo:
            probs = _score([a for a, _ in todo], [b for _, b in todo])
            for (a, b), p in zip(todo, probs):
                _cache[_key(a, b)] = round(float(p), 4)
            _save_cache()
            print(f"[relation] scored {len(todo)} new pairs (cache {len(_cache)})")
        return np.array([_cache[_key(a, b)] for a, b in pairs], dtype=float)
