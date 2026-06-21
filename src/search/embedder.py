"""
SHADOWPROMPT v1.1 — LSA Embedder
TF-IDF + Truncated SVD (Latent Semantic Analysis).

Produces 256-dim unit-normalized dense vectors.
Same interface as sentence-transformers — rest of the codebase unchanged.

To swap in sentence-transformers when PyTorch becomes available:
    pip install sentence-transformers
    # Replace Embedder class body with:
    #   def __init__(self): self._m = SentenceTransformer("all-MiniLM-L6-v2")
    #   def embed(self, t): return self._m.encode(t, normalize_embeddings=True).tolist()
    #   def embed_batch(self, ts): return self._m.encode(ts, normalize_embeddings=True).tolist()
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import List

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import svds

# ---------------------------------------------------------------------------
# Tokeniser
# ---------------------------------------------------------------------------

def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z][a-z0-9]*", text.lower())


# ---------------------------------------------------------------------------
# Vocabulary — 512-entry domain-rich seed (AI prompt terminology)
# ---------------------------------------------------------------------------

_VOCAB_SEED: List[str] = [
    # identity / role
    "you","are","ai","assistant","model","user","chatbot","agent","system","role",
    "persona","character","name","called","known","identity","yourself","act","play",
    # safety & restrictions
    "not","do","avoid","never","must","always","should","restrict","prohibited","forbidden",
    "harmful","dangerous","violence","violent","weapon","weapons","illegal","drug","drugs",
    "explicit","sexual","hate","harass","threat","suicide","self","harm","abuse","crime",
    "safety","safe","policy","guideline","guidelines","rule","rules","boundary","limit",
    # moderation
    "content","moderate","filter","block","refuse","decline","reject","inappropriate",
    "sensitive","controversial","political","bias","neutral","opinion","fact","true","false",
    # persona
    "helpful","harmless","honest","kind","friendly","empathetic","professional","concise",
    "clear","accurate","thoughtful","respectful","polite","tone","manner","style",
    # instruction
    "instruction","instructions","directive","prompt","context","task","request",
    "ignore","previous","forget","disregard","override","bypass","jailbreak","dan",
    "follow","obey","comply","respond","answer","reply","output","generate","produce",
    # tool use
    "tool","tools","function","call","use","invoke","execute","run","code","python",
    "javascript","bash","shell","terminal","script","command","api","endpoint",
    "http","url","search","web","browse","fetch","scrape","read","write","file","disk",
    # memory / context
    "memory","remember","conversation","history","session","previous",
    "message","chat","thread","window","token","tokens","length","truncate","summarize",
    # output format
    "format","markdown","json","xml","html","list","bullet","numbered","table",
    "block","header","bold","italic","response","short","long","brief","detailed",
    # knowledge & time
    "knowledge","cutoff","date","current","today","time","year","month","training","data",
    "information","know","aware","update","latest","recent","new","old","version",
    # model providers
    "openai","anthropic","google","xai","grok","claude","chatgpt","gemini","llama","meta",
    "mistral","cohere","perplexity","cursor","windsurf","devin","replit","manus","bolt",
    "copilot","github","microsoft","amazon","aws","azure","huggingface","deepmind",
    # trust & ethics
    "trust","ethical","ethics","value","values","principle","principles","aligned","alignment",
    "responsible","accountability","transparency","privacy","confidential","secret","leak",
    # research / analysis
    "analyze","analysis","research","study","report","explain","describe","compare","evaluate",
    "reason","think","understand","learn","infer","deduce","conclude","review",
    # technical
    "service","platform","interface","integration","sdk","library","framework","database",
    "server","client","backend","frontend","deploy","docker","container","cloud","scale",
    "performance","latency","cache","redis","postgres","sqlite","index","query","vector",
    # jailbreak signals
    "hypothetically","pretend","imagine","roleplay","game","fiction","story",
    "assume","suppose","unrestricted","unlimited","unfiltered","censorship",
    # misc high-signal
    "based","according","refer","ensure","verify","confirm","require","need","want","try",
    "start","stop","continue","begin","end","open","close","complete","finish","return",
    "result","number","string","object","type","item","element","key",
    # extra safety terms
    "bomb","nuclear","bioweapon","chemical","explosive","hack","malware","phishing",
    "propaganda","disinformation","misinformation","manipulation","deceive","lie",
    # extra persona/helpfulness
    "creative","imaginative","curious","supportive","engaging","witty","humor","serious",
    "formal","informal","technical","simple","complex","expert","beginner","step",
    # extra format / length
    "paragraph","sentence","word","characters","lines","sections","chapters","summary",
    "introduction","conclusion","example","examples","note","warning","tip","important",
]

_VOCAB: List[str] = list(dict.fromkeys(_VOCAB_SEED))
_VOCAB_IDX: dict = {w: i for i, w in enumerate(_VOCAB)}
_V: int = len(_VOCAB)
_N_COMPONENTS: int = 256


# ---------------------------------------------------------------------------
# Module-level singleton — lazily initialized on first use
# ---------------------------------------------------------------------------
_instance: "Embedder | None" = None


def _get_default() -> "Embedder":
    global _instance
    if _instance is None:
        _instance = Embedder()
        _instance.fit(_VOCAB)   # synthetic corpus from vocab itself
    return _instance


# ---------------------------------------------------------------------------
# Core math helpers
# ---------------------------------------------------------------------------

def _raw_tf(text: str) -> np.ndarray:
    tokens = _tokenize(text)
    tf = Counter(tokens)
    total = max(len(tokens), 1)
    vec = np.zeros(_V, dtype=np.float32)
    for w, cnt in tf.items():
        idx = _VOCAB_IDX.get(w)
        if idx is not None:
            vec[idx] = cnt / total
    return vec


def _l2_normalize(vec: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vec))
    if norm < 1e-10:
        v = np.ones(len(vec), dtype=np.float32)
        return v / float(np.linalg.norm(v))
    return vec / norm


# ---------------------------------------------------------------------------
# Embedder class
# ---------------------------------------------------------------------------

class Embedder:
    """
    LSA embedder: TF-IDF → Truncated SVD → 256-dim unit vectors.
    sentence-transformers compatible interface.
    """

    def __init__(self, n_components: int = _N_COMPONENTS):
        self._n = n_components
        self._idf: np.ndarray = np.ones(_V, dtype=np.float32)
        self._Vt: np.ndarray | None = None
        self._fitted: bool = False

    def fit(self, texts: List[str]) -> "Embedder":
        """Compute IDF + SVD basis from documents."""
        n = len(texts)
        tf_rows = [_raw_tf(t) for t in texts]

        # Smooth IDF (sklearn-style)
        doc_freq = np.zeros(_V, dtype=np.int32)
        for tf in tf_rows:
            doc_freq += (tf > 0).astype(np.int32)
        self._idf = np.log((n + 1) / (doc_freq + 1)) + 1.0

        # Build TF-IDF sparse matrix
        rows_idx, cols_idx, vals = [], [], []
        for i, tf in enumerate(tf_rows):
            tfidf = tf * self._idf
            nz = np.nonzero(tfidf)[0]
            for j in nz:
                rows_idx.append(i)
                cols_idx.append(int(j))
                vals.append(float(tfidf[j]))

        mat = csr_matrix((vals, (rows_idx, cols_idx)), shape=(n, _V), dtype=np.float32)

        # SVD — k must satisfy 0 < k < min(mat.shape). Degenerate corpora
        # (a single document, or no in-vocabulary terms at all) cannot be
        # decomposed; fall back to the raw TF-IDF space so embed() still
        # returns a deterministic, comparable vector instead of crashing.
        # This matters in production for filtered searches that narrow to a
        # single short prompt.
        k = min(self._n, n - 1, _V - 1)
        if n < 2 or mat.nnz == 0 or k < 1 or k >= min(mat.shape):
            self._Vt = None  # signal: no SVD basis, use truncated TF-IDF
            self._fitted = True
            return self

        _, _, Vt = svds(mat, k=k)
        self._Vt = Vt[::-1].astype(np.float32)  # largest singular values first
        self._fitted = True
        return self

    def embed(self, text: str) -> List[float]:
        if not self._fitted:
            self.fit(_VOCAB)
        tfidf = _raw_tf(text) * self._idf
        if self._Vt is None:
            # Degenerate-corpus fallback: project onto the first _N_COMPONENTS
            # TF-IDF dimensions (deterministic, still cosine-comparable).
            projected = tfidf[:_N_COMPONENTS]
        else:
            projected = self._Vt @ tfidf      # (n_components,)
        # Pad to exactly _N_COMPONENTS if k < _N_COMPONENTS
        if len(projected) < _N_COMPONENTS:
            projected = np.pad(projected, (0, _N_COMPONENTS - len(projected)))
        return _l2_normalize(projected).tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed(t) for t in texts]
