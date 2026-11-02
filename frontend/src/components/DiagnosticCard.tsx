import React, { useState } from 'react';
import {
  ShieldCheck,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Cpu,
  Clock,
  Sparkles,
  Info,
  CheckCircle2,
  Stethoscope,
} from 'lucide-react';
import { DiagnosticResultDTO } from '../types';

interface DiagnosticCardProps {
  result: DiagnosticResultDTO;
}

export const DiagnosticCard: React.FC<DiagnosticCardProps> = ({ result }) => {
  const [showProbabilities, setShowProbabilities] = useState(false);
  const isHealthy = result.verdict === 'HEALTHY';

  return (
    <div className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-xl space-y-6 transition-colors">
      {/* Primary Diagnostic Verdict Banner */}
      <div
        className={`p-5 rounded-xl border flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 transition-all ${
          isHealthy
            ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-600/50 text-emerald-950 dark:text-emerald-200'
            : 'bg-amber-50 dark:bg-amber-950/40 border-amber-200 dark:border-amber-600/50 text-amber-950 dark:text-amber-200'
        }`}
      >
        <div className="flex items-start sm:items-center space-x-3.5">
          <div
            className={`p-3 rounded-xl border ${
              isHealthy
                ? 'bg-emerald-100 dark:bg-emerald-500/10 border-emerald-300 dark:border-emerald-500/30 text-emerald-600 dark:text-emerald-400'
                : 'bg-amber-100 dark:bg-amber-500/10 border-amber-300 dark:border-amber-500/30 text-amber-600 dark:text-amber-400'
            }`}
          >
            {isHealthy ? <ShieldCheck className="w-7 h-7" /> : <AlertTriangle className="w-7 h-7" />}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span
                className={`text-xs font-mono font-bold uppercase tracking-wider px-2 py-0.5 rounded-full ${
                  isHealthy
                    ? 'bg-emerald-100 dark:bg-emerald-900/80 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-700'
                    : 'bg-amber-100 dark:bg-amber-900/80 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-700'
                }`}
              >
                Diagnostic Verdict: {result.verdict}
              </span>
              {result.is_uncertain && (
                <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-rose-100 dark:bg-rose-950 text-rose-800 dark:text-rose-300 border border-rose-300 dark:border-rose-800">
                  Ambiguous (Low Confidence)
                </span>
              )}
            </div>

            <h3 className="text-xl sm:text-2xl font-extrabold text-slate-900 dark:text-white mt-1 tracking-tight">
              {isHealthy ? 'Healthy Skin Tissue (Normal Control)' : result.infection_subtype}
            </h3>
          </div>
        </div>

        {/* Confidence Calibrated Score */}
        <div className="sm:text-right bg-slate-50 dark:bg-slate-950/60 px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-800">
          <span className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider block font-mono">
            Model Confidence
          </span>
          <span
            className={`text-2xl font-black font-mono tracking-tight ${
              isHealthy ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400'
            }`}
          >
            {result.confidence_percentage}
          </span>
        </div>
      </div>

      {/* Clinical Guidance Synopsis */}
      <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800/90 space-y-2">
        <div className="flex items-center space-x-2 text-xs font-bold text-teal-600 dark:text-teal-400 uppercase tracking-wider">
          <Stethoscope className="w-4 h-4" />
          <span>Clinical Screening Guidance</span>
        </div>
        <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed font-sans">{result.clinical_summary}</p>
        <div className="pt-2 flex items-center gap-2 text-xs text-slate-500 border-t border-slate-200 dark:border-slate-800/60">
          <Info className="w-3.5 h-3.5 flex-shrink-0 text-slate-400" />
          <span>
            Laboratory confirmation via 10–20% Potassium Hydroxide (KOH) preparation or fungal culture recommended.
          </span>
        </div>
      </div>

      {/* Probability Breakdown Toggle Button */}
      <div className="border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden bg-slate-50 dark:bg-slate-950/40">
        <button
          type="button"
          onClick={() => setShowProbabilities(!showProbabilities)}
          className="w-full p-4 flex items-center justify-between text-left hover:bg-slate-100 dark:hover:bg-slate-800/40 transition-colors"
        >
          <div className="flex items-center space-x-2">
            <Sparkles className="w-4 h-4 text-teal-600 dark:text-teal-400" />
            <span className="text-sm font-semibold text-slate-900 dark:text-white">Full Probability Vector Breakdown</span>
            <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">(6 Candidate Classes)</span>
          </div>
          <div className="flex items-center space-x-1.5 text-xs text-teal-600 dark:text-teal-400 font-medium">
            <span>{showProbabilities ? 'Hide Distribution' : 'Show Distribution'}</span>
            {showProbabilities ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </div>
        </button>

        {/* Collapsible Probability Distribution Bars */}
        {showProbabilities && (
          <div className="p-5 border-t border-slate-200 dark:border-slate-800/80 space-y-3 bg-white dark:bg-slate-950/80">
            {Object.entries(result.probability_breakdown)
              .sort(([, a], [, b]) => b - a)
              .map(([className, prob]) => {
                const percentage = (prob * 100).toFixed(2);
                const isSelected = isHealthy
                  ? className.includes('Healthy')
                  : className === result.infection_subtype;

                return (
                  <div key={className} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className={`font-medium ${isSelected ? 'text-teal-600 dark:text-teal-300 font-bold' : 'text-slate-700 dark:text-slate-300'}`}>
                        {className}
                        {isSelected && <span className="ml-1 text-[11px] text-teal-600 dark:text-teal-400 font-mono">(Top-1 Pred)</span>}
                      </span>
                      <span className="font-mono text-slate-700 dark:text-slate-300 font-semibold">{percentage}%</span>
                    </div>

                    <div className="w-full bg-slate-200 dark:bg-slate-800 rounded-full h-2 overflow-hidden">
                      <div
                        className={`h-2 rounded-full transition-all duration-500 ${
                          isSelected
                            ? isHealthy
                              ? 'bg-emerald-500'
                              : 'bg-teal-500'
                            : 'bg-slate-400 dark:bg-slate-600'
                        }`}
                        style={{ width: `${percentage}%` }}
                      ></div>
                    </div>
                  </div>
                );
              })}
          </div>
        )}
      </div>

      {/* Hardware Execution & Performance Telemetry Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-200 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400">
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-1.5 font-mono">
            <Clock className="w-3.5 h-3.5 text-teal-600 dark:text-teal-400" />
            <span>Forward Pass:</span>
            <span className="text-slate-900 dark:text-white font-semibold">{result.execution_metadata.latency_ms} ms</span>
          </div>

          <div className="flex items-center space-x-1.5 font-mono">
            <Cpu className="w-3.5 h-3.5 text-teal-600 dark:text-teal-400" />
            <span>Compute Device:</span>
            <span className="text-slate-900 dark:text-white font-semibold">{result.execution_metadata.device}</span>
          </div>
        </div>

        <div className="flex items-center space-x-1.5 font-mono text-[11px] text-slate-500">
          <CheckCircle2 className="w-3 h-3 text-emerald-500" />
          <span>Model: {result.execution_metadata.model_version}</span>
        </div>
      </div>
    </div>
  );
};

