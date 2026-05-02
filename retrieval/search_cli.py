import argparse
import json
import os
from typing import Any, Dict, List

import numpy as np

fromembeddings import Embedder
fromindex_faiss import FaissIndex


def filter_metadata(meta: List[Dict[str, Any]], category: str, insurer: str, doc_type: str) -> List[int]:
    idxs: List[int] = []
    for i, m in enumerate(meta):
        if category and (m.get("category") or "") != category:
            continue
        if insurer and (m.get("insurer") or "") != insurer:
            continue
        if doc_type and (m.get("doc_type") or "") != doc_type:
            continue
        idxs.append(i)
    return idxs


def main() -> None:
    parser = argparse.ArgumentParser(description="Search FAISS index with optional filters")
    parser.add_argument("--index", required=True, help="Path to index.faiss")
    parser.add_argument("--meta", required=True, help="Path to metadata.json")
    parser.add_argument("--query", required=True, help="Search query")
    parser.add_argument("--model", default="sentence-transformers/all-MiniLM-L6-v2")
    parser.add_argument("--category", default="", help="Filter by category (Health|Term)")
    parser.add_argument("--insurer", default="", help="Filter by insurer (exact folder name)")
    parser.add_argument("--doc_type", default="", help="Filter by document type (e.g., Policy Wordings)")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()

    index = FaissIndex.load(args.index, args.meta)
    embedder = Embedder(args.model)
    qvec = embedder.encode([args.query])
    results = index.search(qvec, top_k=max(args.k, 10))[0]

    # Client-side filtering for simplicity
    if args.category or args.insurer or args.doc_type:
        allowed = set(filter_metadata(index.metadata, args.category, args.insurer, args.doc_type))
        results = [(s, m) for (s, m) in results if index.metadata.index(m) in allowed]
        results = results[: args.k]

    for rank, (score, m) in enumerate(results, start=1):
        loc = f"{m.get('relative_path')} [p{m.get('start_page')}–p{m.get('end_page')}]"
        print(f"{rank}. {score:.3f} | {m.get('insurer')} | {m.get('product_name')} | {m.get('doc_type')} | {loc}")
        preview = (m.get("text") or "").splitlines()
        preview = " ".join(preview[:3])[:240]
        print(f"   {preview}\n")


if __name__ == "__main__":
    main()



