"""The two crosswalk methods, without the real (git-ignored) data or a running Ollama."""
from attest.crosswalk import embed as embed_mod
from attest.crosswalk.report import table
from attest.crosswalk.tfidf import tfidf_scores


def test_tfidf_grid_shape_and_best_match():
    sg = ["encrypt data in transit", "keep an inventory of hardware assets"]
    sub = ["hardware assets are inventoried", "data in transit is encrypted", "staff are trained"]
    scores = tfidf_scores(sg, sub)
    assert scores.shape == (2, 3)
    assert scores[0].argmax() == 1 and scores[1].argmax() == 0


def test_tfidf_shared_vocabulary_means_unseen_words_still_count():
    # "transit" appears only on the subcategory side; fitting on both sides keeps it in the vocabulary
    scores = tfidf_scores(["transit"], ["transit", "unrelated words"])
    assert scores[0][0] > scores[0][1]


def test_embed_adds_prefix_and_uses_the_model(monkeypatch):
    calls = []

    def fake_embed(model, input):
        calls.append((model, list(input)))
        return {"embeddings": [[1.0, 0.0] if "alpha" in t else [0.0, 1.0] for t in input]}

    monkeypatch.setattr(embed_mod.ollama, "embed", fake_embed)
    scores = embed_mod.embed_scores(["alpha"], ["beta", "alpha"], "clustering: ", "clustering: ")
    assert calls[0] == ("nomic-embed-text", ["clustering: alpha"])
    assert calls[1] == ("nomic-embed-text", ["clustering: beta", "clustering: alpha"])
    assert scores.shape == (1, 2) and scores[0][1] > scores[0][0]


def test_results_table_shows_share_and_count():
    out = table([("Method A", [1 / 3, 2 / 3, 1.0])], 3)
    assert "| Method A | 33% (1/3) | 67% (2/3) | 100% (3/3) |" in out
