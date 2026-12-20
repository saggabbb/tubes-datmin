import React, { useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  FileUp,
  FolderOpen,
  Info,
  RefreshCw,
  Search,
  XCircle,
} from 'lucide-react';

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(mtime) {
  return new Date(mtime * 1000).toLocaleString('id-ID', {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function getExtClass(ext) {
  const lower = (ext || '').toLowerCase();
  if (lower === 'pdf') return 'badge badge-pdf';
  if (lower === 'docx') return 'badge badge-docx';
  if (lower === 'txt') return 'badge badge-txt';
  return 'badge badge-neutral';
}

export default function CorpusPanel({
  folderInput,
  onFolderInputChange,
  onLoadCorpus,
  corpus,
  corpusLoading,
  corpusError,
  sourceMode,
  onSourceModeChange,
  selectedFilename,
  onSelectFilename,
  onUploadFile,
  uploadLoading,
  uploadError,
  uploadedFilename,
}) {
  const [filterText, setFilterText] = useState('');
  const [extFilter, setExtFilter] = useState('ALL');
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef(null);

  const filteredFiles = useMemo(() => {
    if (!corpus?.files) return [];
    const q = filterText.trim().toLowerCase();
    return corpus.files.filter((item) => {
      const matchExt = extFilter === 'ALL' || item.ext === extFilter;
      const matchName = !q || item.filename.toLowerCase().includes(q);
      return matchExt && matchName;
    });
  }, [corpus, filterText, extFilter]);

  const handleFolderSubmit = (event) => {
    event.preventDefault();
    onLoadCorpus(folderInput, false);
  };

  const handleFilePicked = (file) => {
    if (file) {
      onUploadFile(file);
    }
  };

  const failedEntries = corpus ? Object.entries(corpus.failed_files || {}) : [];

  return (
    <section id="korpus" className="section-card">
      <div className="section-header">
        <div>
          <span className="section-eyebrow">Bagian 1 &amp; 2 • Sumber Data &amp; Index</span>
          <h2 className="section-title">Pemilihan Folder Korpus &amp; Daftar Dokumen</h2>
          <p className="section-desc">
            Pencarian BM25 selalu menggunakan korpus pada folder persisten. Anda juga dapat
            mengunggah file sementara khusus untuk pratinjau preprocessing.
          </p>
        </div>

        <div className="segmented" role="tablist" aria-label="Mode Sumber Dokumen">
          <button
            type="button"
            role="tab"
            aria-selected={sourceMode === 'corpus'}
            className={`segmented-btn ${sourceMode === 'corpus' ? 'active' : ''}`}
            onClick={() => onSourceModeChange('corpus')}
          >
            <FolderOpen size={15} />
            Folder Korpus
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={sourceMode === 'upload'}
            className={`segmented-btn ${sourceMode === 'upload' ? 'active' : ''}`}
            onClick={() => onSourceModeChange('upload')}
          >
            <FileUp size={15} />
            Upload Pratinjau
          </button>
        </div>
      </div>

      {/* Folder path bar */}
      <form className="row" onSubmit={handleFolderSubmit}>
        <input
          type="text"
          className="input-text mono"
          style={{ flex: 1, minWidth: '240px' }}
          value={folderInput}
          onChange={(e) => onFolderInputChange(e.target.value)}
          placeholder="documents"
          aria-label="Folder korpus pencarian"
        />
        <button type="submit" className="btn btn-primary" disabled={corpusLoading}>
          {corpusLoading ? <span className="spinner" /> : <FolderOpen size={16} />}
          Muat Folder
        </button>
        <button
          type="button"
          className="btn btn-secondary"
          disabled={corpusLoading}
          onClick={() => onLoadCorpus(folderInput, true)}
          title="Bangun ulang index JSON meskipun file tidak berubah"
        >
          <RefreshCw size={15} />
          Bangun Ulang Index
        </button>
      </form>

      {corpusError && (
        <div className="alert alert-error" role="alert">
          <XCircle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Gagal memuat folder korpus:</strong> {corpusError}
          </div>
        </div>
      )}

      {corpus && (
        <>
          <div className={`alert ${corpus.total_docs > 0 ? 'alert-success' : 'alert-warning'}`}>
            {corpus.total_docs > 0 ? (
              <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: 2 }} />
            ) : (
              <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
            )}
            <div style={{ flex: 1 }}>
              <div>
                <strong>{corpus.status_message}</strong>
              </div>
              <div className="mono" style={{ fontSize: '0.76rem', marginTop: 4, opacity: 0.9 }}>
                Folder: {corpus.folder_path} | Terindeks: {corpus.total_docs} dokumen | avgdl:{' '}
                {corpus.avgdl.toFixed(2)} | Config Hash: {corpus.config_hash.slice(0, 12)}...
              </div>
            </div>
          </div>

          {corpus.ignored_files?.length > 0 && (
            <div className="alert alert-warning">
              <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>
                  {corpus.ignored_files.length} file diabaikan karena format tidak didukung:
                </strong>{' '}
                <span className="mono">{corpus.ignored_files.join(', ')}</span>
              </div>
            </div>
          )}

          {failedEntries.length > 0 && (
            <div className="alert alert-error">
              <XCircle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>{failedEntries.length} file gagal dibaca dan dilewati dari index:</strong>{' '}
                {failedEntries.map(([fname, err]) => `${fname} (${err})`).join('; ')}
              </div>
            </div>
          )}
        </>
      )}

      {/* Upload Preview Mode */}
      {sourceMode === 'upload' && (
        <div style={{ marginTop: '1rem' }}>
          <div className="alert alert-info">
            <Info size={18} style={{ flexShrink: 0, marginTop: 2 }} />
            <div>
              File unggahan diproses sementara untuk <strong>pratinjau &amp; preprocessing</strong>{' '}
              saja dan <strong>tidak</strong> ditambahkan ke index pencarian persisten. Untuk
              memasukkannya ke pencarian, salin file ke folder <span className="mono">documents/</span>.
            </div>
          </div>

          <div
            className={`upload-zone ${dragOver ? 'drag-over' : ''}`}
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragOver(false);
              const file = e.dataTransfer.files?.[0];
              handleFilePicked(file);
            }}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') fileInputRef.current?.click();
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt"
              style={{ display: 'none' }}
              onChange={(e) => handleFilePicked(e.target.files?.[0])}
            />
            <FileUp size={28} style={{ color: 'var(--accent)', marginBottom: 8 }} />
            <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>
              {uploadLoading
                ? 'Memproses dokumen unggahan...'
                : 'Klik atau seret file (.pdf, .docx, .txt) ke sini'}
            </div>
            <div style={{ fontSize: '0.8rem', color: 'var(--ink-muted)', marginTop: 4 }}>
              {uploadedFilename
                ? `File aktif: ${uploadedFilename}`
                : 'Mendukung ekstraksi teks PDF (pdfplumber), DOCX (python-docx), dan TXT (UTF-8)'}
            </div>
          </div>

          {uploadError && (
            <div className="alert alert-error" role="alert">
              <XCircle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>{uploadError}</div>
            </div>
          )}
        </div>
      )}

      {/* Corpus File Table */}
      {corpus && corpus.files.length > 0 && (
        <div style={{ marginTop: '1.25rem' }}>
          <div
            className="row"
            style={{ justifyContent: 'space-between', marginBottom: '0.75rem' }}
          >
            <div className="row" style={{ gap: '0.5rem' }}>
              <Database size={16} style={{ color: 'var(--accent)' }} />
              <strong style={{ fontSize: '0.92rem' }}>
                Daftar Dokumen Korpus ({filteredFiles.length} dari {corpus.files.length})
              </strong>
            </div>

            <div className="row" style={{ gap: '0.5rem' }}>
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
                  style={{ paddingLeft: '2rem', paddingTop: '0.38rem', paddingBottom: '0.38rem', fontSize: '0.82rem' }}
                  placeholder="Filter nama file..."
                  value={filterText}
                  onChange={(e) => setFilterText(e.target.value)}
                />
              </div>

              {['ALL', 'PDF', 'DOCX', 'TXT'].map((ext) => (
                <button
                  key={ext}
                  type="button"
                  className={`chip-btn ${extFilter === ext ? 'active' : ''}`}
                  style={
                    extFilter === ext
                      ? {
                          background: 'var(--accent)',
                          borderColor: 'var(--accent)',
                          color: '#fff',
                        }
                      : undefined
                  }
                  onClick={() => setExtFilter(ext)}
                >
                  {ext === 'ALL' ? 'Semua' : ext}
                </button>
              ))}
            </div>
          </div>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: 52 }}>No</th>
                  <th>Nama File</th>
                  <th style={{ width: 90 }}>Format</th>
                  <th style={{ width: 110 }}>Ukuran</th>
                  <th style={{ width: 165 }}>Terakhir Diubah</th>
                  <th style={{ width: 130 }}>Token Terindeks</th>
                </tr>
              </thead>
              <tbody>
                {filteredFiles.map((file, idx) => {
                  const isSelected = sourceMode === 'corpus' && selectedFilename === file.filename;
                  return (
                    <tr
                      key={file.filename}
                      className={`${file.failed ? '' : 'clickable'} ${isSelected ? 'selected-row' : ''}`}
                      onClick={() => {
                        if (!file.failed) {
                          onSourceModeChange('corpus');
                          onSelectFilename(file.filename);
                        }
                      }}
                    >
                      <td className="mono">{idx + 1}</td>
                      <td style={{ fontWeight: isSelected ? 700 : 500 }}>
                        {file.filename}
                        {file.failed && (
                          <span className="badge badge-removed" style={{ marginLeft: 8 }}>
                            Gagal Dibaca
                          </span>
                        )}
                      </td>
                      <td>
                        <span className={getExtClass(file.ext)}>{file.ext}</span>
                      </td>
                      <td className="mono">{formatBytes(file.size)}</td>
                      <td style={{ fontSize: '0.8rem', color: 'var(--ink-muted)' }}>
                        {formatDate(file.mtime)}
                      </td>
                      <td className="mono">
                        {file.failed ? '-' : file.token_count ?? '-'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
