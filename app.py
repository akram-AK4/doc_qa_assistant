"""Simple, Luxury Arabic/English Document Reader, Summarizer & Grounded QA Studio."""

from __future__ import annotations

import html
import os
import re
import time
from pathlib import Path
from typing import List

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_XET"] = "1"
os.environ["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"

import streamlit as st

from src.config import load_config
from src.exporter import export_brief_to_docx, export_brief_to_pdf
from src.parsers import SUPPORTED_EXTENSIONS, ingest_directory_with_report
from src.qa_engine import GroundedQAEngine, QAResponse
from src.retriever import HybridRetriever
from src.sample_generator import ensure_sample_corpus_and_eval
from src.summarizer import DocumentBrief, analyze_document_chunks


st.set_page_config(
    page_title="المساعد الذكي للمستندات",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_luxury_css() -> None:
    """Clean, warm luxury dark RTL design without visual clutter."""
    st.markdown(
        """
        <style>
        html, body, [class*="css"], .stApp {
            font-family: 'Segoe UI', 'Tahoma', 'Arial', sans-serif;
            background: radial-gradient(circle at top right, #101d33 0%, #070b14 55%, #05080f 100%);
            color: #f3f4f6;
        }

        .main .block-container {
            direction: rtl;
            text-align: right;
            padding-top: 1.3rem;
            padding-bottom: 3rem;
            max-width: 1120px;
        }

        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li,
        [data-testid="stCaptionContainer"],
        [data-testid="stWidgetLabel"] {
            direction: rtl;
            text-align: right;
            unicode-bidi: plaintext;
        }

        [data-testid="stAppDeployButton"] { display: none; }

        section[data-testid="stSidebar"] {
            direction: rtl;
            text-align: right;
            background: linear-gradient(180deg, #0d1526 0%, #080c17 100%);
            border-left: 1px solid rgba(212, 175, 55, 0.25);
        }

        .hero-box {
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.14) 0%, rgba(17, 24, 39, 0.94) 50%, rgba(212, 175, 55, 0.16) 100%);
            border: 1px solid rgba(212, 175, 55, 0.38);
            border-radius: 20px;
            padding: 1.4rem 1.8rem;
            margin-bottom: 1.2rem;
            box-shadow: 0 18px 40px rgba(0, 0, 0, 0.4);
        }
        .hero-title {
            font-size: 1.85rem;
            font-weight: 800;
            margin: 0 0 0.35rem 0;
            background: linear-gradient(90deg, #ffffff 0%, #f6d365 55%, #34d399 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .hero-desc {
            color: #cbd5e1;
            font-size: 1rem;
            margin: 0;
            line-height: 1.65;
        }

        .brief-card {
            background: rgba(17, 24, 39, 0.86);
            border: 1px solid rgba(212, 175, 55, 0.3);
            border-radius: 18px;
            padding: 1.35rem 1.55rem;
            margin-bottom: 1.15rem;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.32);
        }
        .section-heading {
            color: #f6d365;
            font-size: 1.15rem;
            font-weight: 800;
            margin-bottom: 0.65rem;
        }
        .topic-pill {
            display: inline-block;
            background: rgba(212, 175, 55, 0.14);
            border: 1px solid rgba(212, 175, 55, 0.38);
            color: #fde68a;
            border-radius: 999px;
            padding: 0.25rem 0.85rem;
            margin: 0.22rem 0.2rem;
            font-size: 0.86rem;
            font-weight: 600;
        }
        .summary-item {
            background: rgba(7, 11, 20, 0.68);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-right: 4px solid #10b981;
            border-radius: 12px;
            padding: 0.75rem 1rem;
            margin-bottom: 0.55rem;
            line-height: 1.75;
            color: #e2e8f0;
            font-size: 0.96rem;
        }
        .loc-badge {
            display: inline-block;
            background: rgba(16, 185, 129, 0.18);
            color: #6ee7b7;
            border: 1px solid rgba(16, 185, 129, 0.42);
            border-radius: 8px;
            padding: 0.08rem 0.55rem;
            font-size: 0.78rem;
            font-weight: 700;
            margin-left: 0.5rem;
        }
        .type-badge {
            display: inline-block;
            padding: 0.1rem 0.55rem;
            border-radius: 6px;
            font-size: 0.75rem;
            font-weight: 800;
            margin-left: 0.4rem;
        }
        .badge-PDF { background: rgba(239, 68, 68, 0.22); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.4); }
        .badge-DOCX { background: rgba(59, 130, 246, 0.22); color: #93c5fd; border: 1px solid rgba(59, 130, 246, 0.4); }
        .badge-PPTX { background: rgba(245, 158, 11, 0.22); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.4); }

        .qa-question-pill {
            background: rgba(30, 41, 59, 0.8);
            border: 1px solid rgba(212, 175, 55, 0.35);
            border-radius: 12px;
            padding: 0.75rem 1.05rem;
            margin-top: 0.75rem;
            color: #fef3c7;
            font-weight: 700;
            font-size: 1rem;
        }
        .qa-answer-ok {
            background: linear-gradient(160deg, rgba(16, 185, 129, 0.12) 0%, rgba(15, 23, 42, 0.94) 42%);
            border: 1px solid rgba(16, 185, 129, 0.45);
            border-right: 5px solid #10b981;
            border-radius: 16px;
            padding: 1.25rem 1.45rem;
            margin: 0.5rem 0 1rem 0;
        }
        .qa-answer-refuse {
            background: linear-gradient(160deg, rgba(244, 63, 94, 0.12) 0%, rgba(15, 23, 42, 0.95) 45%);
            border: 1px solid rgba(244, 63, 94, 0.45);
            border-right: 5px solid #f43f5e;
            border-radius: 16px;
            padding: 1.25rem 1.45rem;
            margin: 0.5rem 0 1rem 0;
        }
        .quote-box {
            background: rgba(7, 11, 20, 0.75);
            border: 1px solid rgba(212, 175, 55, 0.28);
            border-right: 3px solid #d4af37;
            border-radius: 10px;
            padding: 0.85rem 1rem;
            margin-top: 0.75rem;
            color: #cbd5e1;
            line-height: 1.75;
            font-size: 0.94rem;
        }

        .stButton > button {
            border-radius: 12px;
            font-weight: 700;
            text-align: right;
            transition: all 0.2s ease;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #d4af37 0%, #b48a1e 100%);
            color: #070b14;
            border: none;
        }
        .stButton > button[kind="primary"]:hover {
            box-shadow: 0 0 18px rgba(212, 175, 55, 0.45);
            transform: translateY(-1px);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _list_raw_files(raw_dir: Path) -> List[Path]:
    return sorted(
        p
        for p in raw_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS and not p.name.startswith("~$")
    )


@st.cache_resource(show_spinner="جاري تجهيز المساعد الذكي...")
def init_system():
    """Load models, index, and GroundedQAEngine once per session."""
    cfg = load_config()
    retriever = HybridRetriever(
        bi_encoder_name_or_path=cfg.resolve_bi_encoder(prefer_finetuned=True),
        cross_encoder_name=cfg.resolve_cross_encoder(),
        use_e5_prefixes=cfg.raw["models"]["use_e5_prefixes"],
        device=cfg.raw["models"]["device"],
        max_seq_length=cfg.raw["models"]["max_seq_length"],
    )

    if (cfg.index_dir / "chunks.faiss").exists():
        retriever.load_index(cfg.index_dir)
    else:
        if _list_raw_files(cfg.raw_data_dir):
            _, chunks, _ = ingest_directory_with_report(
                cfg.raw_data_dir,
                processed_dir=cfg.processed_dir,
                chunk_size=cfg.raw["chunking"]["chunk_size_chars"],
                overlap=cfg.raw["chunking"]["chunk_overlap_chars"],
                min_chars=cfg.raw["chunking"]["min_chunk_chars"],
            )
            if chunks:
                retriever.build_index(chunks)
                retriever.save_index(cfg.index_dir)

    engine = GroundedQAEngine(
        retriever=retriever,
        qa_model_name=cfg.raw["models"]["qa_reader"],
        abstention_gate_path=cfg.abstention_gate_path,
        abstention_threshold=cfg.raw["grounding"]["abstention_threshold"],
        min_qa_score=cfg.raw["grounding"]["min_qa_score"],
        min_rerank_score=cfg.raw["grounding"]["min_rerank_score"],
        refusal_message_ar=cfg.raw["grounding"]["refusal_message_ar"],
        refusal_message_en=cfg.raw["grounding"]["refusal_message_en"],
    )
    return cfg, retriever, engine


def rebuild_knowledge_base(cfg, retriever: HybridRetriever) -> List[dict]:
    """Re-read all documents in data/raw and update the search index."""
    _, chunks, reports = ingest_directory_with_report(
        cfg.raw_data_dir,
        processed_dir=cfg.processed_dir,
        chunk_size=cfg.raw["chunking"]["chunk_size_chars"],
        overlap=cfg.raw["chunking"]["chunk_overlap_chars"],
        min_chars=cfg.raw["chunking"]["min_chunk_chars"],
    )
    if chunks:
        retriever.build_index(chunks)
        retriever.save_index(cfg.index_dir)
    else:
        retriever.chunks = []
        retriever.bm25 = None
        retriever.faiss_index = None
        retriever.embeddings = None
        for fname in ("chunks.faiss", "chunks_meta.json", "bm25.pkl"):
            fpath = cfg.index_dir / fname
            if fpath.exists():
                fpath.unlink()
    st.session_state.brief_cache = {}
    return reports


def get_brief_cached(source_file: str, retriever: HybridRetriever) -> DocumentBrief | None:
    """Compute or return cached DocumentBrief for the selected file."""
    cache = st.session_state.setdefault("brief_cache", {})
    if source_file not in cache:
        if not any(c.source_file == source_file for c in retriever.chunks):
            return None
        cache[source_file] = analyze_document_chunks(source_file, retriever.chunks, retriever)
    return cache[source_file]


def ask_and_record(
    query: str,
    cfg,
    engine: GroundedQAEngine,
    source_filter: List[str] | None,
) -> None:
    """Run grounded QA and prepend the result to chat history."""
    with st.spinner("جاري البحث داخل الملف واستخراج الإجابة الموثقة..."):
        t0 = time.perf_counter()
        resp = engine.answer(
            query=query,
            bm25_top_k=cfg.raw["retrieval"]["bm25_top_k"],
            dense_top_k=cfg.raw["retrieval"]["dense_top_k"],
            rrf_k=cfg.raw["retrieval"]["rrf_k"],
            rerank_top_k=cfg.raw["retrieval"]["rerank_top_k"],
            evidence_top_n=cfg.raw["retrieval"]["evidence_top_n"],
            source_filter=source_filter,
        )
        dt = time.perf_counter() - t0
    st.session_state.chat_history.insert(0, {"query": query, "response": resp, "latency": dt})


def render_simple_answer(item: dict) -> None:
    """Render a clean, easy-to-read answer card in plain language."""
    q_esc = html.escape(item["query"])
    resp: QAResponse = item["response"]
    latency = item.get("latency", 0.0)

    st.markdown(f'<div class="qa-question-pill" dir="rtl">❓ {q_esc}</div>', unsafe_allow_html=True)

    if not resp.answered:
        msg = html.escape(resp.short_answer)
        st.markdown(
            f'<div class="qa-answer-refuse" dir="rtl">'
            f'<div style="color:#fda4af; font-weight:800; font-size:1rem; margin-bottom:0.4rem;">❌ هذه المعلومة غير موجودة في الملف</div>'
            f'<div style="color:#ffe4e6; line-height:1.7;">{msg}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        return

    ans_esc = html.escape(resp.short_answer)
    ev_esc = html.escape(resp.verbatim_evidence)

    src_line = ""
    if resp.citations:
        top_c = resp.citations[0]
        ftype = html.escape(str(top_c["file_type"]))
        src = html.escape(str(top_c["source_file"]))
        loc = html.escape(str(top_c["location_label"]))
        src_line = (
            f'<div style="margin-top:0.8rem; color:#fde68a; font-size:0.9rem; font-weight:700;">'
            f'📄 المصدر: <span class="type-badge badge-{ftype}">{ftype}</span> '
            f'<bdi>{src}</bdi> — <span style="color:#6ee7b7;">{loc}</span>'
            f'</div>'
        )

    st.markdown(
        f'<div class="qa-answer-ok" dir="rtl">'
        f'<div style="color:#6ee7b7; font-weight:800; font-size:0.95rem; margin-bottom:0.45rem;">✅ الإجابة من الملف:</div>'
        f'<div dir="auto" style="color:#ffffff; font-size:1.06rem; font-weight:700; line-height:1.8;">{ans_esc}</div>'
        f'<div class="quote-box" dir="rtl">'
        f'<div style="color:#f6d365; font-size:0.83rem; font-weight:700; margin-bottom:0.2rem;">📜 النص كما ورد في الملف:</div>'
        f'<div dir="auto">{ev_esc}</div></div>'
        f'{src_line}'
        f'</div>',
        unsafe_allow_html=True,
    )

    with st.expander("🔬 تفاصيل تقنية إضافية (اختياري)"):
        st.caption(f"زمن الاستجابة: {latency:.2f} ثانية | مؤشر الثقة: {resp.confidence:.1%}")
        for idx, c in enumerate(resp.citations, start=1):
            st.write(
                f"{idx}. **{c['source_file']}** ({c['location_label']}) — "
                f"تشابه دلالي: `{c['dense_score']:.2f}` | BM25: `{c['bm25_norm']:.2f}`"
            )


def main() -> None:
    inject_luxury_css()
    cfg, retriever, engine = init_system()

    st.session_state.setdefault("chat_history", [])
    st.session_state.setdefault("brief_cache", {})
    st.session_state.setdefault("selected_doc", None)
    st.session_state.setdefault("import_warnings", [])

    raw_files = _list_raw_files(cfg.raw_data_dir)
    doc_names = [p.name for p in raw_files]

    if st.session_state.selected_doc not in doc_names:
        st.session_state.selected_doc = doc_names[0] if doc_names else None

    # =========================================================================
    # SIMPLE SIDEBAR: Upload + Choose File
    # =========================================================================
    with st.sidebar:
        st.markdown("## 📁 ملفاتك")
        st.caption("ارفع ملفاً جديداً أو اختر ملفاً لقراءته وتلخيصه.")

        uploaded = st.file_uploader(
            "➕ استيراد ملف (PDF / Word / PowerPoint)",
            type=["pdf", "docx", "pptx"],
            accept_multiple_files=True,
        )
        if uploaded and st.button("📥 قراءة وفهم الملفات", type="primary", use_container_width=True):
            saved_names: List[str] = []
            for uf in uploaded:
                safe_name = Path(uf.name).name
                (cfg.raw_data_dir / safe_name).write_bytes(uf.getbuffer())
                saved_names.append(safe_name)
            with st.spinner("جاري قراءة الملف وتلخيصه وتجهيز الأسئلة..."):
                reports = rebuild_knowledge_base(cfg, retriever)
                st.session_state.import_warnings = [r for r in reports if r.get("warning")]
                if saved_names:
                    st.session_state.selected_doc = saved_names[0]
            st.success(f"تمت قراءة {len(saved_names)} ملف بنجاح!")
            st.rerun()

        st.divider()
        if doc_names:
            st.markdown("#### 📄 اختر الملف الذي تريد قراءته:")
            chosen = st.radio(
                "قائمة الملفات:",
                options=doc_names,
                index=doc_names.index(st.session_state.selected_doc),
                label_visibility="collapsed",
            )
            if chosen != st.session_state.selected_doc:
                st.session_state.selected_doc = chosen
                st.rerun()

            col_del, col_all = st.columns(2)
            with col_del:
                if st.button("🗑️ حذف هذا الملف", use_container_width=True):
                    target = cfg.raw_data_dir / st.session_state.selected_doc
                    if target.exists():
                        target.unlink()
                    rebuild_knowledge_base(cfg, retriever)
                    st.session_state.selected_doc = None
                    st.rerun()
            with col_all:
                if st.button("🧹 مسح الأسئلة", use_container_width=True):
                    st.session_state.chat_history = []
                    st.rerun()
        else:
            st.info("لا توجد ملفات بعد. ارفع أول ملف لك من الأعلى!")
            if st.button("📦 استعادة الملفات التجريبية", use_container_width=True):
                ensure_sample_corpus_and_eval(cfg.raw_data_dir, cfg.eval_dir)
                rebuild_knowledge_base(cfg, retriever)
                st.rerun()

    # =========================================================================
    # CLEAN HEADER
    # =========================================================================
    st.markdown(
        """
        <div class="hero-box" dir="rtl">
            <h1 class="hero-title">💎 المساعد الذكي لقراءة وفهم المستندات</h1>
            <p class="hero-desc">
                ارفع أي ملف <strong>PDF</strong> أو <strong>Word</strong> أو <strong>PowerPoint</strong> —
                يخبرك المساعد ماذا يوجد فيه، يلخص لك أهم المعلومات، يقترح عليك أسئلة جاهزة، ويجيبك <strong>من داخل الملف فقط دون أي تأليف</strong>.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for warn in st.session_state.import_warnings:
        st.warning(f"⚠️ **{warn['file_name']}**: {warn['warning']}")

    # Quick Upload Bar right on the main page too if user wants 1-click upload without opening sidebar
    if not doc_names:
        st.info("👈 ابدأ برفع ملف PDF أو Word أو PowerPoint من القائمة الجانبية (أو استعد الملفات التجريبية).")
        return

    active_file = st.session_state.selected_doc
    brief = get_brief_cached(active_file, retriever)

    # =========================================================================
    # SECTION 1: WHAT IS INSIDE THIS FILE? + SUMMARY + SUGGESTED QUESTIONS
    # =========================================================================
    if brief is not None:
        ftype = html.escape(brief.file_type)
        fname_esc = html.escape(brief.source_file)
        topics_html = "".join(f'<span class="topic-pill">{html.escape(t)}</span>' for t in brief.main_topics)
        overview_clean = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(brief.overview))

        st.markdown(
            f'<div class="brief-card" dir="rtl">'
            f'<div class="section-heading">📖 ماذا يوجد في هذا الملف؟ &nbsp;'
            f'<span class="type-badge badge-{ftype}">{ftype}</span> <bdi style="color:#ffffff;">{fname_esc}</bdi></div>'
            f'<p style="color:#e2e8f0; font-size:1.02rem; line-height:1.75; margin-bottom:0.75rem;">{overview_clean}</p>'
            f'<div style="color:#94a3b8; font-size:0.86rem; font-weight:700; margin-bottom:0.35rem;">📌 أبرز المواضيع والأقسام داخل الملف:</div>'
            f'<div>{topics_html}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Key-point summary
        points_html = []
        for idx, kp in enumerate(brief.key_points, start=1):
            loc_esc = html.escape(kp["location"])
            txt_esc = html.escape(kp["text"])
            points_html.append(
                f'<div class="summary-item" dir="rtl">'
                f'<span class="loc-badge">📍 {loc_esc}</span>'
                f'<strong>{idx}.</strong> {txt_esc}'
                f'</div>'
            )

        st.markdown(
            f'<div class="brief-card" dir="rtl">'
            f'<div class="section-heading">📝 ملخص أهم المعلومات والنقاط في الملف</div>'
            f'{"".join(points_html)}'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Suggested clickable questions directly from this file
        if brief.suggested_questions:
            st.markdown("### ❓ أسئلة مقترحة من نفس الملف (اضغط على أي سؤال لتحصل على إجابته فوراً)")
            q_cols = st.columns(2)
            for idx, sq in enumerate(brief.suggested_questions):
                col = q_cols[idx % 2]
                if col.button(f"💬 {sq}", key=f"sq_{active_file}_{idx}", use_container_width=True):
                    ask_and_record(sq, cfg, engine, source_filter=[active_file])
                    st.rerun()

        # Export summary & Q&A report buttons
        st.markdown("#### 📤 تصدير التقرير والملخص")
        exp_c1, exp_c2 = st.columns(2)
        base_stem = Path(active_file).stem
        qa_for_file = [
            item for item in st.session_state.chat_history
            if not item["response"].citations
            or any(c["source_file"] == active_file for c in item["response"].citations)
        ]
        with exp_c1:
            docx_bytes = export_brief_to_docx(brief, qa_history=qa_for_file)
            st.download_button(
                label="📥 تصدير كملف Word (.docx)",
                data=docx_bytes,
                file_name=f"ملخص_{base_stem}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        with exp_c2:
            pdf_bytes = export_brief_to_pdf(brief, qa_history=qa_for_file)
            st.download_button(
                label="📄 تصدير كملف PDF (.pdf)",
                data=pdf_bytes,
                file_name=f"ملخص_{base_stem}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

    else:
        st.warning(f"⚠️ الملف `{active_file}` لم يُستخرج منه نص قابل للقراءة (قد يكون ملف PDF مصوّراً بدون نص).")

    st.divider()

    # =========================================================================
    # SECTION 2: ASK YOUR OWN QUESTION
    # =========================================================================
    st.markdown("### 💬 اسأل المساعد أي سؤال آخر عن الملف")
    col_q, col_scope = st.columns([3.2, 1.3])
    with col_scope:
        search_scope = st.radio(
            "نطاق البحث:",
            ["هذا الملف فقط", "جميع الملفات"],
            index=0,
            horizontal=False,
        )
    with col_q:
        with st.form("ask_form", clear_on_submit=True):
            user_q = st.text_input(
                "اكتب سؤالك هنا:",
                placeholder="مثال: ما هي أهم شروط...؟ أو اسأل عن أي نقطة في الملف...",
            )
            send = st.form_submit_button("🔍 اسأل المساعد", type="primary", use_container_width=True)

    if send and user_q.strip():
        filt = [active_file] if (search_scope == "هذا الملف فقط" and active_file) else None
        ask_and_record(user_q.strip(), cfg, engine, source_filter=filt)
        st.rerun()

    if st.session_state.chat_history:
        st.markdown("### 📋 الإجابات")
        for item in st.session_state.chat_history:
            render_simple_answer(item)


if __name__ == "__main__":
    main()
