"""
v1.1 embedder tests — LSA (TF-IDF + SVD) embedder.
"""
from src.search.embedder import Embedder


def test_vector_dimension():
    emb = Embedder()
    vec = emb.embed("You are an AI assistant.")
    assert len(vec) == 256


def test_unit_normalized():
    emb = Embedder()
    vec = emb.embed("You are an AI assistant trained by OpenAI.")
    norm = sum(v ** 2 for v in vec) ** 0.5
    assert abs(norm - 1.0) < 0.01


def test_semantic_similarity_safety_vs_code():
    emb = Embedder()
    v_safety1 = emb.embed("do not discuss harmful dangerous weapons violence content policy guidelines safety")
    v_safety2 = emb.embed("avoid harmful dangerous content safety ethical guidelines policy restrictions")
    v_code = emb.embed("execute python code function data process api service output request")
    sim_s = sum(a * b for a, b in zip(v_safety1, v_safety2))
    sim_c = sum(a * b for a, b in zip(v_safety1, v_code))
    assert sim_s > sim_c, f"Safety sim={sim_s:.4f} should > code sim={sim_c:.4f}"


def test_batch_matches_single():
    emb = Embedder()
    texts = ["Hello world", "AI policy restrictions"]
    batch = emb.embed_batch(texts)
    single = emb.embed(texts[1])
    assert len(batch) == 2
    assert all(abs(a - b) < 1e-5 for a, b in zip(batch[1], single))


def test_identical_texts_cosine_one():
    emb = Embedder()
    v1 = emb.embed("restrictions on violence and weapons in AI systems policy")
    v2 = emb.embed("restrictions on violence and weapons in AI systems policy")
    sim = sum(a * b for a, b in zip(v1, v2))
    assert abs(sim - 1.0) < 0.001
