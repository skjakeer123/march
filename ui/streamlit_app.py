import os
import requests
import streamlit as st


API_URL = os.environ.get("INS_APP_API", "http://127.0.0.1:8000")


st.set_page_config(page_title="Insurance Agent", layout="wide")
st.title("Insurance Intelligence Agent")

tabs = st.tabs(["Ask", "Answer", "Compare (Health)", "Compare (Term)", "Gemini: Ask by Policy"])

with tabs[0]:
    st.subheader("Ask (retrieve top chunks)")
    q = st.text_input("Query", "Room rent and ICU limits?")
    col1, col2, col3 = st.columns(3)
    with col1:
        category = st.selectbox("Category", ["", "Health", "Term"], index=1)
    with col2:
        insurer = st.text_input("Insurer filter (folder name)", "")
    with col3:
        doc_type = st.text_input("Doc type filter", "")
    if st.button("Search", key="ask_btn") and q:
        resp = requests.post(f"{API_URL}/ask", json={"query": q, "k": 5, "category": category, "insurer": insurer, "doc_type": doc_type})
        data = resp.json()
        for r in data.get("results", []):
            st.markdown(f"**{r.get('insurer')}** – {r.get('product_name')} ({r.get('doc_type')})")
            st.caption(f"{r.get('relative_path')} [p{r.get('start_page')}-{r.get('end_page')}]  score={r.get('score'):.3f}")
            st.write(r.get("excerpt"))
            st.divider()

with tabs[1]:
    st.subheader("Answer (extractive with citations)")
    q2 = st.text_input("Question", "What are pre and post hospitalization days?")
    k = st.slider("Top docs", 3, 10, 5)
    sents = st.slider("Sentences", 3, 10, 5)
    cat2 = st.selectbox("Category", ["", "Health", "Term"], index=1, key="cat2")
    if st.button("Answer", key="answer_btn") and q2:
        resp = requests.post(f"{API_URL}/answer", json={"query": q2, "k": k, "sentences": sents, "category": cat2})
        data = resp.json()
        for a in data.get("answers", []):
            cit = a.get("citation", {})
            st.write(a.get("text"))
            st.caption(f"{cit.get('relative_path')} [p{cit.get('page')}] – {cit.get('insurer')} | {cit.get('product_name')} | {cit.get('doc_type')} (score={a.get('score'):.3f})")
            st.divider()

with tabs[2]:
    st.subheader("Compare Health")
    rels = st.text_area("Relative paths (one per line)", "Health_Policy/Universal Sompo/a-plus-health-insurance-prospectus.pdf\nHealth_Policy/Zurich Kotak/PW_LiveWise.pdf", height=120)
    attrs = st.multiselect("Attributes", [
        "Room rent","ICU limit","Pre-hospitalization","Post-hospitalization","Co-pay","PED waiting period","Specific disease waiting","Daycare procedures","Ambulance cover"
    ], default=["Room rent","ICU limit","Pre-hospitalization","Post-hospitalization"])
    if st.button("Compare", key="cmp_h"):
        rel_list = [r.strip() for r in rels.splitlines() if r.strip()]
        resp = requests.post(f"{API_URL}/compare", json={"relative_paths": rel_list, "attributes": attrs})
        data = resp.json()
        docs = data.get("documents", [])
        if docs:
            cols = st.columns(len(docs))
            for i, d in enumerate(docs):
                with cols[i]:
                    st.markdown(f"**{d.get('insurer')}** – {d.get('product_name')}")
                    st.caption(d.get("relative_path"))
                    for a, val in d.get("attributes", {}).items():
                        v = val.get("value")
                        p = val.get("page")
                        snip = val.get("snippet")
                        st.write(f"{a}: {v if v else '-'}")
                        if p:
                            st.caption(f"[p{p}]")
                        if snip:
                            with st.expander("Show snippet", expanded=False):
                                st.write(snip)
                    st.divider()

with tabs[3]:
    st.subheader("Compare Term")
    rels_t = st.text_area("Relative paths (one per line)", "Term_Policy/HDFC/2d845e77-df7e-4c15-a3b2-25b28e2d8d2f.pdf\nTerm_Policy/ICICI/105531_202508010557PM192.pdf", height=120)
    attrs_t = st.multiselect("Attributes", [
        "Min entry age","Max entry age","Policy term","Premium payment term","Sum assured","Riders","Grace period","Revival","Payout options","Exclusions"
    ], default=["Min entry age","Max entry age","Policy term","Premium payment term","Sum assured"])
    if st.button("Compare", key="cmp_t"):
        rel_list = [r.strip() for r in rels_t.splitlines() if r.strip()]
        resp = requests.post(f"{API_URL}/compare_term", json={"relative_paths": rel_list, "attributes": attrs_t})
        data = resp.json()
        docs = data.get("documents", [])
        if docs:
            cols = st.columns(len(docs))
            for i, d in enumerate(docs):
                with cols[i]:
                    st.markdown(f"**{d.get('insurer')}** – {d.get('product_name')}")
                    st.caption(d.get("relative_path"))
                    for a, val in d.get("attributes", {}).items():
                        v = val.get("value")
                        p = val.get("page")
                        snip = val.get("snippet")
                        st.write(f"{a}: {v if v else '-'}")
                        if p:
                            st.caption(f"[p{p}]")
                        if snip:
                            with st.expander("Show snippet", expanded=False):
                                st.write(snip)
                    st.divider()

with tabs[4]:
    st.subheader("Ask a Question with Gemini (by selected policy)")
    # Fetch documents
    docs_resp = requests.get(f"{API_URL}/documents").json()
    docs = docs_resp.get("documents", [])
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        f_cat = st.selectbox("Category filter", ["", "Health", "Term"], index=0)
    with col2:
        f_ins = st.text_input("Insurer contains", "")
    with col3:
        f_doc = st.text_input("Doc type contains", "")
    # Apply filters
    filtered = []
    for d in docs:
        if f_cat and d.get("category") != f_cat:
            continue
        if f_ins and f_ins.lower() not in (d.get("insurer") or "").lower():
            continue
        if f_doc and f_doc.lower() not in (d.get("doc_type") or "").lower():
            continue
        filtered.append(d)
    st.write(f"Showing {len(filtered)} of {len(docs)} documents")
    # Multi-select
    options = {f"{d.get('insurer')} – {d.get('product_name')} ({d.get('doc_type')})": d.get('relative_path') for d in filtered}
    selected_labels = st.multiselect("Select document(s)", list(options.keys()))
    selected_paths = [options[l] for l in selected_labels]
    # Question
    qg = st.text_input("Your question", "What are the pre and post hospitalization days?")
    k_ctx = st.slider("Max chunks", 5, 50, 20)
    ctx_chars = st.slider("Max context characters", 2000, 40000, 20000, step=1000)
    if st.button("Ask Gemini", disabled=not selected_paths or not qg):
        payload = {"query": qg, "relative_paths": selected_paths, "k": k_ctx, "max_context_chars": ctx_chars}
        resp = requests.post(f"{API_URL}/answer_gemini", json=payload)
        data = resp.json()
        st.write(data.get("answer") or "No answer")
        with st.expander("Show citations"):
            for c in data.get("citations", []):
                st.caption(f"{c.get('relative_path')} [p{c.get('start_page')}-{c.get('end_page')}] – {c.get('insurer')} | {c.get('product_name')} | {c.get('doc_type')}")


