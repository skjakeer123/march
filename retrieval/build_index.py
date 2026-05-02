import argparse
import os
from typing import List

import numpy as np

fromembeddings import Embedder
fromindex_faiss import FaissIndex, build_corpus, load_records


def main() -> None:
    parser = argparse.ArgumentParser(description="Build FAISS index from ingestion records")
    parser.add_argument("--records", required=True, help="Path to records directory with JSON files")
    parser.add_argument("--out", required=True, help="Output directory for index and metadata")
    parser.add_argument("--model", default="sentence-transformers/all-MiniLM-L6-v2", help="SentenceTransformer model name")
    args = parser.parse_args()

    records = load_records(args.records)
    corpus = build_corpus(records)
    texts: List[str] = [c["text"] for c in corpus]
    embedder = Embedder(args.model)
    vectors = embedder.encode(texts)

    index = FaissIndex(dim=vectors.shape[1])
    index.add(vectors=vectors, metas=corpus)

    os.makedirs(args.out, exist_ok=True)
    index.save(os.path.join(args.out, "index.faiss"), os.path.join(args.out, "metadata.json"))


if __name__ == "__main__":
    main()


