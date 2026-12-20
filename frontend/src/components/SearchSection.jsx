import React from 'react';
import { AlertTriangle, Eye, Search, SlidersHorizontal, Sparkles } from 'lucide-react';

const EXAMPLE_QUERIES = [
  'ekonomi digital umkm',
  'kecerdasan buatan radiologi',
  'sepak bola kualifikasi asia',
  'pengawasan korupsi dana desa',
  'telemedisin puskesmas daerah terpencil',
];

function getExtClass(ext) {
  const lower = (ext || '').toLowerCase();
  if (lower === 'pdf') return 'badge badge-pdf';
  if (lower === 'docx') return 'badge badge-docx';
  if (lower === 'txt') return 'badge badge-txt';
  return 'badge badge-neutral';
}

export default function SearchSection({
  corpus,
  queryInput,
  onQueryInputChange,
  onSubmitSearch,
  k1,
  onK1Change,
  b,
  onBChange,
  topN,
  onTopNChange,
  searchData,
  searchLoading,
  searchError,
  onInspectDocument,
}) {
  const isEmpty = !queryInput.trim();
  const maxDocs = Math.max(1, corpus?.total_docs || 1);
  const maxScore = searchData?.results?.[0]?.score || 1;

  const handleFormSubmit = (event) => {
    event.preventDefault();
    if (!isEmpty) {
      onSubmitSearch(queryInput.trim());
    }
  };

  return (
    <section id="pencarian" className="section-card">
      <div className="section-header">
        <div>
          <span className="section-eyebrow">Bagian 5, 6 &amp; 7 • Pencarian &amp; Ranking BM25</span>
          <h2 className="section-title">Pencarian Dokumen Berita dengan BM25 (Smoothed IDF)</h2>
          <p className="section-desc">
            Query diproses dengan pipeline identik seperti dokumen. Ubah parameter{' '}
            <span className="mono">k1</span> dan <span className="mono">b</span> untuk mengamati
            efek saturasi frekuensi dan normalisasi panjang dokumen.
          </p>
        </div>
      </div>

      {/* Query input form */}
      <form className="search-bar" onSubmit={handleFormSubmit}>
        <div className="search-input-wrap">
          <Search size={18} />
          <input
            type="text"
            className="input-text"
            value={queryInput}
            onChange={(e) => onQueryInputChange(e.target.value)}
            placeholder="Contoh: kebijakan pemerintah tentang ekonomi digital dan UMKM"
            aria-label="Masukkan query pencarian"
          />
        </div>
        <button
          type="submit"
          className="btn btn-primary"
          disabled={isEmpty || searchLoading}
          style={{ minWidth: 130 }}
        >
          {searchLoading ? <span className="spinner" /> : <Search size={16} />}
          Cari
        </button>
      </form>

      <div className="preset-chips">
        <span style={{ fontSize: '0.76rem', color: 'var(--ink-muted)', fontWeight: 600 }}>
          Contoh query:
        </span>
        {EXAMPLE_QUERIES.map((example) => (
          <button
            key={example}
            type="button"
            className="chip-btn"
            onClick={() => {
              onQueryInputChange(example);
              onSubmitSearch(example);
            }}
          >
            {example}
          </button>
        ))}
      </div>

      {/* BM25 Sliders */}
      <div className="param-grid">
        <div className="param-item">
          <label htmlFor="slider-k1">
            <span>
              <SlidersHorizontal size={13} style={{ marginRight: 5, verticalAlign: -2 }} />
              Parameter k1 (Saturasi TF)
            </span>
            <span className="badge badge-stem">{k1.toFixed(1)}</span>
          </label>
          <input
            id="slider-k1"
            type="range"
            min="0.5"
            max="3.0"
            step="0.1"
            value={k1}
            onChange={(e) => onK1Change(parseFloat(e.target.value))}
          />
          <div className="param-hint">Rentang 0.5 – 3.0 (default 1.5)</div>
        </div>

        <div className="param-item">
          <label htmlFor="slider-b">
            <span>Parameter b (Normalisasi Panjang)</span>
            <span className="badge badge-stem">{b.toFixed(2)}</span>
          </label>
          <input
            id="slider-b"
            type="range"
            min="0.0"
            max="1.0"
            step="0.05"
            value={b}
            onChange={(e) => onBChange(parseFloat(e.target.value))}
          />
          <div className="param-hint">0.0 = tanpa penalti panjang, 1.0 = penalti penuh</div>
        </div>

        <div className="param-item">
          <label htmlFor="slider-topn">
            <span>Jumlah Top-N Hasil</span>
            <span className="badge badge-stem">Top-{Math.min(topN, maxDocs)}</span>
          </label>
          <input
            id="slider-topn"
            type="range"
            min="1"
            max={maxDocs}
            step="1"
            disabled={maxDocs <= 1}
            value={Math.min(topN, maxDocs)}
            onChange={(e) => onTopNChange(parseInt(e.target.value, 10))}
          />
          <div className="param-hint">Dari total {maxDocs} dokumen terindeks</div>
        </div>
      </div>

      <div className="preset-chips">
        <span style={{ fontSize: '0.76rem', color: 'var(--ink-muted)', fontWeight: 600 }}>
          Preset parameter:
        </span>
        <button
          type="button"
          className="chip-btn"
          onClick={() => {
            onK1Change(1.5);
            onBChange(0.75);
          }}
        >
          Standar (k1=1.5, b=0.75)
        </button>
        <button
          type="button"
          className="chip-btn"
          onClick={() => {
            onK1Change(1.2);
            onBChange(0.0);
          }}
        >
          Tanpa Length Norm (k1=1.2, b=0.0)
        </button>
        <button
          type="button"
          className="chip-btn"
          onClick={() => {
            onK1Change(2.0);
            onBChange(1.0);
          }}
        >
          Length Norm Penuh (k1=2.0, b=1.0)
        </button>
      </div>

      {isEmpty && (
        <div className="alert alert-warning">
          <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
          <span>Masukkan query terlebih dahulu untuk menjalankan pencarian BM25.</span>
        </div>
      )}

      {searchError && (
        <div className="alert alert-error" role="alert">
          <span>{searchError}</span>
        </div>
      )}

      {/* Search Results */}
      {searchData && (
        <div style={{ marginTop: '1.25rem' }}>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <div className="row" style={{ gap: '0.5rem' }}>
              <Sparkles size={16} style={{ color: 'var(--accent)' }} />
              <strong style={{ fontSize: '0.94rem' }}>
                Hasil Preprocessing Query &amp; Ranking BM25
              </strong>
            </div>
            <span className="status-pill mono">
              {searchData.positive_count} relevan (&gt;0) • {searchData.elapsed_ms} ms
            </span>
          </div>

          <div className="query-trace">
            {[
              ['1. Case Folding', searchData.query_stages.case_folding],
              ['2. Tokenizing', searchData.query_stages.tokenizing],
              ['3. Filtering', searchData.query_stages.filtering],
              ['4. Stemming (ECS)', searchData.query_stages.stemming],
            ].map(([label, tokens]) => (
              <div key={label}>
                <div className="stage-title">{label}</div>
                <div className="chip-list">
                  {tokens.length === 0 ? (
                    <span style={{ fontSize: '0.78rem', color: 'var(--ink-muted)' }}>(kosong)</span>
                  ) : (
                    tokens.map((t, i) => (
                      <span
                        className={label.includes('Stemming') ? 'badge badge-stem' : 'token-chip'}
                        key={`${label}-${i}`}
                      >
                        {t}
                      </span>
                    ))
                  )}
                </div>
              </div>
            ))}
          </div>

          {searchData.query_empty_after_preprocessing ? (
            <div className="alert alert-warning">
              <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{searchData.warning}</span>
            </div>
          ) : (
            <div className="result-list">
              {searchData.results.map((item) => {
                const ratio = maxScore > 0 ? Math.min(100, (item.score / maxScore) * 100) : 0;
                return (
                  <article
                    key={item.filename}
                    className={`result-card ${item.score === 0 ? 'zero-score' : ''}`}
                  >
                    <div className="result-top">
                      <div className="row" style={{ gap: '0.6rem' }}>
                        <span className={`rank-badge ${item.rank <= 3 && item.score > 0 ? 'top3' : ''}`}>
                          #{item.rank}
                        </span>
                        <span className="result-filename">{item.filename}</span>
                        <span className={getExtClass(item.ext)}>{item.ext}</span>
                      </div>

                      <div className="result-score-box">
                        <div className="mini-bar-track" style={{ width: 90 }}>
                          <div className="mini-bar-fill" style={{ width: `${ratio}%` }} />
                        </div>
                        <span className="score-num">{item.score.toFixed(4)}</span>
                      </div>
                    </div>

                    {item.snippet && <p className="result-snippet">{item.snippet}</p>}

                    <div className="result-footer">
                      <div className="row" style={{ gap: '0.4rem' }}>
                        <span className="mono">|D| = {item.doc_length} token</span>
                        <span>•</span>
                        <span>Term cocok:</span>
                        {item.matched_terms.length === 0 ? (
                          <span>tidak ada</span>
                        ) : (
                          item.matched_terms.map((mt) => (
                            <span className="badge badge-stem" key={mt.term}>
                              {mt.term} ({mt.freq})
                            </span>
                          ))
                        )}
                      </div>

                      <button
                        type="button"
                        className="btn btn-ghost"
                        onClick={() => onInspectDocument(item.filename)}
                      >
                        <Eye size={14} />
                        Inspeksi Preprocessing
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
