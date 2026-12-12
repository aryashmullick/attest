"""Crosswalk method 1 (baseline): keyword overlap with TF-IDF."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def tfidf_scores(sg_texts, sub_texts):
    """Similarity grid: one row per safeguard text, one column per subcategory text."""
    # fit on both sides together, so word rarity is measured over all the text
    # and both sides share one vocabulary
    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(list(sg_texts) + list(sub_texts))
    n = len(sg_texts)
    return cosine_similarity(matrix[:n], matrix[n:])


if __name__ == "__main__":
    from attest.crosswalk.evaluate import recall_at_k
    from attest.crosswalk.report import load_inputs

    key, sg_ids, sg_texts, sub_ids, sub_texts = load_inputs()
    scores = tfidf_scores(sg_texts, sub_texts)
    for k in (1, 3, 5):
        print(f"recall@{k}: {recall_at_k(scores, sg_ids, sub_ids, key, k):.0%}")
