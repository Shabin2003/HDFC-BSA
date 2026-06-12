export default function ResultPanel({ status, error, fileName, onRetry, onDownload }) {
  if (status === 'idle') return null;

  return (
    <div className={`result-panel result-${status}`}>
      {status === 'loading' && (
        <div className="result-loading">
          <div className="loader-wrapper">
            <div className="loader-ring">
              <div className="loader-ring-inner"></div>
            </div>
            <div className="loader-pulse"></div>
          </div>
          <div className="loading-text">
            <h3>Analyzing your statement</h3>
            <p>Parsing transactions, categorizing expenses, and validating balances…</p>
          </div>
          <div className="loading-steps">
            <div className="loading-step active">
              <span className="step-dot"></span>
              <span>Extracting data from PDF</span>
            </div>
            <div className="loading-step">
              <span className="step-dot"></span>
              <span>Categorizing transactions</span>
            </div>
            <div className="loading-step">
              <span className="step-dot"></span>
              <span>Generating Excel report</span>
            </div>
          </div>
        </div>
      )}

      {status === 'success' && (
        <div className="result-success">
          <div className="success-icon-wrapper">
            <svg className="success-icon" viewBox="0 0 80 80" fill="none">
              <circle cx="40" cy="40" r="36" stroke="url(#successGrad)" strokeWidth="3" fill="none" className="success-circle" />
              <polyline points="24,40 36,52 56,30" stroke="url(#successGrad)" strokeWidth="3.5" fill="none" strokeLinecap="round" strokeLinejoin="round" className="success-check" />
              <defs>
                <linearGradient id="successGrad" x1="0" y1="0" x2="80" y2="80">
                  <stop offset="0%" stopColor="#00d4ff" />
                  <stop offset="100%" stopColor="#00ff88" />
                </linearGradient>
              </defs>
            </svg>
          </div>
          <h3>Analysis Complete!</h3>
          <p className="success-subtitle">Your Excel report is ready with categorized transactions.</p>
          {fileName && (
            <button className="download-btn" onClick={onDownload}>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              Download Report
            </button>
          )}
        </div>
      )}

      {status === 'error' && (
        <div className="result-error">
          <div className="error-icon-wrapper">
            <svg className="error-icon" viewBox="0 0 80 80" fill="none">
              <circle cx="40" cy="40" r="36" stroke="#ff4466" strokeWidth="3" fill="none" />
              <line x1="28" y1="28" x2="52" y2="52" stroke="#ff4466" strokeWidth="3" strokeLinecap="round" />
              <line x1="52" y1="28" x2="28" y2="52" stroke="#ff4466" strokeWidth="3" strokeLinecap="round" />
            </svg>
          </div>
          <h3>Something went wrong</h3>
          <p className="error-message">{error || 'An unexpected error occurred. Please try again.'}</p>
          <button className="retry-btn" onClick={onRetry}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="23 4 23 10 17 10" />
              <path d="M20.49 15a9 9 0 11-2.12-9.36L23 10" />
            </svg>
            Try Again
          </button>
        </div>
      )}
    </div>
  );
}
