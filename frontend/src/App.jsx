import { useState, useCallback, useRef } from 'react';
import FileUpload from './components/FileUpload';
import ResultPanel from './components/ResultPanel';
import { analyzeStatement } from './api';
import './App.css';

function App() {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState('idle'); // idle | loading | success | error
  const [error, setError] = useState(null);
  const [resultBlob, setResultBlob] = useState(null);
  const [resultFileName, setResultFileName] = useState(null);
  const downloadTriggered = useRef(false);

  const handleFileSelect = useCallback((selectedFile) => {
    setFile(selectedFile);
    setStatus('idle');
    setError(null);
    setResultBlob(null);
    setResultFileName(null);
    downloadTriggered.current = false;
  }, []);

  const handleFileClear = useCallback(() => {
    setFile(null);
    setStatus('idle');
    setError(null);
    setResultBlob(null);
    setResultFileName(null);
    downloadTriggered.current = false;
  }, []);

  const triggerDownload = useCallback((blob, name) => {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, []);

  const handleAnalyze = useCallback(async () => {
    if (!file) return;

    setStatus('loading');
    setError(null);
    setResultBlob(null);
    downloadTriggered.current = false;

    try {
      const blob = await analyzeStatement(file);
      const baseName = file.name.replace(/\.pdf$/i, '');
      const outputName = `${baseName}_analyzed.xlsx`;

      setResultBlob(blob);
      setResultFileName(outputName);
      setStatus('success');

      // Auto-download
      triggerDownload(blob, outputName);
      downloadTriggered.current = true;
    } catch (err) {
      setError(err.message);
      setStatus('error');
    }
  }, [file, triggerDownload]);

  const handleDownload = useCallback(() => {
    if (resultBlob && resultFileName) {
      triggerDownload(resultBlob, resultFileName);
    }
  }, [resultBlob, resultFileName, triggerDownload]);

  const handleRetry = useCallback(() => {
    setStatus('idle');
    setError(null);
    setResultBlob(null);
    setResultFileName(null);
    downloadTriggered.current = false;
  }, []);

  const features = [
    { icon: '📊', label: '15+ Categories', desc: 'Smart categorization' },
    { icon: '🔍', label: 'OCR Support', desc: 'Scanned PDFs too' },
    { icon: '✅', label: 'Balance Validation', desc: 'Row-by-row checks' },
  ];

  return (
    <div className="app">
      {/* Background effects */}
      <div className="bg-grid"></div>
      <div className="bg-glow bg-glow-1"></div>
      <div className="bg-glow bg-glow-2"></div>

      <main className="main-content">
        {/* Hero Section */}
        <header className="hero">
          <div className="hero-badge">
            <span className="badge-dot"></span>
            HDFC Bank Statement Analyzer
          </div>
          <h1 className="hero-title">
            Transform your bank statements into{' '}
            <span className="gradient-text">actionable insights</span>
          </h1>
          <p className="hero-subtitle">
            Upload your HDFC bank statement PDF and get a beautifully organized Excel report 
            with categorized transactions, summaries, and balance validation.
          </p>
        </header>

        {/* Upload Card */}
        <section className="upload-card">
          <div className="card-glow"></div>
          <FileUpload
            file={file}
            onFileSelect={handleFileSelect}
            onFileClear={handleFileClear}
            disabled={status === 'loading'}
          />

          {file && status !== 'loading' && status !== 'success' && (
            <button
              className="analyze-btn"
              onClick={handleAnalyze}
              disabled={!file || status === 'loading'}
            >
              <span className="btn-bg"></span>
              <span className="btn-content">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
                </svg>
                Analyze Statement
              </span>
            </button>
          )}

          <ResultPanel
            status={status}
            error={error}
            fileName={resultFileName}
            onRetry={handleRetry}
            onDownload={handleDownload}
          />
        </section>

        {/* Features Section */}
        <section className="features">
          {features.map((feature, index) => (
            <div className="feature-card" key={index} style={{ animationDelay: `${index * 0.1}s` }}>
              <span className="feature-icon">{feature.icon}</span>
              <h3 className="feature-label">{feature.label}</h3>
              <p className="feature-desc">{feature.desc}</p>
            </div>
          ))}
        </section>
      </main>

      {/* Footer */}
      <footer className="footer">
        <p>Built for HDFC Bank Statements &middot; Fast, Accurate, Secure</p>
      </footer>
    </div>
  );
}

export default App;
