from typing import Any, Dict, List, Tuple

from rank_bm25 import BM25Okapi


class BM25Index:
    def __init__(self, corpus_texts: List[str], metadata: List[Dict[str, Any]]) -> None:
        tokenized_corpus = [t.lower().split() for t in corpus_texts]
        self.bm25 = BM25Okapi(tokenized_corpus)
        self.metadata = metadata

    def search(self, query: str, top_k: int = 50) -> List[Tuple[float, Dict[str, Any]]]:
        scores = self.bm25.get_scores(query.lower().split())
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [(float(s), self.metadata[i]) for i, s in ranked]


