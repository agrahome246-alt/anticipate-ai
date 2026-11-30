import streamlit as st
import pandas as pd
from pathlib import Path
from engine.predictor import extract_filters, prediction_confidence
from engine.search import ProductSearch
from engine.confidence import confidence_and_decision
from engine.validator import validate_and_select

st.set_page_config(page_title="ANTICIPATE AI", page_icon="⚡", layout="wide")

ROOT = Path(__file__).parent
CATALOGUE = ROOT / "data" / "catalogue.csv"

@st.cache_resource
def load_search():
    return ProductSearch(catalogue_path=CATALOGUE)

searcher = load_search()

st.markdown("""
<style>
.stApp { background: #0b1020; color: #eef2ff; }
[data-testid="stSidebar"] { background: #111a2e; }
.hero { padding: 24px 28px; border: 1px solid #263653; border-radius: 18px;
        background: linear-gradient(120deg,#14213d,#172554); margin-bottom: 18px; }
.hero h1 { margin: 0; color: #f8fafc; font-size: 2.35rem; }
.hero p { color: #b8c7e5; margin: 8px 0 0 0; }
.metric-card { background:#121c31; padding:16px; border:1px solid #263653;
               border-radius:14px; }
.small-label { color:#9fb2d1; font-size:.85rem; }
.pill { display:inline-block; padding:5px 10px; border-radius:30px;
        background:#20365d; color:#dbeafe; font-size:.85rem; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>⚡ ANTICIPATE AI</h1>
  <p>The shopping agent that understands intent before the shopper finishes.</p>
  <span class="pill">Predictive commerce • Live intent • Safe commitment</span>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("How to use")
    st.write("Enter a shopping request. Use **Run word-by-word simulation** to see how the agent predicts and searches after each word.")
    st.caption("Demo catalogue contains synthetic sample products. Replace it with the official catalogue for competition testing.")
    st.divider()
    st.metric("Catalogue products", len(searcher.df))
    st.metric("Search mode", "Local / instant")

col1, col2 = st.columns([1.15, .85])
with col1:
    st.subheader("🗣️ Shopper request")
    request = st.text_area(
        "Type a request",
        value="I need black running shoes size 9 under 2000",
        height=105,
        placeholder="e.g. black running shoes size 9 under 2000"
    )
    simulate = st.button("⚡ Run word-by-word simulation", type="primary", use_container_width=True)
with col2:
    st.subheader("Try an example")
    examples = [
        "I need black running shoes size 9 under 2000",
        "Find Nike shoes, no wait white shoes size 8",
        "Mujhe Adidas ke white shoes size 9 chahiye under 2500",
        "Need headphones under 3000 from Sony",
    ]
    selected = st.selectbox("Example requests", examples)
    if st.button("Use this example", use_container_width=True):
        st.session_state["example_request"] = selected
        st.rerun()

if "example_request" in st.session_state:
    request = st.session_state.pop("example_request")
    st.info("Example loaded. Click Run word-by-word simulation.")

if simulate:
    if not request.strip():
        st.warning("Please enter a request first.")
    else:
        words = request.strip().split()
        previous = None
        snapshots = []
        total_searches = 0
        for i in range(1, len(words) + 1):
            prefix = " ".join(words[:i])
            filters = extract_filters(prefix)
            # Search only when the extracted intent changes and category exists.
            changed = filters != previous
            results = searcher.search(filters, limit=100) if changed and filters.get("category") else pd.DataFrame()
            if changed and filters.get("category"):
                total_searches += 1
            score, decision, _ = confidence_and_decision(
                filters, prefix, len(results) if not results.empty else (
                    len(searcher.search(filters, limit=100)) if filters.get("category") else 0
                ), previous
            )
            snapshots.append({
                "Word": words[i-1],
                "Prefix": prefix,
                "Category": filters["category"] or "—",
                "Colour": filters["colour"] or "—",
                "Size": filters["size"] or "—",
                "Budget": f"₹{filters['budget']}" if filters["budget"] else "—",
                "Brand": filters["brand"] or "—",
                "Confidence": score,
                "Decision": decision
            })
            previous = filters

        st.subheader("📡 Live prediction timeline")
        st.dataframe(pd.DataFrame(snapshots), use_container_width=True, hide_index=True)

        final_filters = extract_filters(request)
        final_results = searcher.search(final_filters, limit=100)
        chosen, validation_message = validate_and_select(final_results, final_filters, searcher)
        score, decision, _ = confidence_and_decision(
            final_filters, request, len(final_results), None
        )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Searches triggered", total_searches)
        m2.metric("Matching products", len(final_results))
        m3.metric("Final confidence", f"{score:.0%}")
        m4.metric("Final status", decision)

        st.subheader("🧠 Extracted intent")
        intent_cols = st.columns(5)
        for col, (label, key) in zip(intent_cols, [
            ("Category","category"),("Colour","colour"),("Size","size"),
            ("Budget","budget"),("Brand","brand")
        ]):
            val = final_filters.get(key)
            col.markdown(f'<div class="metric-card"><div class="small-label">{label}</div><h3>{val if val is not None else "Not specified"}</h3></div>', unsafe_allow_html=True)

        st.subheader("🛍️ Product matches")
        if final_results.empty:
            st.warning("No products match all detected filters. Try changing or removing a constraint.")
        else:
            display = final_results[["product_name","category","colour","size","price","brand"]].copy()
            display = display.rename(columns={
                "product_name":"Product","category":"Category","colour":"Colour",
                "size":"Size","price":"Price (₹)","brand":"Brand"
            })
            st.dataframe(display, use_container_width=True, hide_index=True)

        if chosen:
            st.success(f"SAFE COMMIT: {chosen.get('product_name')} — {validation_message}")
        else:
            st.info(f"COMMIT HELD: {validation_message}")

        st.caption("Confidence is a heuristic score. The agent intentionally refuses automatic commitment when multiple valid products remain.")

st.divider()
st.subheader("🎯 Challenge alignment")
a, b, c = st.columns(3)
a.markdown("**Early prediction**\\n\\nExtracts filters from each growing prefix and triggers searches when intent changes.")
b.markdown("**Correction handling**\\n\\nA later correction such as “no wait, white” replaces the earlier colour.")
c.markdown("**Safe commitment**\\n\\nValidates all explicit constraints and refuses ambiguous multi-product results.")

with st.expander("Competition integration notes"):
    st.write("""
    1. Replace `data/catalogue.csv` with the official catalogue.
    2. Adapt `engine/search.py` to call the supplied `search.py` function.
    3. Match the exact submission interface expected by the official `evaluate.py`.
    4. Tune thresholds on `dev.jsonl`; never tune against the hidden test set.
    5. Measure wrong commits, earliness, accuracy, and wasted searches separately.
    """)
