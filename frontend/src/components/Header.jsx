import React from 'react';
import { BookOpenText } from 'lucide-react';

export default function Header({ health, healthError, corpus }) {
  return (
    <header className="top-header">
      <div className="header-inner">
        <div className="brand">
          <div className="brand-icon" aria-hidden="true">
            <BookOpenText size={20} />
          </div>
          <div>
            <h1 className="brand-title">Sistem Temu Balik Dokumen Berita</h1>
            <p className="brand-subtitle">
              Enhanced Confix Stripping (ECS) + BM25 • React Frontend &amp; FastAPI Backend
            </p>
          </div>
        </div>

        <nav className="header-nav" aria-label="Navigasi Bagian">
          <a className="nav-link" href="#korpus">
            Korpus
          </a>
          <a className="nav-link" href="#preprocessing">
            Preprocessing
          </a>
          <a className="nav-link" href="#pencarian">
            Pencarian BM25
          </a>
          <a className="nav-link" href="#evaluasi">
            Evaluasi
          </a>
        </nav>

        <div className="header-status">
          {healthError ? (
            <span className="status-pill err" title={healthError}>
              <span className="status-dot" />
              Backend Offline
            </span>
          ) : health ? (
            <span className="status-pill ok">
              <span className="status-dot" />
              API Aktif • PySastrawi {health.sastrawi_version}
            </span>
          ) : (
            <span className="status-pill">Menghubungkan API...</span>
          )}

          {corpus && (
            <span className="status-pill mono">
              {corpus.total_docs} Dok • avgdl {corpus.avgdl.toFixed(1)}
            </span>
          )}
        </div>
      </div>
    </header>
  );
}
