"""Crosswalk method 2: meaning similarity with an embedding model run locally in Ollama."""
import ollama
from sklearn.metrics.pairwise import cosine_similarity

MODEL = "nomic-embed-text"


def embed(texts, prefix=""):
    """One vector per text. nomic-embed-text was trained with a task prefix in front of each text."""
    return ollama.embed(model=MODEL, input=[prefix + t for t in texts])["embeddings"]


def embed_scores(sg_texts, sub_texts, sg_prefix="", sub_prefix=""):
    """Similarity grid: one row per safeguard text, one column per subcategory text."""
    return cosine_similarity(embed(sg_texts, sg_prefix), embed(sub_texts, sub_prefix))


if __name__ == "__main__":
    from attest.crosswalk.evaluate import recall_at_k
    from attest.crosswalk.report import load_inputs

    key, sg_ids, sg_texts, sub_ids, sub_texts = load_inputs()
    # "clustering: " on both sides: mapping asks "do these mean the same?", a symmetric question
    scores = embed_scores(sg_texts, sub_texts, "clustering: ", "clustering: ")
    for k in (1, 3, 5):
        print(f"recall@{k}: {recall_at_k(scores, sg_ids, sub_ids, key, k):.0%}")
