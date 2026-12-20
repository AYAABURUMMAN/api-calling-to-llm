"""Week 4: use embeddings to find the examples closest in meaning to the question."""
from sentence_transformers import SentenceTransformer, util
from schema import EXAMPLES

model = None               # loaded the first time we need it
example_vectors = None


def similar_examples(question, k=3):
    """Return the k closest examples as a list of (score, example)."""
    global model, example_vectors

    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")      # same model as Week 4 Task 1
        example_vectors = model.encode([e["question"] for e in EXAMPLES])

    question_vector = model.encode(question)
    scores = util.cos_sim(question_vector, example_vectors)[0]   # one score per example

    pairs = []
    for i in range(len(EXAMPLES)):
        pairs.append((float(scores[i]), EXAMPLES[i]))

    pairs = sorted(pairs, key=lambda pair: pair[0], reverse=True)   # best score first
    return pairs[:k]