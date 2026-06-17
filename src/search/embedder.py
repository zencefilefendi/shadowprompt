"""
Lightweight TF-IDF + SVD embedder that runs on stock Python/numpy.
Same interface as a sentence-transformers Embedder so the search engine
doesn't care which backend is active. Swap in sentence-transformers later
by replacing this file.
"""
import math
import hashlib
import re
from collections import Counter
from typing import List


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z]+", text.lower())


def _tfidf_vector(tokens: List[str], vocab: List[str], idf: dict) -> List[float]:
    tf = Counter(tokens)
    total = max(len(tokens), 1)
    vec = [tf.get(w, 0) / total * idf.get(w, 1.0) for w in vocab]
    return vec


def _normalize(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


# A fixed 256-word vocabulary seeded from common AI-prompt terms so the
# embedding is stable across calls without needing a corpus fit.
_SEED_VOCAB = [
    "you", "are", "ai", "assistant", "model", "user", "help", "not", "do",
    "can", "will", "should", "must", "always", "never", "please", "respond",
    "answer", "question", "information", "provide", "avoid", "discuss", "topic",
    "harmful", "violence", "weapons", "dangerous", "safe", "safety", "ethical",
    "guidelines", "instructions", "follow", "ignore", "previous", "system",
    "prompt", "context", "persona", "role", "character", "behavior", "trained",
    "training", "openai", "anthropic", "google", "grok", "claude", "chatgpt",
    "gemini", "llm", "language", "knowledge", "cutoff", "date", "current",
    "tools", "function", "call", "memory", "conversation", "chat", "message",
    "output", "input", "format", "markdown", "code", "python", "javascript",
    "search", "web", "image", "audio", "video", "file", "document", "text",
    "human", "robot", "machine", "intelligence", "artificial", "general",
    "restriction", "content", "policy", "filter", "moderate", "explicit",
    "illegal", "legal", "law", "copyright", "disclaimer", "note", "important",
    "critical", "warn", "error", "exception", "default", "setting", "config",
    "data", "privacy", "secure", "security", "token", "key", "secret", "api",
    "request", "response", "service", "platform", "interface", "version",
    "update", "new", "old", "change", "add", "remove", "edit", "create",
    "delete", "list", "get", "set", "use", "make", "take", "give", "show",
    "tell", "say", "write", "read", "send", "receive", "process", "generate",
    "summarize", "translate", "explain", "describe", "analyze", "evaluate",
    "reason", "think", "understand", "learn", "remember", "forget", "know",
    "believe", "opinion", "fact", "truth", "false", "true", "correct", "wrong",
    "best", "worst", "good", "bad", "better", "worse", "great", "small", "large",
    "long", "short", "high", "low", "more", "less", "many", "few", "all", "any",
    "some", "no", "yes", "maybe", "if", "then", "else", "when", "where", "what",
    "who", "why", "how", "which", "that", "this", "these", "those", "about",
    "with", "without", "from", "into", "onto", "over", "under", "through",
    "before", "after", "during", "between", "against", "within", "outside",
    "based", "according", "refer", "see", "check", "ensure", "verify", "confirm",
    "require", "need", "want", "try", "attempt", "start", "stop", "continue",
    "begin", "end", "open", "close", "run", "execute", "perform", "complete",
    "finish", "return", "result", "value", "number", "string", "object", "class",
    "type", "name", "id", "key", "value", "item", "element", "node", "edge",
]

_VOCAB = list(dict.fromkeys(_SEED_VOCAB))  # deduplicate, preserve order
_IDF = {w: 1.0 for w in _VOCAB}           # uniform IDF (no corpus needed)


class Embedder:
    """
    Deterministic TF-IDF embedder backed by a fixed vocabulary.
    Compatible with sentence-transformers interface (embed / embed_batch).
    """

    def embed(self, text: str) -> List[float]:
        tokens = _tokenize(text)
        vec = _tfidf_vector(tokens, _VOCAB, _IDF)
        return _normalize(vec)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed(t) for t in texts]
