import os
from typing import Any, Dict, List

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from retrieval.embeddings import Embedder
from retrieval.index_faiss import FaissIndex
from retrieval.bm25 import BM25Index
from retrieval.reranker import CrossEncoderReranker
from compare.health import extract_attributes, HEALTH_ATTRIBUTES
from compare.term import extract_term_attributes, TERM_ATTRIBUTES
from backend.database import PolicyDatabase, PolicyDatabaseV2
import re
import numpy as np
from config import INDEX_PATH as CFG_INDEX_PATH, META_PATH as CFG_META_PATH, RECORDS_DIR
import os
import google.generativeai as genai

# Import V2 API router
from api.policies_v2_api import router as policies_v2_router, init_db_v2


class AskRequest(BaseModel):
    query: str
    k: int = 5
    category: str = ""
    insurer: str = ""
    doc_type: str = ""


class CompareRequest(BaseModel):
    doc_ids: list[str] | None = None
    relative_paths: list[str] | None = None
    attributes: list[str] | None = None


class AnswerRequest(BaseModel):
    query: str
    k: int = 5
    sentences: int = 6
    category: str = ""
    insurer: str = ""
    doc_type: str = ""


class DocsResponseItem(BaseModel):
    insurer: str | None
    product_name: str | None
    doc_type: str | None
    category: str | None
    relative_path: str | None


class AnswerGeminiRequest(BaseModel):
    query: str
    relative_paths: list[str]
    k: int = 20
    max_context_chars: int = 20000


app = FastAPI(title="Insurance Agent API", version="0.1.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include V2 API router
app.include_router(policies_v2_router)

INDEX_PATH = os.environ.get("INDEX_PATH", CFG_INDEX_PATH)
META_PATH = os.environ.get("META_PATH", CFG_META_PATH)
MODEL_NAME = os.environ.get("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

index: FaissIndex | None = None
embedder: Embedder | None = None
bm25: BM25Index | None = None
reranker: CrossEncoderReranker | None = None
gemini_model = None
db: PolicyDatabase | None = None


@app.on_event("startup")
def _load() -> None:
    global index, embedder, bm25, reranker, gemini_model, db

    # Initialize database
    try:
        db_path = os.environ.get("DB_PATH", "policies.db")
        db = PolicyDatabase(db_path)
        print(f"✅ Database initialized at {db_path}")
    except Exception as e:
        print(f"Warning: Could not initialize database: {e}")

    # Initialize V2 database
    try:
        db_v2_path = os.environ.get("DB_V2_PATH", "policies_v2.db")
        if os.path.exists(db_v2_path):
            init_db_v2(db_v2_path)
            print(f"✅ V2 Database initialized at {db_v2_path}")
        else:
            print(f"⚠️ V2 Database not found at {db_v2_path}, V2 endpoints will not work")
    except Exception as e:
        print(f"Warning: Could not initialize V2 database: {e}")

    # Initialize FAISS index (optional)
    try:
        index = FaissIndex.load(INDEX_PATH, META_PATH)
        embedder = Embedder(MODEL_NAME)
        # init BM25 on same corpus
        texts = [m.get("text") or "" for m in index.metadata]
        bm25 = BM25Index(texts, index.metadata)
        reranker = CrossEncoderReranker()
    except Exception as e:
        print(f"Warning: Could not load FAISS index: {e}")
        print("Backend will start without search capabilities")

    # Gemini init (optional)
    api_key = os.environ.get("GOOGLE_API_KEY")
    if api_key:
        genai.configure(api_key=api_key)
        gemini_model_name = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
        gemini_model = genai.GenerativeModel(model_name=gemini_model_name)


@app.post("/ask")
def ask(req: AskRequest) -> Dict[str, Any]:
    assert index is not None and embedder is not None
    qvec = embedder.encode([req.query])
    dense_scores, dense_indices = index.search_with_indices(qvec, top_k=50)
    dense = [(float(s), index.metadata[i]) for s, i in zip(dense_scores[0], dense_indices[0]) if i != -1]
    sparse = bm25.search(req.query, top_k=50) if bm25 is not None else []
    # score fusion (simple sum after min-max normalize per list)
    def normalize(pairs: List[tuple[float, Dict[str, Any]]]) -> dict[str, float]:
        if not pairs:
            return {}
        scores = [s for s, _ in pairs]
        lo, hi = min(scores), max(scores)
        rng = (hi - lo) or 1.0
        return {p[1]["relative_path"] + str(p[1].get("start_page")): (p[0] - lo) / rng for p in pairs}

    nd = normalize(dense)
    ns = normalize(sparse)
    keys = set(nd.keys()) | set(ns.keys())
    fused: List[tuple[float, Dict[str, Any]]] = []
    for k in keys:
        d = nd.get(k, 0.0)
        s = ns.get(k, 0.0)
        # weighted sum: emphasize dense
        score = 0.6 * d + 0.4 * s
        # recover metadata from either list
        meta = next((m for _, m in dense if (m.get("relative_path") + str(m.get("start_page"))) == k), None)
        if meta is None:
            meta = next((m for _, m in sparse if (m.get("relative_path") + str(m.get("start_page"))) == k), None)
        if meta is not None:
            fused.append((score, meta))
    fused.sort(key=lambda x: x[0], reverse=True)
    # Rerank top 30 with cross-encoder
    top_for_rerank = fused[: 30]
    if reranker is not None and top_for_rerank:
        passages = [m.get("text") or "" for _, m in top_for_rerank]
        ranks = reranker.rerank(req.query, passages, top_k=max(req.k, 10))
        hits = [(score, top_for_rerank[idx][1]) for score, idx in ranks]
    else:
        hits = top_for_rerank[: max(req.k, 10)]
    # Filter client-side
    def ok(m: Dict[str, Any]) -> bool:
        if req.category and (m.get("category") or "") != req.category:
            return False
        if req.insurer and (m.get("insurer") or "") != req.insurer:
            return False
        if req.doc_type and (m.get("doc_type") or "") != req.doc_type:
            return False
        return True

    results: List[Dict[str, Any]] = []
    for score, m in hits:
        if not ok(m):
            continue
        results.append({
            "score": score,
            "insurer": m.get("insurer"),
            "product_name": m.get("product_name"),
            "doc_type": m.get("doc_type"),
            "category": m.get("category"),
            "relative_path": m.get("relative_path"),
            "start_page": m.get("start_page"),
            "end_page": m.get("end_page"),
            "excerpt": (m.get("text") or "").split("\n\n")[0][:500],
        })
        if len(results) >= req.k:
            break
    return {"query": req.query, "results": results}


@app.post("/compare")
def compare(req: CompareRequest) -> Dict[str, Any]:
    assert index is not None
    # map selection to records by relative_path (simpler than id here)
    selected: list[dict] = []
    rels = set(req.relative_paths or [])
    for m in index.metadata:
        if m.get("relative_path") in rels:
            # find full record by scanning outputs
            # derive record path from doc_id if available
            rid = m.get("doc_id")
            rec_path = os.path.join(RECORDS_DIR, f"{rid}.json")
            if os.path.exists(rec_path):
                import json
                with open(rec_path, "r", encoding="utf-8") as f:
                    selected.append(json.load(f))
    attrs = req.attributes or HEALTH_ATTRIBUTES
    rows: list[dict] = []
    for rec in selected:
        extracted = extract_attributes(rec, attributes=attrs)
        rows.append({
            "relative_path": rec.get("relative_path"),
            "insurer": rec.get("insurer"),
            "product_name": rec.get("product_name"),
            "attributes": extracted,
        })
    return {"attributes": attrs, "documents": rows}


@app.post("/compare_term")
def compare_term(req: CompareRequest) -> Dict[str, Any]:
    assert index is not None
    selected: list[dict] = []
    rels = set(req.relative_paths or [])
    for m in index.metadata:
        if m.get("relative_path") in rels:
            rid = m.get("doc_id")
            rec_path = os.path.join(RECORDS_DIR, f"{rid}.json")
            if os.path.exists(rec_path):
                import json
                with open(rec_path, "r", encoding="utf-8") as f:
                    selected.append(json.load(f))
    attrs = req.attributes or TERM_ATTRIBUTES
    rows: list[dict] = []
    for rec in selected:
        extracted = extract_term_attributes(rec, attributes=attrs)
        rows.append({
            "relative_path": rec.get("relative_path"),
            "insurer": rec.get("insurer"),
            "product_name": rec.get("product_name"),
            "attributes": extracted,
        })
    return {"attributes": attrs, "documents": rows}


@app.get("/documents")
def documents() -> Dict[str, Any]:
    if index is None:
        raise HTTPException(status_code=503, detail="Index not loaded")
    seen = set()
    items: list[dict] = []
    for m in index.metadata:
        key = m.get("relative_path")
        if not key or key in seen:
            continue
        seen.add(key)
        items.append({
            "insurer": m.get("insurer"),
            "product_name": m.get("product_name"),
            "doc_type": m.get("doc_type"),
            "category": m.get("category"),
            "relative_path": key,
        })
    items.sort(key=lambda x: (x.get("category") or "", x.get("insurer") or "", x.get("product_name") or ""))
    return {"documents": items}


@app.post("/answer_gemini")
def answer_gemini(req: AnswerGeminiRequest) -> Dict[str, Any]:
    if index is None or embedder is None:
        raise HTTPException(status_code=503, detail="Index not ready")
    if gemini_model is None:
        raise HTTPException(status_code=503, detail="Gemini is not configured; set GOOGLE_API_KEY")
    # Retrieve top hits globally then filter by selected docs
    qvec = embedder.encode([req.query])
    dense_scores, dense_indices = index.search_with_indices(qvec, top_k=max(req.k, 200))
    candidates: list[tuple[float, dict]] = []
    allowed = set(req.relative_paths)
    for s, i in zip(dense_scores[0], dense_indices[0]):
        if i == -1:
            continue
        m = index.metadata[i]
        if (m.get("relative_path") or "") in allowed:
            candidates.append((float(s), m))
    # Fallback to BM25 if too few
    if len(candidates) < 5 and bm25 is not None:
        sparse = bm25.search(req.query, top_k=200)
        for s, m in sparse:
            if (m.get("relative_path") or "") in allowed:
                candidates.append((float(s), m))
    # Build context
    candidates.sort(key=lambda x: x[0], reverse=True)
    context_parts: list[str] = []
    citations: list[dict] = []
    total_len = 0
    for score, m in candidates:
        chunk = m.get("text") or ""
        if not chunk:
            continue
        snippet = chunk.strip()
        ctext = f"[Source: {m.get('relative_path')} p{m.get('start_page')}-{m.get('end_page')}]\n{snippet}\n"
        if total_len + len(ctext) > req.max_context_chars:
            break
        context_parts.append(ctext)
        citations.append({
            "relative_path": m.get("relative_path"),
            "start_page": m.get("start_page"),
            "end_page": m.get("end_page"),
            "insurer": m.get("insurer"),
            "product_name": m.get("product_name"),
            "doc_type": m.get("doc_type"),
        })
        total_len += len(ctext)
        if len(context_parts) >= req.k:
            break
    if not context_parts:
        return {"query": req.query, "answer": "No relevant context found in the selected documents.", "citations": []}
    instruction = (
        "You are an insurance assistant. Answer the user's question using ONLY the provided sources. "
        "Cite facts briefly, avoid speculation, and if missing, say you cannot find it."
    )
    prompt = f"{instruction}\n\nQuestion: {req.query}\n\nSources:\n" + "\n\n".join(context_parts)
    try:
        resp = gemini_model.generate_content([prompt])
        answer = (resp.text or "").strip()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gemini error: {e}")
    return {"query": req.query, "answer": answer, "citations": citations}


def _split_sentences(text: str) -> list[str]:
    # Simple sentence splitter
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if len(p.strip()) > 0]


@app.post("/answer")
def answer(req: AnswerRequest) -> Dict[str, Any]:
    assert index is not None and embedder is not None
    # Reuse /ask retrieval flow to get top fused hits
    qvec = embedder.encode([req.query])
    dense_scores, dense_indices = index.search_with_indices(qvec, top_k=50)
    dense = [(float(s), index.metadata[i]) for s, i in zip(dense_scores[0], dense_indices[0]) if i != -1]
    sparse = bm25.search(req.query, top_k=50) if bm25 is not None else []

    def normalize(pairs: list[tuple[float, dict]]) -> dict[str, float]:
        if not pairs:
            return {}
        scores = [s for s, _ in pairs]
        lo, hi = min(scores), max(scores)
        rng = (hi - lo) or 1.0
        return {p[1]["relative_path"] + str(p[1].get("start_page")): (p[0] - lo) / rng for p in pairs}

    nd = normalize(dense)
    ns = normalize(sparse)
    keys = set(nd.keys()) | set(ns.keys())
    fused: list[tuple[float, dict]] = []
    for k in keys:
        d = nd.get(k, 0.0)
        s = ns.get(k, 0.0)
        score = 0.6 * d + 0.4 * s
        meta = next((m for _, m in dense if (m.get("relative_path") + str(m.get("start_page"))) == k), None)
        if meta is None:
            meta = next((m for _, m in sparse if (m.get("relative_path") + str(m.get("start_page"))) == k), None)
        if meta is not None:
            fused.append((score, meta))
    fused.sort(key=lambda x: x[0], reverse=True)
    top = fused[: max(req.k, 10)]

    # Sentence-level scoring
    q = qvec[0]
    candidate_sentences: list[tuple[float, dict, str]] = []
    for _, m in top:
        text = m.get("text") or ""
        for sent in _split_sentences(text):
            if len(sent) < 24:
                continue
            svec = embedder.encode([sent])
            sim = float(np.dot(q, svec[0]))
            candidate_sentences.append((sim, m, sent))
    candidate_sentences.sort(key=lambda x: x[0], reverse=True)

    picked: list[dict] = []
    seen: set[str] = set()
    for sim, m, sent in candidate_sentences:
        key = sent[:64]
        if key in seen:
            continue
        seen.add(key)
        picked.append({
            "text": sent,
            "score": sim,
            "citation": {
                "relative_path": m.get("relative_path"),
                "page": m.get("start_page"),
                "insurer": m.get("insurer"),
                "product_name": m.get("product_name"),
                "doc_type": m.get("doc_type"),
            },
        })
        if len(picked) >= req.sentences:
            break
    return {"query": req.query, "answers": picked}


# New endpoints for frontend compatibility
@app.get("/api/policies")
def get_policies(limit: int = Query(default=100)):
    """Get list of insurance policies from the database"""
    if db is None:
        return {"policies": [], "total": 0}

    try:
        all_policies = db.get_all_policies()

        # Limit the results
        limited_policies = all_policies[:limit] if limit else all_policies

        # Transform to frontend format - include ALL fields from database including features
        policies = []
        for p in limited_policies:
            # Build the policy dict with all available fields
            policy_dict = {
                # Basic policy info
                "id": p.get("id", ""),
                "insurer": p.get("provider_name", ""),
                "product_name": p.get("plan_name", ""),
                "category": p.get("policy_category", ""),
                "type": "Health",  # All policies in DB are health insurance
                "sum_insured_options": p.get("sum_insured_options", []),
                "base_premium": p.get("base_premium", 0),

                # Policy features from policy_features table (Must Have)
                "claim_settlement_ratio": p.get("claim_settlement_ratio"),  # From policy_features
                "hospital_network": p.get("hospital_network"),
                "room_rent": p.get("room_rent"),
                "copayment": p.get("copayment"),
                "restoration_benefit": p.get("restoration_benefit"),
                "pre_post_hospitalization_coverage": p.get("pre_post_hospitalization_coverage"),

                # Good to Have features
                "waiting_period": p.get("waiting_period"),
                "no_claim_bonus": p.get("no_claim_bonus"),
                "disease_sub_limits": p.get("disease_sub_limits"),
                "alternate_treatment_coverage": p.get("alternate_treatment_coverage"),
                "maternity_care": p.get("maternity_care"),
                "newborn_care": p.get("newborn_care"),
                "health_checkups": p.get("health_checkups"),

                # Add-ons
                "domiciliary": p.get("domiciliary"),
                "outpatient_department": p.get("outpatient_department"),
                "lifelong_renewal": p.get("lifelong_renewal"),
                "critical_illness_rider": p.get("critical_illness_rider"),
                "accident_disability_rider": p.get("accident_disability_rider"),

                # Additional metadata
                "extraction_source": p.get("extraction_source"),
                "confidence_score": p.get("confidence_score"),
            }
            policies.append(policy_dict)

        return {"policies": policies, "total": len(all_policies)}
    except Exception as e:
        print(f"Error fetching policies: {e}")
        return {"policies": [], "total": 0}


@app.post("/api/chat")
def chat_endpoint(request: dict):
    """Chat endpoint for intent-based interactions"""
    query = request.get("query", "") or request.get("message", "")

    if not query:
        raise HTTPException(status_code=400, detail="Query or message is required")

    # Check if Gemini is available
    if gemini_model is None:
        # Fallback to basic search if Gemini not configured
        if index is None or embedder is None:
            raise HTTPException(status_code=503, detail="Search not available")

        # Use basic retrieval
        qvec = embedder.encode([query])
        results = index.search(query, k=5)

        return {
            "response": f"Found {len(results)} relevant documents for your query.",
            "results": results,
            "intent": "search"
        }

    # Use Gemini for chat
    try:
        response = gemini_model.generate_content(query)
        return {
            "response": response.text,
            "intent": "general_qa"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


