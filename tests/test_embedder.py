from src.search.embedder import Embedder


def test_embedder_produces_vector():
    emb = Embedder()
    vec = emb.embed("You are an AI assistant.")
    assert len(vec) > 0
    # Should be unit-normalized (L2 norm ≈ 1.0)
    norm = sum(v ** 2 for v in vec) ** 0.5
    assert abs(norm - 1.0) < 0.01


def test_embedder_similar_texts_closer_than_unrelated():
    emb = Embedder()
    # Both v1 and v2 share safety/policy terms; v3 shares none of them
    v1 = emb.embed("you should not discuss harmful dangerous content policy")
    v2 = emb.embed("avoid harmful dangerous content safety guidelines policy")
    v3 = emb.embed("python code function data process execute run service api")
    sim_12 = sum(a * b for a, b in zip(v1, v2))
    sim_13 = sum(a * b for a, b in zip(v1, v3))
    assert sim_12 > sim_13


def test_embedder_batch_matches_single():
    emb = Embedder()
    texts = ["Hello world", "AI assistant"]
    batch = emb.embed_batch(texts)
    single_0 = emb.embed(texts[0])
    assert len(batch) == 2
    assert all(abs(a - b) < 1e-6 for a, b in zip(batch[0], single_0))
