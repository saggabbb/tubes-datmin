import React, { useMemo, useState } from 'react';
import { BarChart3, ChevronDown, ChevronUp } from 'lucide-react';

export default function EvaluationPanel({
  corpus,
  searchData,
  relevantDocs,
  onToggleRelevantDoc,
  onClearRelevantDocs,
  positiveOnly,
  onPositiveOnlyChange,
  evalData,
  evalLoading,
  evalError,
}) {
  const [open, setOpen] = useState(false);
  const [docSearch, setDocSearch] = useState('');

  const indexedFiles = useMemo(() => {
    if (!corpus?.files) return [];
    const q = docSearch.trim().toLowerCase();
    return corpus.files
      .filter((f) => !f.failed)
      .map((f) => f.filename)
      .filter((name) => !q || name.toLowerCase().includes(q));
  }, [corpus, docSearch]);

  if (!searchData || searchData.query_empty_after_preprocessing) {
    return null;
  }

  return (
    <section id="evaluasi" className="section-card">
      <button
        type="button"
        className="collapse-toggle"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
      >
        <div>
          <span className="section-eyebrow">Bagian 8 • Panel Opsional (Evaluasi)</span>
          <h2 className="section-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <BarChart3 size={19} style={{ color: 'var(--accent)' }} />
            Evaluasi Precision &amp; Recall BM25 (Ground Truth Manual)
          </h2>
          <p className="section-desc">
            Tandai dokumen relevan secara manual untuk query aktif{' '}
            <span className="mono">&quot;{searchData.query}&quot;</span> guna menghitung Precision
            dan Recall hasil BM25.
          </p>
        </div>
        {open ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
      </button>

      {open && (
        <div style={{ marginTop: '1rem' }}>
          <div className="row" style={{ justifyContent: 'space-between', marginBottom: '0.75rem' }}>
            <div className="row" style={{ gap: '0.5rem' }}>
              <input
                type="text"
                className="input-text"
                style={{ fontSize: '0.82rem', padding: '0.4rem 0.75rem', minWidth: 220 }}
                placeholder="Filter daftar dokumen ground truth..."
                value={docSearch}
                onChange={(e) => setDocSearch(e.target.value)}
              />
              <span className="status-pill mono">{relevantDocs.length} dipilih</span>
              {relevantDocs.length > 0 && (
                <button type="button" className="btn btn-ghost" onClick={onClearRelevantDocs}>
                  Reset Pilihan
                </button>
              )}
            </div>

            <div className="segmented">
              <button
                type="button"
                className={`segmented-btn ${positiveOnly ? 'active' : ''}`}
                onClick={() => onPositiveOnlyChange(true)}
              >
                Top-{searchData.parameters.top_n} (Skor &gt; 0)
              </button>
              <button
                type="button"
                className={`segmented-btn ${!positiveOnly ? 'active' : ''}`}
                onClick={() => onPositiveOnlyChange(false)}
              >
                Seluruh Top-{searchData.parameters.top_n}
              </button>
            </div>
          </div>

          <div className="gt-checklist">
            {indexedFiles.map((fname) => {
              const checked = relevantDocs.includes(fname);
              return (
                <label key={fname} className={`gt-item ${checked ? 'checked' : ''}`}>
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => onToggleRelevantDoc(fname)}
                  />
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>{fname}</span>
                </label>
              );
            })}
          </div>

          {evalError && (
            <div className="alert alert-error" role="alert">
              <span>{evalError}</span>
            </div>
          )}

          {relevantDocs.length === 0 ? (
            <div className="alert alert-info">
              <span>
                Centang minimal satu dokumen ground truth di atas untuk menghitung metrik Precision
                dan Recall secara otomatis.
              </span>
            </div>
          ) : evalLoading ? (
            <div className="alert alert-info">
              <span className="spinner" />
              <span>Menghitung Precision dan Recall...</span>
            </div>
          ) : (
            evalData && (
              <div className="table-wrap" style={{ marginTop: '1rem' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Metode</th>
                      <th>Terambil (Retrieved)</th>
                      <th>Relevan (Ground Truth)</th>
                      <th>True Positive</th>
                      <th>Precision</th>
                      <th>Recall</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[
                      ['BM25', evalData.bm25],
                    ].map(([label, m]) => (
                      <tr key={label}>
                        <td style={{ fontWeight: 700 }}>{label}</td>
                        <td className="mono">{m.retrieved_count}</td>
                        <td className="mono">{m.relevant_count}</td>
                        <td className="mono">{m.tp}</td>
                        <td>
                          <span className="badge badge-stem">{(m.precision * 100).toFixed(2)}%</span>{' '}
                          <span className="mono" style={{ fontSize: '0.78rem' }}>
                            ({m.precision.toFixed(4)})
                          </span>
                        </td>
                        <td>
                          <span className="badge badge-stem">{(m.recall * 100).toFixed(2)}%</span>{' '}
                          <span className="mono" style={{ fontSize: '0.78rem' }}>
                            ({m.recall.toFixed(4)})
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          )}
        </div>
      )}
    </section>
  );
}
