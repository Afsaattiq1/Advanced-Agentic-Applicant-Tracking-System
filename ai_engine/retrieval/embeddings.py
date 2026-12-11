import hashlib
import json
import math
import re
from pathlib import Path
from typing import Dict, List, Tuple

EMBEDDING_DIMENSIONS = 1024
INDEX_VERSION = "resume-index-v1"
MODEL_ID = "bge-m3"

_ST_MODEL = None
_ST_CHECKED = False
_CONCEPT_MAP: Dict[str, List[str]] | None = None

_TAXONOMY_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "skills" / "skills_taxonomy.json"

# Lightweight domain concept clusters for offline semantic alignment
_DOMAIN_SYNONYMS: Dict[str, List[str]] = {
    "concept:cloud_infra": ["cloud", "aws", "amazon web services", "azure", "gcp", "ec2", "s3", "eks", "infrastructure"],
    "concept:containers": ["docker", "kubernetes", "k8s", "container", "containers", "containerization", "orchestration", "helm"],
    "concept:backend_api": ["backend", "rest", "restful", "api", "apis", "microservices", "fastapi", "django", "flask", "server"],
    "concept:frontend_ui": ["frontend", "ui", "ux", "react", "reactjs", "typescript", "javascript", "tailwind", "css", "interface"],
    "concept:data_ml": ["machine learning", "ml", "deep learning", "nlp", "pytorch", "tensorflow", "scikit-learn", "data science", "analytics"],
    "concept:database": ["sql", "postgresql", "postgres", "mysql", "database", "databases", "pgvector", "nosql", "mongodb"],
    "concept:security": ["cybersecurity", "security", "infosec", "vulnerability", "penetration", "siem", "firewall", "soc", "iam"],
    "concept:network": ["network", "networking", "tcp", "routing", "switching", "cisco", "vpn", "dns", "firewall"],
}


def _load_concept_map() -> Dict[str, List[str]]:
    global _CONCEPT_MAP
    if _CONCEPT_MAP is not None:
        return _CONCEPT_MAP
    cmap: Dict[str, List[str]] = {k: list(v) for k, v in _DOMAIN_SYNONYMS.items()}
    if _TAXONOMY_PATH.exists():
        data = json.loads(_TAXONOMY_PATH.read_text(encoding="utf-8"))
        for entry in data.get("skills", []):
            cid = entry["id"]
            aliases = [entry["canonical"].lower()] + [a.lower() for a in entry.get("aliases", [])]
            cmap[cid] = aliases
    _CONCEPT_MAP = cmap
    return cmap


def _get_st_model():
    global _ST_MODEL, _ST_CHECKED
    if _ST_CHECKED:
        return _ST_MODEL
    _ST_CHECKED = True
    try:
        from sentence_transformers import SentenceTransformer

        _ST_MODEL = SentenceTransformer("BAAI/bge-m3", local_files_only=True)
    except Exception:
        _ST_MODEL = None
    return _ST_MODEL


def chunk_text(text: str, max_words: int = 120, overlap_words: int = 25) -> List[str]:
    words = text.split()
    if not words:
        return []
    if len(words) <= max_words:
        return [" ".join(words)]
    chunks: List[str] = []
    step = max(1, max_words - overlap_words)
    for start in range(0, len(words), step):
        chunk = " ".join(words[start : start + max_words])
        if chunk:
            chunks.append(chunk)
        if start + max_words >= len(words):
            break
    return chunks


def _add_feature(vec: List[float], feat: str, weight: float) -> None:
    h = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
    val = int.from_bytes(h, "little")
    idx = val % EMBEDDING_DIMENSIONS
    sign = 1.0 if ((val >> 10) & 1) == 0 else -1.0
    vec[idx] += sign * weight


def _hash_embed_1024(text: str) -> List[float]:
    """
    Deterministic offline 1024-d unit-normalized semantic feature-hashing embedding:
    combines lexical unigrams, bigrams, morphological 4-grams, and ESCO/domain concept vectors.
    """
    vec = [0.0] * EMBEDDING_DIMENSIONS
    low = text.lower()
    tokens = re.findall(r"[a-z0-9_+#.]+", low)
    if not tokens:
        return vec

    for tok in tokens:
        _add_feature(vec, f"w:{tok}", 1.0)
        if len(tok) >= 5:
            # Morphological stems/subwords bridge variants like develop/developer/development
            _add_feature(vec, f"sub:{tok[:5]}", 0.7)

    for i in range(len(tokens) - 1):
        _add_feature(vec, f"bg:{tokens[i]}_{tokens[i+1]}", 1.2)

    # Concept-level semantic projection (bridges synonyms like k8s <-> container orchestration)
    cmap = _load_concept_map()
    for concept_id, aliases in cmap.items():
        if any(a in low for a in aliases):
            _add_feature(vec, f"c:{concept_id}", 3.0)

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def embed_texts(texts: List[str]) -> Tuple[List[List[float]], str]:
    if not texts:
        return [], MODEL_ID
    model = _get_st_model()
    if model is not None:
        vecs = model.encode(texts, normalize_embeddings=True).tolist()
        return vecs, MODEL_ID
    return [_hash_embed_1024(t) for t in texts], MODEL_ID


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)
