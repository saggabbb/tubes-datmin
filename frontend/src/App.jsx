import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  evaluateRetrieval,
  fetchCorpus,
  fetchDocumentPreprocess,
  fetchHealth,
  searchDocuments,
  uploadDocumentForPreprocess,
} from './api.js';
import CorpusPanel from './components/CorpusPanel.jsx';
import DocumentInspector from './components/DocumentInspector.jsx';
import EvaluationPanel from './components/EvaluationPanel.jsx';
import Header from './components/Header.jsx';
import SearchSection from './components/SearchSection.jsx';

export default function App() {
  // Backend health
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(null);

  // Corpus state
  const [folderInput, setFolderInput] = useState('documents');
  const [activeFolder, setActiveFolder] = useState('documents');
  const [corpus, setCorpus] = useState(null);
  const [corpusLoading, setCorpusLoading] = useState(false);
  const [corpusError, setCorpusError] = useState(null);

  // Source mode ('corpus' | 'upload') & document inspection state
  const [sourceMode, setSourceMode] = useState('corpus');
  const [selectedFilename, setSelectedFilename] = useState('');
  const [corpusDocData, setCorpusDocData] = useState(null);
  const [corpusDocLoading, setCorpusDocLoading] = useState(false);
  const [corpusDocError, setCorpusDocError] = useState(null);

  const [uploadDocData, setUploadDocData] = useState(null);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [uploadError, setUploadError] = useState(null);

  // Search state
  const [queryInput, setQueryInput] = useState('');
  const [activeQuery, setActiveQuery] = useState('');
  const [k1, setK1] = useState(1.5);
  const [b, setB] = useState(0.75);
  const [topN, setTopN] = useState(10);
  const [searchData, setSearchData] = useState(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState(null);

  // Evaluation state
  const [relevantDocs, setRelevantDocs] = useState([]);
  const [positiveOnly, setPositiveOnly] = useState(true);
  const [evalData, setEvalData] = useState(null);
  const [evalLoading, setEvalLoading] = useState(false);
  const [evalError, setEvalError] = useState(null);

  const selectableFiles = useMemo(() => {
    if (!corpus?.files) return [];
    return corpus.files.filter((f) => !f.failed).map((f) => f.filename);
  }, [corpus]);

  const loadCorpus = useCallback(async (folder, forceRefresh = false) => {
    const target = (folder || 'documents').trim() || 'documents';
    setCorpusLoading(true);
    setCorpusError(null);
    try {
      const data = await fetchCorpus(target, forceRefresh);
      setCorpus(data);
      setActiveFolder(target);
      const validNames = (data.files || []).filter((f) => !f.failed).map((f) => f.filename);
      setSelectedFilename((prev) => (prev && validNames.includes(prev) ? prev : validNames[0] || ''));
      if (data.total_docs === 0) {
        setSearchData(null);
        setActiveQuery('');
      } else {
        setTopN((prev) => Math.min(Math.max(1, prev), data.total_docs));
      }
    } catch (err) {
      setCorpus(null);
      setCorpusError(err.message);
      setSelectedFilename('');
      setCorpusDocData(null);
      setSearchData(null);
    } finally {
      setCorpusLoading(false);
    }
  }, []);

  // Initial boot: health + default corpus
  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((res) => {
        if (active) {
          setHealth(res);
          setHealthError(null);
        }
      })
      .catch((err) => {
        if (active) {
          setHealthError(err.message);
        }
      });

    loadCorpus('documents', false);
    return () => {
      active = false;
    };
  }, [loadCorpus]);

  // Fetch preprocessing details when corpus selected file changes
  useEffect(() => {
    if (sourceMode !== 'corpus' || !selectedFilename || !corpus || corpus.total_docs === 0) {
      return;
    }
    let cancelled = false;
    setCorpusDocLoading(true);
    setCorpusDocError(null);

    fetchDocumentPreprocess(selectedFilename, activeFolder)
      .then((data) => {
        if (!cancelled) setCorpusDocData(data);
      })
      .catch((err) => {
        if (!cancelled) {
          setCorpusDocData(null);
          setCorpusDocError(err.message);
        }
      })
      .finally(() => {
        if (!cancelled) setCorpusDocLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [sourceMode, selectedFilename, activeFolder, corpus]);

  // Clear active query if user empties the input box
  const handleQueryInputChange = (value) => {
    setQueryInput(value);
    if (!value.trim()) {
      setActiveQuery('');
      setSearchData(null);
      setSearchError(null);
      setEvalData(null);
    }
  };

  // Run search whenever activeQuery or BM25 parameters change (light debounce for slider drag)
  useEffect(() => {
    if (!activeQuery || !corpus || corpus.total_docs === 0) {
      return;
    }
    let cancelled = false;
    const timer = setTimeout(async () => {
      setSearchLoading(true);
      setSearchError(null);
      try {
        const res = await searchDocuments({
          query: activeQuery,
          folder: activeFolder,
          k1,
          b,
          top_n: Math.min(topN, corpus.total_docs),
        });
        if (!cancelled) setSearchData(res);
      } catch (err) {
        if (!cancelled) {
          setSearchError(err.message);
          setSearchData(null);
        }
      } finally {
        if (!cancelled) setSearchLoading(false);
      }
    }, 120);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [activeQuery, activeFolder, k1, b, topN, corpus]);

  // Run Precision/Recall evaluation when ground truth changes
  useEffect(() => {
    if (
      !activeQuery ||
      !searchData ||
      searchData.query_empty_after_preprocessing ||
      relevantDocs.length === 0
    ) {
      setEvalData(null);
      setEvalError(null);
      return;
    }
    let cancelled = false;
    setEvalLoading(true);
    setEvalError(null);

    evaluateRetrieval({
      query: activeQuery,
      folder: activeFolder,
      k1,
      b,
      top_n: Math.min(topN, corpus?.total_docs || topN),
      relevant_docs: relevantDocs,
      positive_only: positiveOnly,
    })
      .then((res) => {
        if (!cancelled) setEvalData(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setEvalError(err.message);
          setEvalData(null);
        }
      })
      .finally(() => {
        if (!cancelled) setEvalLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [activeQuery, activeFolder, k1, b, topN, relevantDocs, positiveOnly, searchData, corpus]);

  const handleUploadFile = async (file) => {
    setUploadLoading(true);
    setUploadError(null);
    try {
      const data = await uploadDocumentForPreprocess(file);
      setUploadDocData(data);
    } catch (err) {
      setUploadDocData(null);
      setUploadError(err.message);
    } finally {
      setUploadLoading(false);
    }
  };

  const handleInspectFromSearch = (filename) => {
    setSourceMode('corpus');
    setSelectedFilename(filename);
    const el = document.getElementById('preprocessing');
    if (el) el.scrollIntoView({ behavior: 'smooth' });
  };

  const handleToggleRelevantDoc = (fname) => {
    setRelevantDocs((prev) =>
      prev.includes(fname) ? prev.filter((item) => item !== fname) : [...prev, fname]
    );
  };

  const showInspector =
    sourceMode === 'upload' || (corpus && corpus.total_docs > 0 && selectableFiles.length > 0);
  const activeDocData = sourceMode === 'upload' ? uploadDocData : corpusDocData;
  const activeDocLoading = sourceMode === 'upload' ? uploadLoading : corpusDocLoading;
  const activeDocError = sourceMode === 'upload' ? uploadError : corpusDocError;

  return (
    <>
      <Header health={health} healthError={healthError} corpus={corpus} />

      <main className="app-container">
        <CorpusPanel
          folderInput={folderInput}
          onFolderInputChange={setFolderInput}
          onLoadCorpus={loadCorpus}
          corpus={corpus}
          corpusLoading={corpusLoading}
          corpusError={corpusError}
          sourceMode={sourceMode}
          onSourceModeChange={setSourceMode}
          selectedFilename={selectedFilename}
          onSelectFilename={setSelectedFilename}
          onUploadFile={handleUploadFile}
          uploadLoading={uploadLoading}
          uploadError={uploadError}
          uploadedFilename={uploadDocData?.filename || ''}
        />

        {showInspector && (
          <DocumentInspector
            sourceMode={sourceMode}
            selectableFiles={selectableFiles}
            selectedFilename={selectedFilename}
            onSelectFilename={setSelectedFilename}
            docData={activeDocData}
            loading={activeDocLoading}
            error={activeDocError}
          />
        )}

        {corpus && corpus.total_docs > 0 && (
          <>
            <SearchSection
              corpus={corpus}
              queryInput={queryInput}
              onQueryInputChange={handleQueryInputChange}
              onSubmitSearch={(q) => {
                setRelevantDocs([]);
                setActiveQuery(q);
              }}
              k1={k1}
              onK1Change={setK1}
              b={b}
              onBChange={setB}
              topN={topN}
              onTopNChange={setTopN}
              searchData={searchData}
              searchLoading={searchLoading}
              searchError={searchError}
              onInspectDocument={handleInspectFromSearch}
            />

            <EvaluationPanel
              corpus={corpus}
              searchData={searchData}
              relevantDocs={relevantDocs}
              onToggleRelevantDoc={handleToggleRelevantDoc}
              onClearRelevantDocs={() => setRelevantDocs([])}
              positiveOnly={positiveOnly}
              onPositiveOnlyChange={setPositiveOnly}
              evalData={evalData}
              evalLoading={evalLoading}
              evalError={evalError}
            />
          </>
        )}
      </main>
    </>
  );
}
