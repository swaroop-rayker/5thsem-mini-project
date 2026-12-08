import React, { useRef, useState } from 'react';
import { AlertCircle, Camera, RefreshCw, Trash2, Upload } from 'lucide-react';
import { QualityIssue, imageQualityIssues, measureImageQuality } from '../utils/imageQuality';

interface DropzoneProps {
  /** overrideQuality: screen despite dark / washed-out / blurry warnings. */
  onDiagnose: (file: File, overrideQuality?: boolean) => void;
  loading: boolean;
  disabled?: boolean;
}

export interface ImageMetadata {
  name: string;
  sizeFormatted: string;
  dimensions: string;
  type: string;
}

export const Dropzone: React.FC<DropzoneProps> = ({ onDiagnose, loading, disabled = false }) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [metadata, setMetadata] = useState<ImageMetadata | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [showReticle, setShowReticle] = useState(true);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [qualityIssues, setQualityIssues] = useState<QualityIssue[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(1)} KB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const handleFile = (file: File) => {
    setValidationError(null);

    const allowed = ['image/jpeg', 'image/png', 'image/webp'];
    if (!allowed.includes(file.type)) {
      setValidationError('Unsupported format. Please supply a JPEG, PNG, or WebP photograph.');
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setValidationError('File exceeds 10 MB limit. Please select a smaller photograph.');
      return;
    }

    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }

    const objectUrl = URL.createObjectURL(file);
    setSelectedFile(file);
    setPreviewUrl(objectUrl);
    setQualityIssues([]);

    const img = new Image();
    img.src = objectUrl;
    img.onload = () => {
      setMetadata({
        name: file.name,
        sizeFormatted: formatFileSize(file.size),
        dimensions: `${img.naturalWidth}×${img.naturalHeight}`,
        type: file.type.replace('image/', '').toUpperCase(),
      });
      try {
        setQualityIssues(imageQualityIssues(measureImageQuality(img)));
      } catch {
        setQualityIssues([]); // the server re-checks every upload anyway
      }
    };
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleClear = () => {
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }
    setSelectedFile(null);
    setPreviewUrl(null);
    setMetadata(null);
    setValidationError(null);
    setQualityIssues([]);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleTriggerDiagnose = () => {
    if (selectedFile && !loading && !disabled && qualityIssues.length === 0) {
      onDiagnose(selectedFile);
    }
  };

  // Any retake warning may be knowingly overridden; the result discloses it.
  const handleDiagnoseAnyway = () => {
    if (selectedFile && !loading && !disabled) {
      onDiagnose(selectedFile, true);
    }
  };

  return (
    <section
      aria-label="Optical Specimen Chamber"
      className="w-full bg-surface border border-hairline rounded-md overflow-hidden transition-colors"
    >
      {/* Chamber Instrument Header */}
      <div className="px-4 py-2.5 border-b border-hairline flex items-center justify-between gap-2 bg-surface">
        <span className="text-[11px] font-mono uppercase tracking-[0.08em] text-ink-secondary font-semibold">
          01 // Optical Specimen Chamber
        </span>

        {previewUrl ? (
          <div
            role="group"
            aria-label="Optical Reticle Mode"
            className="inline-flex p-0.5 rounded bg-subtle border border-hairline text-[11px] font-mono"
          >
            <button
              type="button"
              onClick={() => setShowReticle(true)}
              className={`px-2 py-0.5 rounded transition-colors ${
                showReticle
                  ? 'bg-accent-primary text-white font-semibold'
                  : 'text-ink-secondary hover:text-ink-primary'
              }`}
            >
              Reticle
            </button>
            <button
              type="button"
              onClick={() => setShowReticle(false)}
              className={`px-2 py-0.5 rounded transition-colors ${
                !showReticle
                  ? 'bg-accent-primary text-white font-semibold'
                  : 'text-ink-secondary hover:text-ink-primary'
              }`}
            >
              Clean
            </button>
          </div>
        ) : (
          <span className="text-[11px] font-mono text-ink-muted">JPEG · PNG · WebP ≤ 10 MB</span>
        )}
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        className="hidden"
        onChange={(e) => {
          if (e.target.files && e.target.files[0]) {
            handleFile(e.target.files[0]);
          }
        }}
      />

      <div className="p-4 space-y-3">
        {validationError && (
          <div
            role="alert"
            className="p-2.5 rounded border text-xs flex items-center gap-2"
            style={{
              backgroundColor: 'var(--status-nonskin-bg)',
              borderColor: 'var(--status-nonskin-border)',
              color: 'var(--status-nonskin-ink)',
            }}
          >
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{validationError}</span>
          </div>
        )}

        {!previewUrl ? (
          /* Empty Optical Dropzone */
          <div className="space-y-3">
            <div
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  fileInputRef.current?.click();
                }
              }}
              className={`relative bg-chamber rounded border transition-colors cursor-pointer min-h-[300px] p-8 flex flex-col items-center justify-center text-center group ${
                dragActive
                  ? 'border-accent-primary'
                  : 'border-[#242B33] hover:border-accent-primary'
              }`}
            >
              {/* Leica Corner Registration Brackets */}
              <div className="absolute top-3.5 left-3.5 w-4 h-4 border-t border-l border-white/30 pointer-events-none" />
              <div className="absolute top-3.5 right-3.5 w-4 h-4 border-t border-r border-white/30 pointer-events-none" />
              <div className="absolute bottom-3.5 left-3.5 w-4 h-4 border-b border-l border-white/30 pointer-events-none" />
              <div className="absolute bottom-3.5 right-3.5 w-4 h-4 border-b border-r border-white/30 pointer-events-none" />

              <div className="w-11 h-11 rounded border border-white/15 bg-white/5 flex items-center justify-center text-[#2DD4BF] mb-3.5 group-hover:border-[#2DD4BF]/50 transition-colors">
                <Upload className="w-5 h-5" />
              </div>

              <h2 className="text-sm font-semibold text-white tracking-tight">
                Upload Skin Specimen
              </h2>
              <p className="text-xs text-[#98A2AE] mt-1 max-w-xs leading-relaxed">
                Drag and drop a close-up photograph here, or{' '}
                <span className="text-[#2DD4BF] underline underline-offset-2 font-medium">
                  browse local files
                </span>
                .
              </p>

              <div className="mt-5 pt-3.5 border-t border-white/10 w-full max-w-xs grid grid-cols-3 gap-2 text-[10px] font-mono text-[#98A2AE]">
                <span>10–15 cm</span>
                <span>Bright Light</span>
                <span>Sharp Margin</span>
              </div>
            </div>
          </div>
        ) : (
          /* Loaded Optical Chamber + Metadata Strip + Actions */
          <div className="space-y-3">
            {/* Matte Neutral Dark Well (#0E1115 / #07090B) */}
            <div className="relative rounded overflow-hidden bg-chamber border border-[#242B33] flex items-center justify-center min-h-[290px] max-h-[380px]">
              <img
                src={previewUrl}
                alt="Skin specimen under optical screening"
                className="max-h-[360px] w-auto object-contain select-none p-2"
              />

              {/* Toggleable Leica Precision Crosshair & Corner Ticks */}
              {showReticle && (
                <div className="absolute inset-0 pointer-events-none select-none">
                  <div className="absolute top-3 left-3 w-5 h-5 border-t border-l border-white/40" />
                  <div className="absolute top-3 right-3 w-5 h-5 border-t border-r border-white/40" />
                  <div className="absolute bottom-3 left-3 w-5 h-5 border-b border-l border-white/40" />
                  <div className="absolute bottom-3 right-3 w-5 h-5 border-b border-r border-white/40" />

                  <div className="absolute inset-y-4 left-1/2 w-px bg-white/15" />
                  <div className="absolute inset-x-4 top-1/2 h-px bg-white/15" />

                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-7 h-7 border border-white/35 rounded-full flex items-center justify-center">
                      <div className="w-1 h-1 bg-white/60 rounded-full" />
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* 3-Cell Hairline Specimen Metadata Strip */}
            {metadata && (
              <div className="grid grid-cols-3 divide-x divide-hairline border border-hairline rounded bg-subtle text-[11px] font-mono tabular-nums">
                <div className="px-2.5 py-2 min-w-0">
                  <span className="block text-[9px] uppercase tracking-wider text-ink-muted">File</span>
                  <span className="block text-ink-primary truncate font-medium" title={metadata.name}>
                    {metadata.name}
                  </span>
                </div>
                <div className="px-2.5 py-2 min-w-0">
                  <span className="block text-[9px] uppercase tracking-wider text-ink-muted">
                    Resolution
                  </span>
                  <span className="block text-ink-primary truncate font-medium">
                    {metadata.dimensions} px
                  </span>
                </div>
                <div className="px-2.5 py-2 min-w-0">
                  <span className="block text-[9px] uppercase tracking-wider text-ink-muted">
                    Format / Size
                  </span>
                  <span className="block text-ink-primary truncate font-medium">
                    {metadata.type} · {metadata.sizeFormatted}
                  </span>
                </div>
              </div>
            )}

            {/* Capture-quality retake hints */}
            {qualityIssues.length > 0 && (
              <div
                role="alert"
                className="p-2.5 rounded border text-xs space-y-1"
                style={{
                  backgroundColor: 'var(--status-closeup-bg)',
                  borderColor: 'var(--status-closeup-border)',
                  color: 'var(--status-closeup-ink)',
                }}
              >
                <span className="flex items-center gap-1.5 font-semibold">
                  <Camera className="w-4 h-4 flex-shrink-0" />
                  Please retake this photo
                </span>
                <ul className="list-disc pl-5 space-y-0.5">
                  {qualityIssues.map((issue) => (
                    <li key={issue.code}>{issue.message}</li>
                  ))}
                </ul>
                <div className="pt-1 flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={handleDiagnoseAnyway}
                    disabled={loading || disabled}
                    className="px-2.5 py-1 rounded border text-[11px] font-semibold bg-surface hover:bg-subtle disabled:opacity-50"
                    style={{ borderColor: 'var(--status-closeup-border)', color: 'var(--status-closeup-ink)' }}
                  >
                    {loading ? 'Screening…' : 'Run screening anyway'}
                  </button>
                  <span className="text-[11px]">Results may be less reliable.</span>
                </div>
              </div>
            )}

            {/* Primary & Secondary Action Bar */}
            <div className="flex items-center gap-2 pt-0.5">
              <button
                type="button"
                onClick={handleTriggerDiagnose}
                disabled={loading || disabled || qualityIssues.length > 0}
                title={qualityIssues.length > 0 ? 'Retake the photo first' : undefined}
                className={`relative overflow-hidden flex-1 py-2.5 px-4 rounded font-semibold text-xs sm:text-sm tracking-tight transition-colors flex items-center justify-center gap-2 ${
                  loading
                    ? 'bg-accent-hover text-white cursor-wait opacity-90'
                    : 'bg-accent-primary hover:bg-accent-hover text-white active:opacity-95'
                }`}
              >
                {loading && (
                  <span className="w-3.5 h-3.5 border-2 border-white/40 border-t-white rounded-full animate-spin" />
                )}
                <span>{loading ? 'Executing Optical Gate & Ensemble...' : 'Run Clinical Screening'}</span>
              </button>

              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={loading}
                title="Replace specimen photo"
                className="px-3 py-2.5 rounded border border-hairline bg-surface hover:bg-subtle text-ink-primary text-xs font-medium flex items-center gap-1.5 transition-colors disabled:opacity-50"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Replace</span>
              </button>

              <button
                type="button"
                onClick={handleClear}
                disabled={loading}
                title="Clear specimen"
                className="px-3 py-2.5 rounded border border-hairline bg-surface hover:bg-subtle text-ink-secondary hover:text-ink-primary text-xs font-medium flex items-center gap-1.5 transition-colors disabled:opacity-50"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Clear</span>
              </button>
            </div>
          </div>
        )}
      </div>
    </section>
  );
};
