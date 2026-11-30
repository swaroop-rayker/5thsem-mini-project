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
  CameraOff,
  ScanSearch,
  Pill,
  Droplets,
  HeartPulse,
  ListOrdered,
  CalendarClock,
} from 'lucide-react';
import { DiagnosticResultDTO } from '../types';

interface DiagnosticCardProps {
  result: DiagnosticResultDTO;
}

export const DiagnosticCard: React.FC<DiagnosticCardProps> = ({ result }) => {
  const [showProbabilities, setShowProbabilities] = useState(result.verdict === 'INFECTED');
  const [showCurePlan, setShowCurePlan] = useState(true);

  const isHealthy = result.verdict === 'HEALTHY';
  const isInfected = result.verdict === 'INFECTED';
  const isNonSkin = result.verdict === 'NON_SKIN';
  const isNeedsCloseup = result.verdict === 'NEEDS_CLOSEUP';

  const { skin_analysis: skinAnalysis, cure_plan: curePlan } = result;
  const probEntries = Object.entries(result.probability_breakdown).sort(([, a], [, b]) => b - a);

  const bannerColors = isNonSkin
    ? 'bg-rose-50 dark:bg-rose-950/40 border-rose-200 dark:border-rose-600/50 text-rose-950 dark:text-rose-200'
    : isNeedsCloseup
      ? 'bg-sky-50 dark:bg-sky-950/40 border-sky-200 dark:border-sky-600/50 text-sky-950 dark:text-sky-200'
      : isHealthy
        ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-600/50 text-emerald-950 dark:text-emerald-200'
        : 'bg-amber-50 dark:bg-amber-950/40 border-amber-200 dark:border-amber-600/50 text-amber-950 dark:text-amber-200';

  const iconBoxColors = isNonSkin
    ? 'bg-rose-100 dark:bg-rose-500/10 border-rose-300 dark:border-rose-500/30 text-rose-600 dark:text-rose-400'
    : isNeedsCloseup
      ? 'bg-sky-100 dark:bg-sky-500/10 border-sky-300 dark:border-sky-500/30 text-sky-600 dark:text-sky-400'
      : isHealthy
        ? 'bg-emerald-100 dark:bg-emerald-500/10 border-emerald-300 dark:border-emerald-500/30 text-emerald-600 dark:text-emerald-400'
        : 'bg-amber-100 dark:bg-amber-500/10 border-amber-300 dark:border-amber-500/30 text-amber-600 dark:text-amber-400';

  const badgeColors = isNonSkin
    ? 'bg-rose-100 dark:bg-rose-900/80 text-rose-800 dark:text-rose-300 border border-rose-300 dark:border-rose-700'
    : isNeedsCloseup
      ? 'bg-sky-100 dark:bg-sky-900/80 text-sky-800 dark:text-sky-300 border border-sky-300 dark:border-sky-700'
      : isHealthy
        ? 'bg-emerald-100 dark:bg-emerald-900/80 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-700'
        : 'bg-amber-100 dark:bg-amber-900/80 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-700';

  return (
    <div className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-xl space-y-5 transition-colors">
      {/* Skin Presence & Framing Detail Telemetry */}
      <div className="grid grid-cols-3 gap-2.5">
        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800">
          <span className="text-[10px] font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400 block">
            Skin Detected
          </span>
          <span
            className={`text-xs font-bold mt-0.5 inline-block ${
              skinAnalysis.skin_detected
                ? 'text-emerald-600 dark:text-emerald-400'
                : 'text-rose-600 dark:text-rose-400'
            }`}
          >
            {skinAnalysis.skin_detected ? 'Yes (Human Skin)' : 'No (Unrelated)'}
          </span>
        </div>

        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800">
          <span className="text-[10px] font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400 block">
            Detail / Closeness
          </span>
          <span
            className={`text-xs font-bold mt-0.5 inline-block ${
              skinAnalysis.detail_level === 'CLOSE_UP_DETAILED'
                ? 'text-teal-600 dark:text-teal-400'
                : skinAnalysis.detail_level === 'LOW_DETAIL'
                  ? 'text-amber-600 dark:text-amber-400'
                  : 'text-rose-600 dark:text-rose-400'
            }`}
          >
            {skinAnalysis.detail_level === 'CLOSE_UP_DETAILED'
              ? `Close-Up (${skinAnalysis.closeness_percentage})`
              : skinAnalysis.detail_level === 'LOW_DETAIL'
                ? `Low Detail (${skinAnalysis.closeness_percentage})`
                : 'N/A (0.0%)'}
          </span>
        </div>

        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800">
          <span className="text-[10px] font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400 block">
            Skin Coverage
          </span>
          <span className="text-xs font-bold font-mono text-slate-900 dark:text-slate-200 mt-0.5 inline-block">
            {skinAnalysis.skin_coverage_percentage}
          </span>
        </div>
      </div>

      {/* Primary Diagnostic Verdict / Gate Warning Banner */}
      <div className={`p-5 rounded-xl border flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 transition-all ${bannerColors}`}>
        <div className="flex items-start sm:items-center space-x-3.5">
          <div className={`p-3 rounded-xl border ${iconBoxColors}`}>
            {isNonSkin ? (
              <CameraOff className="w-7 h-7" />
            ) : isNeedsCloseup ? (
              <ScanSearch className="w-7 h-7" />
            ) : isHealthy ? (
              <ShieldCheck className="w-7 h-7" />
            ) : (
              <AlertTriangle className="w-7 h-7" />
            )}
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className={`text-xs font-mono font-bold uppercase tracking-wider px-2 py-0.5 rounded-full ${badgeColors}`}>
                {isNonSkin
                  ? 'Screening Halted: Non-Skin Photo'
                  : isNeedsCloseup
                    ? 'Framing Warning: Close-Up Needed'
                    : `Diagnostic Verdict: ${result.verdict}`}
              </span>
              {result.diagnosis_performed && result.is_uncertain && (
                <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-rose-100 dark:bg-rose-950 text-rose-800 dark:text-rose-300 border border-rose-300 dark:border-rose-800">
                  Corroboration Advised
                </span>
              )}
            </div>

            <h3 className="text-xl sm:text-2xl font-extrabold text-slate-900 dark:text-white mt-1 tracking-tight">
              {isNonSkin
                ? 'Please Upload a Pic of Your Skin'
                : isNeedsCloseup
                  ? 'Send a More Detailed Close-Up Photo'
                  : isHealthy
                    ? 'Healthy Skin Tissue (Normal Control)'
                    : result.infection_subtype}
            </h3>
          </div>
        </div>

        {/* Confidence / Closeness Score */}
        <div className="sm:text-right bg-slate-50 dark:bg-slate-950/60 px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-800">
          <span className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider block font-mono">
            {result.diagnosis_performed ? 'Model Confidence' : 'Skin Detail Score'}
          </span>
          <span
            className={`text-2xl font-black font-mono tracking-tight ${
              isNonSkin
                ? 'text-rose-600 dark:text-rose-400'
                : isNeedsCloseup
                  ? 'text-sky-600 dark:text-sky-400'
                  : isHealthy
                    ? 'text-emerald-600 dark:text-emerald-400'
                    : 'text-amber-600 dark:text-amber-400'
            }`}
          >
            {result.diagnosis_performed ? result.confidence_percentage : skinAnalysis.closeness_percentage}
          </span>
        </div>
      </div>

      {/* Clinical Guidance / Gate Instructions */}
      <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800/90 space-y-2">
        <div className="flex items-center space-x-2 text-xs font-bold text-teal-600 dark:text-teal-400 uppercase tracking-wider">
          <Stethoscope className="w-4 h-4" />
          <span>{result.diagnosis_performed ? 'Clinical Screening Guidance' : 'Image Capture Guidance'}</span>
        </div>
        <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed font-sans">
          {result.clinical_summary}
        </p>
        {result.diagnosis_performed ? (
          <div className="pt-2 flex items-center gap-2 text-xs text-slate-500 border-t border-slate-200 dark:border-slate-800/60">
            <Info className="w-3.5 h-3.5 flex-shrink-0 text-slate-400" />
            <span>
              Laboratory confirmation via 10–20% Potassium Hydroxide (KOH) preparation or fungal culture recommended.
            </span>
          </div>
        ) : (
          <div className="pt-2 flex items-center gap-2 text-xs text-slate-500 border-t border-slate-200 dark:border-slate-800/60">
            <Info className="w-3.5 h-3.5 flex-shrink-0 text-slate-400" />
            <span>
              {isNonSkin
                ? 'Fungal diagnosis did not run because no human skin was detected. Capture only the affected skin patch in clear lighting.'
                : 'Skin exposure was detected, so it was not marked unrelated. Move the camera 10–15 cm closer to the specific skin region and retake.'}
            </span>
          </div>
        )}
      </div>

      {/* Probability Breakdown Disclosure (Only when diagnosis ran) */}
      {result.diagnosis_performed && probEntries.length > 0 && (
        <div className="border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden bg-slate-50 dark:bg-slate-950/40">
          <button
            type="button"
            onClick={() => setShowProbabilities(!showProbabilities)}
            className="w-full p-4 flex items-center justify-between text-left hover:bg-slate-100 dark:hover:bg-slate-800/40 transition-colors"
          >
            <div className="flex items-center space-x-2">
              <Sparkles className="w-4 h-4 text-teal-600 dark:text-teal-400" />
              <span className="text-sm font-semibold text-slate-900 dark:text-white">
                {isInfected ? 'Probable Fungal Disease Breakdown' : 'Full Probability Vector Breakdown'}
              </span>
              <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                ({probEntries.length} Candidate Classes)
              </span>
            </div>
            <div className="flex items-center space-x-1.5 text-xs text-teal-600 dark:text-teal-400 font-medium">
              <span>{showProbabilities ? 'Hide Distribution' : 'Show Distribution'}</span>
              {showProbabilities ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </div>
          </button>

          {showProbabilities && (
            <div className="p-5 border-t border-slate-200 dark:border-slate-800/80 space-y-3 bg-white dark:bg-slate-950/80">
              {probEntries.map(([className, prob]) => {
                const percentage = (prob * 100).toFixed(2);
                const isSelected = isHealthy
                  ? className.includes('Healthy')
                  : className === result.infection_subtype;

                return (
                  <div key={className} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span
                        className={`font-medium ${
                          isSelected
                            ? 'text-teal-600 dark:text-teal-300 font-bold'
                            : 'text-slate-700 dark:text-slate-300'
                        }`}
                      >
                        {className}
                        {isSelected && (
                          <span className="ml-1 text-[11px] text-teal-600 dark:text-teal-400 font-mono">
                            (Top-1 Pred)
                          </span>
                        )}
                      </span>
                      <span className="font-mono text-slate-700 dark:text-slate-300 font-semibold">
                        {percentage}%
                      </span>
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
      )}

      {/* Structured Clinical Cure Plan (When Fungal Infection Detected) */}
      {isInfected && curePlan && (
        <div className="border border-teal-200 dark:border-teal-800/70 rounded-xl overflow-hidden bg-teal-50/40 dark:bg-slate-950/60">
          <button
            type="button"
            onClick={() => setShowCurePlan(!showCurePlan)}
            className="w-full p-4 flex items-center justify-between text-left hover:bg-teal-50 dark:hover:bg-slate-800/40 transition-colors"
          >
            <div className="flex items-center space-x-2">
              <HeartPulse className="w-4 h-4 text-teal-600 dark:text-teal-400" />
              <span className="text-sm font-bold text-slate-900 dark:text-white">
                Recommended Cure &amp; Care Plan
              </span>
              <span className="text-[11px] px-2 py-0.5 rounded-full bg-teal-100 dark:bg-teal-950 text-teal-800 dark:text-teal-300 border border-teal-200 dark:border-teal-800 font-mono">
                {curePlan.condition_name.split('(')[0].trim()}
              </span>
            </div>
            <div className="flex items-center space-x-1.5 text-xs text-teal-600 dark:text-teal-400 font-medium">
              <span>{showCurePlan ? 'Hide Plan' : 'Show Plan'}</span>
              {showCurePlan ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </div>
          </button>

          {showCurePlan && (
            <div className="p-5 border-t border-teal-200/70 dark:border-slate-800 space-y-5 bg-white dark:bg-slate-950/80 text-xs">
              <p className="text-slate-700 dark:text-slate-300 leading-relaxed">{curePlan.summary}</p>

              {/* Expected Duration */}
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-start gap-2.5">
                <CalendarClock className="w-4 h-4 text-teal-600 dark:text-teal-400 flex-shrink-0 mt-0.5" />
                <div>
                  <span className="font-bold text-slate-800 dark:text-slate-200 uppercase tracking-wider text-[11px] block">
                    Total Expected Duration
                  </span>
                  <span className="text-slate-700 dark:text-slate-300">{curePlan.total_duration}</span>
                </div>
              </div>

              {/* Ordered Treatment Sequence */}
              <div className="space-y-2.5">
                <div className="flex items-center gap-1.5 font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider text-[11px]">
                  <ListOrdered className="w-4 h-4 text-teal-600 dark:text-teal-400" />
                  <span>Step-by-Step Treatment Sequence</span>
                </div>
                <div className="space-y-2">
                  {curePlan.treatment_sequence.map((step) => (
                    <div
                      key={step.step_number}
                      className="p-3 rounded-lg bg-slate-50 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 flex items-start gap-3"
                    >
                      <span className="w-6 h-6 rounded-full bg-teal-600 text-white font-mono font-bold text-[11px] flex items-center justify-center flex-shrink-0">
                        {step.step_number}
                      </span>
                      <div className="flex-1 space-y-0.5">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-bold text-slate-900 dark:text-white">{step.phase}</span>
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                            {step.duration}
                          </span>
                        </div>
                        <p className="text-slate-600 dark:text-slate-300 leading-relaxed">{step.action}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Topical Ointments */}
              <div className="space-y-2">
                <div className="flex items-center gap-1.5 font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider text-[11px]">
                  <Droplets className="w-4 h-4 text-teal-600 dark:text-teal-400" />
                  <span>Topical Antifungal Ointments &amp; Washes</span>
                </div>
                <ul className="space-y-1.5 list-disc list-inside text-slate-700 dark:text-slate-300">
                  {curePlan.topical_ointments.map((item) => (
                    <li key={item} className="leading-relaxed">
                      {item}
                    </li>
                  ))}
                </ul>
              </div>

              {/* Oral Pills */}
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider text-[11px]">
                    <Pill className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                    <span>Oral Antifungal Pills</span>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
                    Physician Prescription Required
                  </span>
                </div>
                <ul className="space-y-1.5 list-disc list-inside text-slate-700 dark:text-slate-300">
                  {curePlan.oral_pills.map((item) => (
                    <li key={item} className="leading-relaxed">
                      {item}
                    </li>
                  ))}
                </ul>
              </div>

              {/* Home Remedies & Hygiene */}
              <div className="space-y-2">
                <div className="flex items-center gap-1.5 font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider text-[11px]">
                  <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                  <span>Supportive Remedies &amp; Hygiene Containment</span>
                </div>
                <ul className="space-y-1.5 list-disc list-inside text-slate-700 dark:text-slate-300">
                  {curePlan.home_remedies_and_hygiene.map((item) => (
                    <li key={item} className="leading-relaxed">
                      {item}
                    </li>
                  ))}
                </ul>
              </div>

              {/* Safety Disclaimer */}
              <div className="p-3 rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-amber-900 dark:text-amber-200 flex items-start gap-2 text-[11px] leading-relaxed">
                <Info className="w-4 h-4 flex-shrink-0 text-amber-600 dark:text-amber-400 mt-0.5" />
                <span>{curePlan.medical_disclaimer}</span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Hardware Execution & Performance Telemetry Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-200 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400">
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-1.5 font-mono">
            <Clock className="w-3.5 h-3.5 text-teal-600 dark:text-teal-400" />
            <span>Forward Pass:</span>
            <span className="text-slate-900 dark:text-white font-semibold">
              {result.execution_metadata.latency_ms} ms
            </span>
          </div>

          <div className="flex items-center space-x-1.5 font-mono">
            <Cpu className="w-3.5 h-3.5 text-teal-600 dark:text-teal-400" />
            <span>Compute Device:</span>
            <span className="text-slate-900 dark:text-white font-semibold">
              {result.execution_metadata.device}
            </span>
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
