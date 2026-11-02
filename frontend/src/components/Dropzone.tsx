import React, { useRef, useState } from 'react';
import {
  UploadCloud,
  FileImage,
  Trash2,
  RefreshCw,
  Sparkles,
  AlertCircle,
  Eye,
} from 'lucide-react';

interface DropzoneProps {
  onDiagnose: (file: File) => void;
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
  const [validationError, setValidationError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(1)} KB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const handleFile = (file: File) => {
    setValidationError(null);

    // Validate MIME format per F2.AC2
    const allowed = ['image/jpeg', 'image/png', 'image/webp'];
    if (!allowed.includes(file.type)) {
      setValidationError('Unsupported format. Please supply a JPEG, PNG, or WebP photograph.');
      return;
    }

    // Validate file size (10 MB limit per F2.AC3)
    if (file.size > 10 * 1024 * 1024) {
      setValidationError('File exceeds 10 MB limit. Please select a smaller photograph.');
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    setSelectedFile(file);
    setPreviewUrl(objectUrl);

    // Compute original image dimensions
    const img = new Image();
    img.src = objectUrl;
    img.onload = () => {
      setMetadata({
        name: file.name,
        sizeFormatted: formatFileSize(file.size),
        dimensions: `${img.naturalWidth} × ${img.naturalHeight} px`,
        type: file.type.replace('image/', '').toUpperCase(),
      });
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
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleTriggerDiagnose = () => {
    if (selectedFile && !loading && !disabled) {
      onDiagnose(selectedFile);
    }
  };

  return (
    <div className="w-full bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-xl backdrop-blur-sm transition-colors">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-200 dark:border-slate-800/80">
        <div className="flex items-center space-x-2">
          <FileImage className="w-5 h-5 text-teal-600 dark:text-teal-400" />
          <h2 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">Dermatological Image Viewport</h2>
        </div>
        <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">Max: 10 MB (JPEG / PNG / WebP)</span>
      </div>

      {validationError && (
        <div className="mb-4 p-3 bg-rose-50 dark:bg-rose-950/70 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-300 text-xs rounded-xl flex items-center space-x-2.5">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-600 dark:text-rose-400" />
          <span>{validationError}</span>
        </div>
      )}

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

      {!previewUrl ? (
        /* Empty Upload Dropzone View */
        <div
          onDragEnter={handleDrag}
          onDragOver={handleDrag}
          onDragLeave={handleDrag}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`relative border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all duration-200 group ${
            dragActive
              ? 'border-teal-500 bg-teal-50 dark:bg-teal-950/20'
              : 'border-slate-300 dark:border-slate-700/80 hover:border-teal-500 dark:hover:border-teal-500/60 bg-slate-50/70 dark:bg-slate-950/50 hover:bg-slate-100/70 dark:hover:bg-slate-900/50'
          }`}
        >
          {/* Medical Reticle Crosshairs */}
          <div className="absolute top-3 left-3 text-slate-400 dark:text-slate-600 font-mono text-xs select-none">┌</div>
          <div className="absolute top-3 right-3 text-slate-400 dark:text-slate-600 font-mono text-xs select-none">┐</div>
          <div className="absolute bottom-3 left-3 text-slate-400 dark:text-slate-600 font-mono text-xs select-none">└</div>
          <div className="absolute bottom-3 right-3 text-slate-400 dark:text-slate-600 font-mono text-xs select-none">┘</div>

          <div className="flex flex-col items-center justify-center space-y-3">
            <div className="p-3.5 rounded-2xl bg-teal-500/10 border border-teal-500/20 text-teal-600 dark:text-teal-400 group-hover:scale-105 transition-transform">
              <UploadCloud className="w-8 h-8" />
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">
                Drag and drop skin photograph here, or <span className="text-teal-600 dark:text-teal-400 underline">browse files</span>
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Ensure adequate lighting, clear focus on lesion margins, and minimal shadow occlusions.
              </p>
            </div>
          </div>
        </div>
      ) : (
        /* Image Preview & Clinical Inspection View */
        <div className="space-y-4">
          <div className="relative rounded-xl overflow-hidden bg-slate-100 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 flex items-center justify-center min-h-[300px] max-h-[460px]">
            {/* Viewport Crosshair Indicators */}
            <div className="absolute top-3 left-3 px-2 py-0.5 rounded bg-white/90 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-700/80 text-[11px] font-mono text-teal-700 dark:text-teal-400 z-10 flex items-center gap-1">
              <Eye className="w-3 h-3" />
              <span>Inspection Reticle</span>
            </div>

            <img
              src={previewUrl}
              alt="Skin sample under diagnostic review"
              className="max-h-[440px] w-auto object-contain select-none"
            />

            {/* Target Crosshair Overlay */}
            <div className="absolute inset-0 pointer-events-none flex items-center justify-center opacity-30">
              <div className="w-24 h-24 border border-dashed border-teal-500 dark:border-teal-400 rounded-full flex items-center justify-center">
                <div className="w-2 h-2 bg-teal-500 dark:bg-teal-400 rounded-full"></div>
              </div>
            </div>
          </div>

          {/* Metadata Information Strip */}
          {metadata && (
            <div className="flex flex-wrap items-center justify-between gap-3 p-3 bg-slate-50 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 rounded-xl text-xs">
              <div className="flex flex-wrap items-center gap-4 text-slate-700 dark:text-slate-300">
                <div>
                  <span className="text-slate-500">File:</span>{' '}
                  <span className="font-mono text-slate-800 dark:text-slate-200">{metadata.name}</span>
                </div>
                <div>
                  <span className="text-slate-500">Dimensions:</span>{' '}
                  <span className="font-mono text-slate-800 dark:text-slate-200">{metadata.dimensions}</span>
                </div>
                <div>
                  <span className="text-slate-500">Size:</span>{' '}
                  <span className="font-mono text-slate-800 dark:text-slate-200">{metadata.sizeFormatted}</span>
                </div>
                <div>
                  <span className="text-slate-500">Type:</span>{' '}
                  <span className="px-1.5 py-0.5 bg-slate-200 dark:bg-slate-800 rounded font-mono text-teal-700 dark:text-teal-300">{metadata.type}</span>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="px-2.5 py-1 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white bg-slate-200 hover:bg-slate-300 dark:bg-slate-800 dark:hover:bg-slate-700 rounded-lg text-xs font-medium flex items-center gap-1 transition-colors"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>Replace</span>
                </button>
                <button
                  type="button"
                  onClick={handleClear}
                  className="px-2.5 py-1 text-rose-700 dark:text-rose-300 hover:text-rose-800 dark:hover:text-rose-200 bg-rose-100 hover:bg-rose-200 dark:bg-rose-950/50 dark:hover:bg-rose-900/60 border border-rose-300 dark:border-rose-800/60 rounded-lg text-xs font-medium flex items-center gap-1 transition-colors"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Clear</span>
                </button>
              </div>
            </div>
          )}

          {/* Diagnosis Action Bar */}
          <div className="pt-2">
            <button
              type="button"
              onClick={handleTriggerDiagnose}
              disabled={loading || disabled}
              className={`w-full py-3.5 px-6 rounded-xl font-bold text-sm tracking-wide transition-all shadow-lg flex items-center justify-center gap-2.5 ${
                loading
                  ? 'bg-teal-700/60 text-teal-200 cursor-wait'
                  : 'bg-gradient-to-r from-teal-600 to-teal-500 hover:from-teal-500 hover:to-teal-400 text-white shadow-teal-950/50 hover:shadow-teal-900/80 active:scale-[0.99]'
              }`}
            >
              {loading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin text-teal-300" />
                  <span>Executing Deep Learning Model Inference...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4 text-teal-200" />
                  <span>Run Fungal Screening &amp; Diagnosis</span>
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
