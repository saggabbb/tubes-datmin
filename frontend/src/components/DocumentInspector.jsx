import React, { useMemo, useState } from 'react';
import { FileText, Layers, Search, Sparkles } from 'lucide-react';

export default function DocumentInspector({
  sourceMode,
  selectableFiles,
  selectedFilename,
  onSelectFilename,
  docData,
  loading,
  error,
}) {
  const [activeTab, setActiveTab] = useState('trace');
  const [traceFilter, setTraceFilter] = useState('');
  const [stemFilter, setStemFilter] = useState('');

  const filteredTrace = useMemo(() => {
    if (!docData?.trace_rows) return [];
    const q = traceFilter.trim().toLowerCase();
    if (!q) return docData.trace_rows;
    return docData.trace_rows.filter(
      (row) =>
        row.original.toLowerCase().includes(q) ||
        row.case_folding.toLowerCase().includes(q) ||
        row.stemming.toLowerCase().includes(q)
    );
  }, [docData, traceFilter]);

  const filteredStems = useMemo(() => {
    if (!docData?.unique_stems) return [];
    const q = stemFilter.trim().toLowerCase();
    if (!q) return docData.unique_stems;
    return docData.unique_stems.filter((item) => item.stem.toLowerCase().includes(q));
  }, [docData, stemFilter]);

  const maxStemFreq = useMemo(() => {
    if (!docData?.unique_stems?.length) return 1;
    return Math.max(1, docData.unique_stems[0].frequency);
  }, [docData]);

  return (
    <section id="preprocessing" className="section-card">
      <div className="section-header">
        <div>
          <span className="section-eyebrow">Bagian 3 &amp; 4 • Inspektor Teks &amp; Stemming ECS</span>
          <h2 className="section-title">Preview Dokumen, Tahap Preprocessing &amp; Kata Dasar Unik</h2>
          <p className="section-desc">
            Pipeline tetap: Case Folding → Tokenizing (\w+) → Filtering (Sastrawi + Custom Berita)
            → Stemming ECS (PySastrawi).
          </p>
        </div>

        {sourceMode === 'corpus' && selectableFiles.length > 0 && (
          <select
            className="select-input mono"
            style={{ maxWidth: '380px', width: '100%' }}
            value={selectedFilename || ''}
            onChange={(e) => onSelectFilename(e.target.value)}
            aria-label="Pilih dokumen korpus untuk preview"
          >
            {selectableFiles.map((fname) => (
              <option key={fname} value={fname}>
                {fname}
              </option>
            ))}
          </select>
        )}
      </div>

      {loading && (
        <div className="alert alert-info">
          <span className="spinner" />
          <span>Memproses teks mentah dan menjalankan pipeline ECS...</span>
        </div>
      )}

      {error && (
        <div className="alert alert-error" role="alert">
          <span>{error}</span>
        </div>
      )}

      {!loading && !docData && !error && (
        <div className="alert alert-info">
          <FileText size={18} />
          <span>
            {sourceMode === 'upload'
              ? 'Unggah dokumen di atas untuk melihat hasil preview dan preprocessing.'
              : 'Pilih dokumen dari daftar korpus di atas untuk melihat detail preprocessing.'}
          </span>
        </div>
      )}

      {!loading && docData && (
        <>
          <div className="row" style={{ justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <div className="row" style={{ gap: '0.5rem' }}>
              <span className="badge badge-stem">
                {docData.source === 'upload_temporary' ? 'UPLOAD SEMENTARA' : 'KORPUS'}
              </span>
              <span className="mono" style={{ fontWeight: 700, fontSize: '0.9rem' }}>
                {docData.filename}
              </span>
            </div>
          </div>

          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Token Awal (Tokenizing)</div>
              <div className="kpi-value">{docData.metrics.token_count_raw}</div>
              <div className="kpi-sub">Hasil regex \w+</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Setelah Filtering</div>
              <div className="kpi-value">{docData.metrics.token_count_filtered}</div>
              <div className="kpi-sub">
                {docData.metrics.token_count_raw - docData.metrics.token_count_filtered} stopword
                dibuang
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Total Kata Dasar</div>
              <div className="kpi-value">{docData.metrics.token_count_stemmed}</div>
              <div className="kpi-sub">Panjang dokumen |D|</div>
            </div>
            <div className="kpi-card" style={{ borderColor: 'var(--accent-border)', background: 'var(--accent-soft)' }}>
              <div className="kpi-label" style={{ color: 'var(--accent)' }}>
                Kata Dasar Unik
              </div>
              <div className="kpi-value" style={{ color: 'var(--accent)' }}>
                {docData.metrics.unique_stem_count}
              </div>
              <div className="kpi-sub">Term unik hasil ECS</div>
            </div>
          </div>

          {/* Raw Text Preview */}
          <div style={{ marginBottom: '1.1rem' }}>
            <div className="stage-title" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <FileText size={15} />
              Teks Mentah Dokumen
            </div>
            <div className="raw-preview">{docData.raw_text || '(Dokumen kosong)'}</div>
          </div>

          {/* Split Grid: Preprocessing stages (left) + Unique stems table (right) */}
          <div className="inspector-grid">
            <div>
              <div
                className="row"
                style={{ justifyContent: 'space-between', marginBottom: '0.75rem' }}
              >
                <div className="segmented">
                  <button
                    type="button"
                    className={`segmented-btn ${activeTab === 'trace' ? 'active' : ''}`}
                    onClick={() => setActiveTab('trace')}
                  >
                    <Layers size={14} />
                    Tabel Perbandingan Token
                  </button>
                  <button
                    type="button"
                    className={`segmented-btn ${activeTab === 'stages' ? 'active' : ''}`}
                    onClick={() => setActiveTab('stages')}
                  >
                    <Sparkles size={14} />
                    Ringkasan per Tahap
                  </button>
                </div>

                {activeTab === 'trace' && (
                  <div style={{ position: 'relative' }}>
                    <Search
                      size={14}
                      style={{
                        position: 'absolute',
                        left: 10,
                        top: '50%',
                        transform: 'translateY(-50%)',
                        color: 'var(--ink-muted)',
                      }}
                    />
                    <input
                      type="text"
                      className="input-text"
                      style={{
                        paddingLeft: '2rem',
                        paddingTop: '0.35rem',
                        paddingBottom: '0.35rem',
                        fontSize: '0.82rem',
                      }}
                      placeholder="Cari token..."
                      value={traceFilter}
                      onChange={(e) => setTraceFilter(e.target.value)}
                    />
                  </div>
                )}
              </div>

              {activeTab === 'trace' ? (
                <div className="table-wrap" style={{ maxHeight: 380 }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Token Asli</th>
                        <th>Case Folding</th>
                        <th>Tokenizing</th>
                        <th>Filtering</th>
                        <th>Stemming (ECS)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredTrace.map((row, idx) => {
                        const isRemoved = row.filtering.startsWith('(stopword');
                        const isDeleted = row.case_folding === '(dihapus)';
                        return (
                          <tr key={`${row.original}-${idx}`}>
                            <td className="mono">{row.original}</td>
                            <td className="mono">
                              {isDeleted ? (
                                <span className="badge badge-removed">dihapus</span>
                              ) : (
                                row.case_folding
                              )}
                            </td>
                            <td className="mono">{row.tokenizing}</td>
                            <td>
                              {isRemoved ? (
                                <span className="badge badge-removed">stopword</span>
                              ) : (
                                <span className="mono">{row.filtering}</span>
                              )}
                            </td>
                            <td>
                              {row.stemming !== '-' ? (
                                <span className="badge badge-stem">{row.stemming}</span>
                              ) : (
                                <span style={{ color: 'var(--ink-muted)' }}>-</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div>
                  {[
                    ['1. Case Folding', docData.stages.case_folding],
                    ['2. Tokenizing (\\w+)', docData.stages.tokenizing],
                    ['3. Filtering (Stopword Removal)', docData.stages.filtering],
                    ['4. Stemming (ECS via Sastrawi)', docData.stages.stemming],
                  ].map(([label, list]) => (
                    <div className="stage-box" key={label}>
                      <div className="stage-title">
                        {label} <span className="mono">({list.length})</span>
                      </div>
                      <div className="chip-list">
                        {list.length === 0 ? (
                          <span style={{ fontSize: '0.8rem', color: 'var(--ink-muted)' }}>
                            (kosong)
                          </span>
                        ) : (
                          list.map((tok, i) => (
                            <span className="token-chip" key={`${label}-${i}`}>
                              {tok}
                            </span>
                          ))
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Unique Stems Frequency Table */}
            <div>
              <div
                className="row"
                style={{ justifyContent: 'space-between', marginBottom: '0.75rem' }}
              >
                <strong style={{ fontSize: '0.92rem' }}>
                  Kata Dasar Unik ({docData.unique_stems.length})
                </strong>
                <input
                  type="text"
                  className="input-text"
                  style={{
                    width: 145,
                    paddingTop: '0.35rem',
                    paddingBottom: '0.35rem',
                    fontSize: '0.8rem',
                  }}
                  placeholder="Cari kata dasar..."
                  value={stemFilter}
                  onChange={(e) => setStemFilter(e.target.value)}
                />
              </div>

              <div className="table-wrap" style={{ maxHeight: 380 }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th style={{ width: 46 }}>No</th>
                      <th>Kata Dasar</th>
                      <th style={{ width: 130 }}>Frekuensi</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredStems.map((item, idx) => (
                      <tr key={item.stem}>
                        <td className="mono">{idx + 1}</td>
                        <td className="mono" style={{ fontWeight: 600 }}>
                          {item.stem}
                        </td>
                        <td>
                          <div className="bar-cell">
                            <div className="mini-bar-track">
                              <div
                                className="mini-bar-fill"
                                style={{
                                  width: `${Math.round((item.frequency / maxStemFreq) * 100)}%`,
                                }}
                              />
                            </div>
                            <span className="mono" style={{ fontWeight: 700, minWidth: 22 }}>
                              {item.frequency}
                            </span>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
