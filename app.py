"""Streamlit single-page UI for Sistem Temu Balik Dokumen Berita (ECS + BM25)."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
import os
from typing import Any, Dict, List, Tuple

import pandas as pd
import streamlit as st

from modules.file_reader import (
    FileReadError,
    UnsupportedFormatError,
    read_document,
    read_document_bytes,
    scan_folder,
)
from modules.preprocessing import (
    get_final_tokens,
    get_preprocessing_config_hash,
    preprocess_pipeline,
    trace_preprocessing_tokens,
)
from modules.similarity import (
    evaluate_precision_recall,
    rank_documents,
    rank_tfidf_cosine,
)
from modules.utils import load_or_build_index

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DOCS_DIR = os.path.join(BASE_DIR, "documents")
DEFAULT_INDEX_PATH = os.path.join(BASE_DIR, "data", "search_index.json")


def _format_mtime(mtime: float) -> str:
    return datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")


def _get_index_file_stamp(index_path: str) -> Tuple[bool, float, int]:
    if not os.path.isfile(index_path):
        return (False, 0.0, 0)
    stat = os.stat(index_path)
    return (True, float(stat.st_mtime), int(stat.st_size))


@st.cache_data(show_spinner=False)
def cached_load_or_build_index(
    folder_path: str,
    index_path: str,
    folder_signature: Tuple[Tuple[str, int, float], ...],
    config_hash: str,
    index_file_stamp: Tuple[bool, float, int],
) -> Tuple[Dict[str, Any], bool]:
    """Load persisted JSON index or rebuild it when folder contents/config change."""
    _ = (folder_signature, config_hash, index_file_stamp)
    return load_or_build_index(folder_path=folder_path, index_path=index_path)


@st.cache_data(show_spinner=False)
def cached_preprocess_file(
    file_path: str,
    size: int,
    mtime: float,
    config_hash: str,
) -> Dict[str, Any]:
    """Read and preprocess a corpus document, keyed by file stats and config hash."""
    _ = (size, mtime, config_hash)
    raw_text = read_document(file_path)
    stages = preprocess_pipeline(raw_text)
    trace_rows = trace_preprocessing_tokens(raw_text)
    return {
        "raw_text": raw_text,
        "stages": stages,
        "trace_rows": trace_rows,
    }


@st.cache_data(show_spinner=False)
def cached_preprocess_bytes(
    file_bytes: bytes,
    filename: str,
    config_hash: str,
) -> Dict[str, Any]:
    """Read and preprocess an uploaded file in memory without modifying the index."""
    _ = config_hash
    raw_text = read_document_bytes(file_bytes, filename)
    stages = preprocess_pipeline(raw_text)
    trace_rows = trace_preprocessing_tokens(raw_text)
    return {
        "raw_text": raw_text,
        "stages": stages,
        "trace_rows": trace_rows,
    }


def _render_preprocessing_and_stems(
    doc_label: str,
    raw_text: str,
    stages: Dict[str, List[str]],
    trace_rows: List[Dict[str, str]],
) -> None:
    """Render Section 4 (Preview & Preprocessing) and Section 5 (Kata Dasar Unik)."""
    st.subheader("4. Preview & Preprocessing per Dokumen")
    st.caption(f"Dokumen terpilih: `{doc_label}`")

    st.text_area(
        "Teks Mentah Dokumen",
        value=raw_text,
        height=200,
        disabled=True,
        key=f"raw_preview_{doc_label}_{len(raw_text)}",
    )

    final_tokens = get_final_tokens(stages)
    stem_counts = Counter(final_tokens)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Token Awal (Tokenizing)", len(stages["tokenizing"]))
    col2.metric("Setelah Stopword Filtering", len(stages["filtering"]))
    col3.metric("Total Kata Dasar", len(final_tokens))
    col4.metric("Kata Dasar Unik", len(stem_counts))

    st.markdown("**Perbandingan Seluruh Tahap Preprocessing (Token per Token)**")
    if trace_rows:
        st.dataframe(pd.DataFrame(trace_rows), hide_index=True, height=300)
    else:
        st.info("Dokumen tidak memiliki token teks untuk diproses.")

    with st.expander("Lihat Daftar Token Ringkas per Tahap"):
        st.write("**1. Case Folding:**", stages["case_folding"])
        st.write("**2. Tokenizing:**", stages["tokenizing"])
        st.write("**3. Filtering (Stopword Removal):**", stages["filtering"])
        st.write("**4. Stemming (ECS via Sastrawi):**", stages["stemming"])

    st.divider()
    st.subheader("5. Tabel Kata Dasar Unik")
    if stem_counts:
        sorted_stems = sorted(stem_counts.items(), key=lambda item: (-item[1], item[0]))
        freq_df = pd.DataFrame(
            [
                {"No": idx, "Kata Dasar": term, "Frekuensi": freq}
                for idx, (term, freq) in enumerate(sorted_stems, start=1)
            ]
        )
        st.dataframe(freq_df, hide_index=True, height=300)
    else:
        st.info("Tidak ada kata dasar tersisa setelah filtering.")


def main() -> None:
    st.set_page_config(
        page_title="Sistem Temu Balik Dokumen Berita — ECS + BM25",
        layout="wide",
    )

    # ==================== 1. HEADER ====================
    st.title("Sistem Temu Balik Dokumen Berita — ECS + BM25")
    st.markdown(
        "Aplikasi temu balik informasi dokumen berita berbahasa Indonesia "
        "menggunakan preprocessing penuh (**Case Folding -> Tokenizing -> Filtering -> "
        "Stemming ECS via Sastrawi**) dan pemeringkatan **BM25 (Smoothed IDF)**."
    )
    st.divider()

    # ==================== 2. PEMILIHAN SUMBER DOKUMEN ====================
    st.subheader("2. Pemilihan Sumber Dokumen")
    col_folder, col_refresh = st.columns([4, 1])
    with col_folder:
        folder_input = st.text_input(
            "Folder Korpus Pencarian",
            value="documents",
            help="Pencarian BM25 selalu menggunakan dokumen valid pada folder ini.",
        )
    with col_refresh:
        st.markdown("<div style='height: 1.75rem;'></div>", unsafe_allow_html=True)
        if st.button("Periksa Ulang Folder", width="stretch"):
            st.cache_data.clear()

    resolved_folder = (
        os.path.abspath(folder_input.strip())
        if os.path.isabs(folder_input.strip())
        else os.path.abspath(os.path.join(BASE_DIR, folder_input.strip()))
    )

    source_mode = st.radio(
        "Sumber dokumen untuk pratinjau & preprocessing:",
        options=[
            "Folder Korpus (documents/)",
            "Upload Dokumen (Pratinjau & Preprocessing Saja)",
        ],
        horizontal=True,
    )

    uploaded_file = None
    if source_mode == "Upload Dokumen (Pratinjau & Preprocessing Saja)":
        st.info(
            "File yang diunggah hanya bersifat sementara untuk pratinjau dan demo "
            "preprocessing, dan **tidak** ditambahkan ke index pencarian persisten. "
            "Untuk memasukkannya ke pencarian, salin file ke folder korpus."
        )
        uploaded_file = st.file_uploader(
            "Unggah dokumen (.pdf, .docx, .txt)",
            type=["pdf", "docx", "txt"],
        )

    # Scan corpus folder and load/validate persistent index
    scan_result: Dict[str, Any] | None = None
    index_data: Dict[str, Any] | None = None
    rebuilt = False
    folder_error: str | None = None

    try:
        scan_result = scan_folder(resolved_folder)
        valid_files = scan_result["valid_files"]
        if valid_files:
            folder_signature = tuple(
                (fname, meta["size"], meta["mtime"])
                for fname, meta in sorted(scan_result["file_metadata"].items())
            )
            config_hash = get_preprocessing_config_hash()
            index_stamp = _get_index_file_stamp(DEFAULT_INDEX_PATH)
            with st.spinner("Memuat atau membangun index pencarian..."):
                index_data, rebuilt = cached_load_or_build_index(
                    folder_path=resolved_folder,
                    index_path=DEFAULT_INDEX_PATH,
                    folder_signature=folder_signature,
                    config_hash=config_hash,
                    index_file_stamp=index_stamp,
                )
    except (FileNotFoundError, NotADirectoryError) as exc:
        folder_error = str(exc)

    st.divider()

    # ==================== 3. DAFTAR FILE TERDETEKSI ====================
    st.subheader("3. Daftar File Terdeteksi")

    if folder_error:
        st.error(folder_error)
    elif scan_result is not None:
        ignored_files = scan_result["ignored_files"]
        if ignored_files:
            st.warning(
                f"{len(ignored_files)} file diabaikan karena format tidak didukung: "
                + ", ".join(ignored_files)
            )

        if index_data and index_data.get("failed_files"):
            failed_items = [
                f"{fname} ({err})" for fname, err in index_data["failed_files"].items()
            ]
            st.error(
                f"{len(failed_items)} file gagal dibaca dan dilewati dari index: "
                + "; ".join(failed_items)
            )

        valid_files = scan_result["valid_files"]
        if not valid_files:
            st.warning("Tidak ada dokumen ditemukan di folder ini.")
        else:
            meta_map = scan_result["file_metadata"]
            doc_lengths = index_data["doc_lengths"] if index_data else {}
            table_rows = []
            for idx, fname in enumerate(valid_files, start=1):
                meta = meta_map[fname]
                token_count = doc_lengths.get(fname, "-")
                table_rows.append(
                    {
                        "No": idx,
                        "Nama File": fname,
                        "Format": meta["ext"].upper(),
                        "Ukuran (Byte)": meta["size"],
                        "Terakhir Diubah": _format_mtime(meta["mtime"]),
                        "Token Terindeks": token_count,
                    }
                )
            st.dataframe(pd.DataFrame(table_rows), hide_index=True, height=260)

            if index_data:
                status_text = (
                    "Index baru dibangun dan disimpan ke JSON."
                    if rebuilt
                    else "Index dimuat dari file JSON persisten (valid)."
                )
                st.caption(
                    f"Status Index: {status_text} | Total Dokumen Terindeks: "
                    f"**{index_data['total_docs']}** | Rata-rata Panjang (avgdl): "
                    f"**{index_data['avgdl']:.2f}** | Config Hash: "
                    f"`{index_data['config_hash'][:12]}...`"
                )

    # ==================== 4 & 5. PREVIEW, PREPROCESSING, KATA DASAR UNIK ====================
    config_hash = get_preprocessing_config_hash()
    if source_mode == "Upload Dokumen (Pratinjau & Preprocessing Saja)":
        st.divider()
        if uploaded_file is not None:
            try:
                file_bytes = uploaded_file.getvalue()
                result = cached_preprocess_bytes(
                    file_bytes=file_bytes,
                    filename=uploaded_file.name,
                    config_hash=config_hash,
                )
                _render_preprocessing_and_stems(
                    doc_label=f"{uploaded_file.name} (Upload Sementara)",
                    raw_text=result["raw_text"],
                    stages=result["stages"],
                    trace_rows=result["trace_rows"],
                )
            except (FileReadError, UnsupportedFormatError, ValueError) as exc:
                st.error(f"Gagal memproses file unggahan: {exc}")
        else:
            st.info("Unggah file `.pdf`, `.docx`, atau `.txt` untuk melihat hasil preprocessing.")
    elif scan_result and scan_result["valid_files"]:
        st.divider()
        selectable_files = [
            f
            for f in scan_result["valid_files"]
            if not (index_data and f in index_data.get("failed_files", {}))
        ]
        if selectable_files:
            selected_doc = st.selectbox(
                "Pilih dokumen korpus untuk preview & preprocessing:",
                options=selectable_files,
            )
            selected_path = os.path.join(resolved_folder, selected_doc)
            selected_meta = scan_result["file_metadata"][selected_doc]
            try:
                result = cached_preprocess_file(
                    file_path=selected_path,
                    size=selected_meta["size"],
                    mtime=selected_meta["mtime"],
                    config_hash=config_hash,
                )
                _render_preprocessing_and_stems(
                    doc_label=selected_doc,
                    raw_text=result["raw_text"],
                    stages=result["stages"],
                    trace_rows=result["trace_rows"],
                )
            except (FileReadError, FileNotFoundError, UnsupportedFormatError) as exc:
                st.error(f"Gagal membaca dokumen '{selected_doc}': {exc}")
        else:
            st.warning("Semua file di folder korpus gagal dibaca.")

    # ==================== 6, 7, 8. PENCARIAN & RANKING BM25 ====================
    if not index_data or index_data["total_docs"] == 0:
        return

    st.divider()
    st.subheader("6. Input Query Pencarian")
    st.caption(f"Pencarian dilakukan pada korpus persisten di folder: `{resolved_folder}`")

    def _on_query_change() -> None:
        val = st.session_state.get("query_text_input", "").strip()
        if val:
            st.session_state["active_query"] = val
        else:
            st.session_state.pop("active_query", None)

    query_input = st.text_input(
        "Masukkan query pencarian (Bahasa Indonesia):",
        placeholder="Contoh: kebijakan pemerintah tentang ekonomi digital dan UMKM",
        key="query_text_input",
        on_change=_on_query_change,
    )

    st.subheader("7. Parameter BM25")
    col_k1, col_b, col_topn = st.columns(3)
    with col_k1:
        k1 = st.slider(
            "Parameter k1 (saturasi frekuensi term)",
            min_value=0.5,
            max_value=3.0,
            value=1.5,
            step=0.1,
        )
    with col_b:
        b = st.slider(
            "Parameter b (normalisasi panjang dokumen)",
            min_value=0.0,
            max_value=1.0,
            value=0.75,
            step=0.05,
        )
    with col_topn:
        max_docs = max(1, index_data["total_docs"])
        if max_docs > 1:
            top_n = st.slider(
                "Jumlah Top-N Hasil",
                min_value=1,
                max_value=max_docs,
                value=min(10, max_docs),
                step=1,
            )
        else:
            top_n = 1
            st.metric("Jumlah Top-N Hasil", 1)

    is_query_empty = not query_input.strip()
    if is_query_empty:
        st.session_state.pop("active_query", None)
        st.warning("Masukkan query terlebih dahulu.")

    search_clicked = st.button("Cari", type="primary", disabled=is_query_empty)
    if search_clicked and not is_query_empty:
        st.session_state["active_query"] = query_input.strip()

    active_query = st.session_state.get("active_query", "")
    if not active_query:
        return

    st.divider()
    st.subheader("8. Hasil Ranking BM25")

    query_stages = preprocess_pipeline(active_query)
    query_tokens = get_final_tokens(query_stages)

    with st.expander(f"Hasil Preprocessing Query: \"{active_query}\"", expanded=True):
        st.write("**Case Folding:**", query_stages["case_folding"])
        st.write("**Tokenizing:**", query_stages["tokenizing"])
        st.write("**Filtering:**", query_stages["filtering"])
        st.write("**Stemming (ECS):**", query_tokens)

    if not query_tokens:
        st.warning(
            "Query tidak menghasilkan kata dasar setelah stopword removal/pembersihan. "
            "Coba gunakan kata kunci yang lebih spesifik."
        )
        return

    ranked = rank_documents(
        query_tokens=query_tokens,
        inverted_index=index_data["inverted_index"],
        idf=index_data["idf"],
        doc_lengths=index_data["doc_lengths"],
        avgdl=index_data["avgdl"],
        k1=k1,
        b=b,
    )

    top_results = ranked[:top_n]
    unique_query_terms = list(dict.fromkeys(query_tokens))
    inverted_index = index_data["inverted_index"]
    doc_lengths = index_data["doc_lengths"]

    result_rows = []
    for rank_idx, (fname, score) in enumerate(top_results, start=1):
        matched_terms = [
            f"{term} ({inverted_index[term][fname]})"
            for term in unique_query_terms
            if fname in inverted_index.get(term, {})
        ]
        result_rows.append(
            {
                "Peringkat": rank_idx,
                "Nama Dokumen": fname,
                "Skor BM25": round(score, 6),
                "Panjang Dokumen (Token)": doc_lengths.get(fname, 0),
                "Term Query Cocok": ", ".join(matched_terms) if matched_terms else "-",
            }
        )

    st.dataframe(pd.DataFrame(result_rows), hide_index=True)

    positive_results = [(fname, score) for fname, score in top_results if score > 0.0]
    if not positive_results:
        st.info("Tidak ada dokumen yang memiliki skor relevansi BM25 > 0 untuk query tersebut.")
    else:
        with st.expander("Pratinjau Isi Dokumen Teratas (Skor > 0)"):
            for rank_idx, (fname, score) in enumerate(positive_results[:5], start=1):
                fpath = os.path.join(resolved_folder, fname)
                if scan_result and fname in scan_result["file_metadata"]:
                    meta = scan_result["file_metadata"][fname]
                    try:
                        doc_data = cached_preprocess_file(
                            file_path=fpath,
                            size=meta["size"],
                            mtime=meta["mtime"],
                            config_hash=config_hash,
                        )
                        snippet = doc_data["raw_text"][:350].replace("\n", " ")
                        if len(doc_data["raw_text"]) > 350:
                            snippet += "..."
                        st.markdown(f"**#{rank_idx} {fname}** (Skor: `{score:.4f}`)")
                        st.caption(snippet)
                    except (FileReadError, FileNotFoundError):
                        pass

    # ==================== 9. PANEL PERBANDINGAN (OPSIONAL) ====================
    st.divider()
    st.subheader("9. Perbandingan BM25 vs TF-IDF Cosine Similarity")
    with st.expander("Lihat Perbandingan Ranking BM25 vs TF-IDF Cosine Similarity", expanded=False):
        tfidf_ranked = rank_tfidf_cosine(
            query_tokens=query_tokens,
            inverted_index=inverted_index,
            doc_lengths=doc_lengths,
        )
        bm25_rank_map = {fname: (idx + 1, score) for idx, (fname, score) in enumerate(ranked)}
        tfidf_rank_map = {fname: (idx + 1, score) for idx, (fname, score) in enumerate(tfidf_ranked)}

        col_bm, col_tf = st.columns(2)
        with col_bm:
            st.markdown(f"**Top-{top_n} BM25**")
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Rank": idx,
                            "Dokumen": fname,
                            "Skor BM25": round(score, 6),
                            "Rank TF-IDF": tfidf_rank_map[fname][0],
                        }
                        for idx, (fname, score) in enumerate(ranked[:top_n], start=1)
                    ]
                ),
                hide_index=True,
            )
        with col_tf:
            st.markdown(f"**Top-{top_n} TF-IDF Cosine**")
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Rank": idx,
                            "Dokumen": fname,
                            "Skor Cosine": round(score, 6),
                            "Rank BM25": bm25_rank_map[fname][0],
                        }
                        for idx, (fname, score) in enumerate(tfidf_ranked[:top_n], start=1)
                    ]
                ),
                hide_index=True,
            )

    # ==================== 10. PANEL EVALUASI (OPSIONAL) ====================
    st.divider()
    st.subheader("10. Evaluasi Performa (Precision & Recall)")
    with st.expander("Evaluasi Precision@K dan Recall@K dengan Ground Truth Manual", expanded=False):
        all_indexed_docs = sorted(doc_lengths.keys())
        relevant_docs = st.multiselect(
            "Tandai dokumen ground truth yang relevan untuk query saat ini:",
            options=all_indexed_docs,
            key="ground_truth_docs",
        )
        eval_mode = st.radio(
            "Cakupan dokumen yang dianggap terambil (retrieved):",
            options=[
                f"Top-{top_n} dengan skor > 0",
                f"Seluruh Top-{top_n}",
            ],
            horizontal=True,
        )

        if relevant_docs:
            if eval_mode.startswith("Seluruh"):
                bm25_retrieved = [fname for fname, _ in ranked[:top_n]]
                tfidf_retrieved = [fname for fname, _ in tfidf_ranked[:top_n]]
            else:
                bm25_retrieved = [fname for fname, score in ranked[:top_n] if score > 0.0]
                tfidf_retrieved = [fname for fname, score in tfidf_ranked[:top_n] if score > 0.0]

            bm25_eval = evaluate_precision_recall(bm25_retrieved, relevant_docs)
            tfidf_eval = evaluate_precision_recall(tfidf_retrieved, relevant_docs)

            eval_df = pd.DataFrame(
                [
                    {
                        "Metode": "BM25",
                        "Terambil": bm25_eval["retrieved_count"],
                        "Relevan (Ground Truth)": bm25_eval["relevant_count"],
                        "True Positive": bm25_eval["tp"],
                        "Precision": round(float(bm25_eval["precision"]), 4),
                        "Recall": round(float(bm25_eval["recall"]), 4),
                    },
                    {
                        "Metode": "TF-IDF Cosine",
                        "Terambil": tfidf_eval["retrieved_count"],
                        "Relevan (Ground Truth)": tfidf_eval["relevant_count"],
                        "True Positive": tfidf_eval["tp"],
                        "Precision": round(float(tfidf_eval["precision"]), 4),
                        "Recall": round(float(tfidf_eval["recall"]), 4),
                    },
                ]
            )
            st.dataframe(eval_df, hide_index=True)
        else:
            st.info("Pilih minimal satu dokumen relevan pada daftar di atas untuk menghitung Precision dan Recall.")


if __name__ == "__main__":
    main()
