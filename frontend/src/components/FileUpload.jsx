import { useState, useRef, useCallback } from 'react';

export default function FileUpload({ file, onFileSelect, onFileClear, disabled }) {
  const [isDragOver, setIsDragOver] = useState(false);
  const inputRef = useRef(null);

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!disabled) setIsDragOver(true);
  }, [disabled]);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragOver(false);
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragOver(false);
    if (disabled) return;

    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile && droppedFile.type === 'application/pdf') {
      onFileSelect(droppedFile);
    }
  }, [disabled, onFileSelect]);

  const handleFileChange = useCallback((e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      onFileSelect(selectedFile);
    }
    e.target.value = '';
  }, [onFileSelect]);

  const handleClick = useCallback(() => {
    if (!disabled && inputRef.current) {
      inputRef.current.click();
    }
  }, [disabled]);

  const formatSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="file-upload-wrapper">
      <div
        className={`drop-zone ${isDragOver ? 'drag-over' : ''} ${file ? 'has-file' : ''} ${disabled ? 'disabled' : ''}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={handleClick}
        role="button"
        tabIndex={0}
        aria-label="Upload PDF file"
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf"
          onChange={handleFileChange}
          className="file-input-hidden"
          disabled={disabled}
        />

        {!file ? (
          <div className="drop-zone-content">
            <div className="upload-icon-wrapper">
              <svg className="upload-icon" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="8" y="4" width="48" height="56" rx="4" stroke="currentColor" strokeWidth="2.5" fill="none" />
                <path d="M20 4V0h6l10 10v6h-6L20 4z" fill="none" />
                <polyline points="38,4 38,16 50,16" stroke="currentColor" strokeWidth="2.5" fill="none" strokeLinejoin="round" />
                <line x1="38" y1="4" x2="50" y2="16" stroke="currentColor" strokeWidth="2.5" />
                <line x1="8" y1="4" x2="38" y2="4" stroke="currentColor" strokeWidth="2.5" />
                <line x1="50" y1="16" x2="50" y2="56" stroke="currentColor" strokeWidth="2.5" />
                <text x="32" y="42" textAnchor="middle" fill="currentColor" fontSize="12" fontWeight="700" fontFamily="Inter, sans-serif">PDF</text>
              </svg>
              <div className="upload-icon-glow"></div>
            </div>
            <p className="drop-zone-title">Drop your HDFC statement here</p>
            <p className="drop-zone-subtitle">or click to browse files</p>
            <span className="file-type-badge">PDF files only</span>
          </div>
        ) : (
          <div className="file-info" onClick={(e) => e.stopPropagation()}>
            <div className="file-icon-wrapper">
              <svg className="file-icon" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="6" y="2" width="36" height="44" rx="3" stroke="currentColor" strokeWidth="2" />
                <polyline points="30,2 30,14 42,14" stroke="currentColor" strokeWidth="2" fill="none" strokeLinejoin="round" />
                <line x1="30" y1="2" x2="42" y2="14" stroke="currentColor" strokeWidth="2" />
                <text x="24" y="34" textAnchor="middle" fill="currentColor" fontSize="10" fontWeight="700" fontFamily="Inter, sans-serif">PDF</text>
              </svg>
              <div className="file-check-badge">
                <svg viewBox="0 0 20 20" fill="none">
                  <circle cx="10" cy="10" r="10" fill="url(#checkGrad)" />
                  <polyline points="6,10 9,13 14,7" stroke="white" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
                  <defs>
                    <linearGradient id="checkGrad" x1="0" y1="0" x2="20" y2="20">
                      <stop offset="0%" stopColor="#00d4ff" />
                      <stop offset="100%" stopColor="#0066ff" />
                    </linearGradient>
                  </defs>
                </svg>
              </div>
            </div>
            <div className="file-details">
              <p className="file-name">{file.name}</p>
              <p className="file-size">{formatSize(file.size)}</p>
            </div>
            <button
              className="file-remove-btn"
              onClick={(e) => {
                e.stopPropagation();
                onFileClear();
              }}
              disabled={disabled}
              aria-label="Remove file"
            >
              <svg viewBox="0 0 20 20" fill="none">
                <line x1="5" y1="5" x2="15" y2="15" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                <line x1="15" y1="5" x2="5" y2="15" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
              </svg>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
