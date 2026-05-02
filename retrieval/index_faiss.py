from pathlib import Path
import faiss
import json
import numpy as np
fromembeddings import Embedder

class FaissIndex:
    def __init__(self, index_path: Path, chunks_path: Path):
        self.index_path = index_path
        self.chunks_path = chunks_path
        self.index = None
        self.metadata = []
        self.embeddings = Embedder()
        self._load()

    def _load(self):
        """Load FAISS index and chunks from disk"""
        self.index = faiss.read_index(str(self.index_path))
        with open(self.chunks_path, 'r') as f:
            self.metadata = json.load(f)

    @classmethod
    def load(cls, index_path: str, chunks_path: str):
        """Class method to load FaissIndex from paths"""
        return cls(Path(index_path), Path(chunks_path))

    def search(self, query: str, k: int = 5):
        """Search for top-k similar documents"""
        query_embedding = self.embeddings.encode([query])
        _, indices = self.index.search(query_embedding, k)
        return [self.metadata[i] for i in indices[0]]
