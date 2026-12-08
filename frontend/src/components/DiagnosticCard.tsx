import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CameraOff,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Info,
  ScanSearch,
  ShieldCheck,
} from 'lucide-react';
import { DiagnosticResultDTO } from '../types';
import { sanitizeSummaryHtml } from '../utils/safeHtml';

interface DiagnosticCardProps {
  result: DiagnosticResultDTO;
}

type DossierTab = 'diagnosis' | 'cure-plan';

export const DiagnosticCard: React.FC<DiagnosticCardProps> = ({ result }) => {
  const [activeTab, setActiveTab] = useState<DossierTab>('diagnosis');
  const [showHealthyProbs, setShowHealthyProbs] = useState(false);

  useEffect(() => {
    setActiveTab('diagnosis');
    setShowHealthyProbs(false);
  }, [result.diagnosis_id]);

  const isHealthy = result.verdict === 'HEALTHY';
  const isInfected = result.verdict === 'INFECTED';
  const isNonSkin = result.verdict === 'NON_SKIN';
  const isNeedsCloseup = result.verdict === 'NEEDS_CLOSEUP';

  const { skin_analysis: skinAnalysis, cure_plan: curePlan } = result;
  const probEntries = Object.entries(result.probability_breakdown).sort(([, a], [, b]) => b - a);
  const coverageNum = Math.min(100, Math.max(0, parseFloat(skinAnalysis.skin_coverage_percentage) || 0));

  const statusStyles = isNonSkin
    ? {
        bg: 'var(--status-nonskin-bg)',
        border: 'var(--status-nonskin-border)',
        ink: 'var(--status-nonskin-ink)',
      }
    : isNeedsCloseup
      ? {
          bg: 'var(--status-closeup-bg)',
          border: 'var(--status-closeup-border)',
          ink: 'var(--status-closeup-ink)',
        }
      : isHealthy
        ? {
            bg: 'var(--status-healthy-bg)',
            border: 'var(--status-healthy-border)',
            ink: 'var(--status-healthy-ink)',
          }
        : {
            bg: 'var(--status-infected-bg)',
            border: 'var(--status-infected-border)',
            ink: 'var(--status-infected-ink)',
          };

  return (
    <section
      aria-label="Clinical Diagnostic Dossier"
      className="w-full bg-surface border border-hairline rounded-md overflow-hidden transition-colors"
    >
      {/* Dossier Header */}
      <div className="px-4 py-2.5 border-b border-hairline flex items-center justify-between gap-2 bg-surface">
        <span className="text-[11px] font-mono uppercase tracking-[0.08em] text-ink-secondary font-semibold">
          02 // Stage 1 Optical Quality Gate &amp; Clinical Dossier
        </span>
        <span className="text-[11px] font-mono uppercase tracking-wider text-ink-muted tabular-nums">
          {result.diagnosis_performed ? 'Stage 2: Executed' : 'Stage 2: Halted'}
        </span>
      </div>

      {/* Stage 1 Optical Quality Gate 3-Cell Bar */}
      <div className="grid grid-cols-3 divide-x divide-hairline border-b border-hairline bg-subtle/50 text-xs tabular-nums">
        <div className="px-3.5 py-2.5">
          <span className="block text-[10px] font-mono uppercase tracking-wider text-ink-muted">
            Skin Presence
          </span>
          <div className="mt-0.5 flex items-center gap-1.5 font-semibold text-ink-primary">
            <span
              className={`w-2 h-2 rounded-full flex-shrink-0 ${
                skinAnalysis.skin_detected ? 'bg-emerald-500' : 'bg-amber-500'
              }`}
            />
            <span>{skinAnalysis.skin_detected ? 'Detected' : 'Not Detected'}</span>
          </div>
        </div>

        <div className="px-3.5 py-2.5">
          <span className="block text-[10px] font-mono uppercase tracking-wider text-ink-muted">
            Framing Detail
          </span>
          <span className="mt-0.5 block font-semibold font-mono text-ink-primary">
            {skinAnalysis.detail_level === 'CLOSE_UP_DETAILED'
              ? `Close-Up (${skinAnalysis.closeness_percentage})`
              : skinAnalysis.detail_level === 'LOW_DETAIL'
                ? `Low Detail (${skinAnalysis.closeness_percentage})`
                : 'Non-Skin (0.0%)'}
          </span>
        </div>

        <div className="px-3.5 py-2.5">
          <span className="block text-[10px] font-mono uppercase tracking-wider text-ink-muted">
            Dermal Coverage
          </span>
          <div className="mt-0.5 flex items-center gap-2">
            <span className="font-semibold font-mono text-ink-primary">
              {skinAnalysis.skin_coverage_percentage}
            </span>
            <div className="hidden sm:block flex-1 h-1.5 bg-subtle rounded-sm overflow-hidden border border-hairline">
              <div
                className="h-full bg-accent-primary transition-all duration-300"
                style={{ width: `${coverageNum}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Stage 2 Verdict or Gate Alert Banner (3px Left Accent Border) */}
      <div className="p-4 space-y-4">
        <div
          className="rounded border p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
          style={{
            backgroundColor: statusStyles.bg,
            borderColor: 'var(--border-hairline)',
            borderLeftWidth: '4px',
            borderLeftColor: statusStyles.border,
          }}
        >
          <div className="flex items-start gap-3 min-w-0">
            <div className="mt-0.5 flex-shrink-0" style={{ color: statusStyles.ink }}>
              {isNonSkin ? (
                <CameraOff className="w-5 h-5" />
              ) : isNeedsCloseup ? (
                <ScanSearch className="w-5 h-5" />
              ) : isHealthy ? (
                <ShieldCheck className="w-5 h-5" />
              ) : (
                <AlertTriangle className="w-5 h-5" />
              )}
            </div>

            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className="text-[10px] font-mono font-bold uppercase tracking-[0.08em]"
                  style={{ color: statusStyles.ink }}
                >
                  {isNonSkin
                    ? 'Screening Halted — Non-Skin Upload'
                    : isNeedsCloseup
                      ? 'Framing Warning — Close-Up Required'
                      : `Stage 2 Diagnostic Verdict // ${result.verdict}`}
                </span>
                {result.diagnosis_performed && result.is_uncertain && (
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded border border-hairline bg-surface text-ink-primary">
                    Corroboration Advised
                  </span>
                )}
              </div>

              <h3 className="text-lg sm:text-xl font-bold text-ink-primary tracking-tight mt-0.5">
                {isNonSkin
                  ? 'Please Upload a Pic of Your Skin'
                  : isNeedsCloseup
                    ? 'Send a More Detailed Close-Up Photo'
                    : isHealthy
                      ? 'Healthy Skin Tissue (Normal Control)'
                      : `INFECTED — ${result.infection_subtype}`}
              </h3>
            </div>
          </div>

          {/* Large Tabular Confidence / Detail Readout */}
          <div className="sm:text-right flex-shrink-0 pl-8 sm:pl-0">
            <span className="block text-[10px] font-mono uppercase tracking-wider text-ink-secondary">
              {result.diagnosis_performed ? 'Confidence' : 'Detail Score'}
            </span>
            <span
              className="text-2xl sm:text-3xl font-bold font-mono tabular-nums tracking-tight"
              style={{ color: statusStyles.ink }}
            >
              {result.diagnosis_performed ? result.confidence_percentage : skinAnalysis.closeness_percentage}
            </span>
          </div>
        </div>

        {/* Halted States: NON_SKIN or NEEDS_CLOSEUP */}
        {!result.diagnosis_performed ? (
          <div className="space-y-3">
            <div className="p-3.5 rounded border border-hairline bg-subtle/40 text-xs sm:text-sm text-ink-primary leading-relaxed">
              {result.clinical_summary}
            </div>

            <div className="p-3.5 rounded border border-hairline bg-surface space-y-2">
              <span className="block text-[10px] font-mono uppercase tracking-[0.08em] text-ink-secondary font-semibold">
                {isNonSkin ? 'Required Specimen Input' : '3-Step Close-Up Framing Checklist'}
              </span>
              <ol className="space-y-1.5 text-xs text-ink-secondary list-decimal list-inside">
                {isNonSkin ? (
                  <>
                    <li>Upload a direct photograph of human skin (no diagrams, screenshots, objects, or animals).</li>
                    <li>Hold the camera 10–15 cm away from the skin patch so dermal texture is visible.</li>
                    <li>Use diffuse natural or indoor lighting without heavy flash glare.</li>
                  </>
                ) : (
                  <>
                    <li>Move the camera 10–15 cm closer to the target skin region.</li>
                    <li>Fill at least 70% of the frame with the skin area and minimize room background.</li>
                    <li>Tap on the skin margin to lock camera focus before capturing.</li>
                  </>
                )}
              </ol>
            </div>
          </div>
        ) : (
          /* Completed Diagnosis Dossier Tabs (HEALTHY or INFECTED) */
          <div className="space-y-4">
            {/* Dossier Tab Strip */}
            <div className="border-b border-hairline flex items-center gap-6">
              <button
                type="button"
                onClick={() => setActiveTab('diagnosis')}
                className={`pb-2.5 text-xs sm:text-sm font-semibold border-b-2 transition-colors ${
                  activeTab === 'diagnosis'
                    ? 'border-accent-primary text-ink-primary'
                    : 'border-transparent text-ink-secondary hover:text-ink-primary'
                }`}
              >
                Diagnosis &amp; Probabilities
              </button>

              {isInfected && curePlan && (
                <button
                  type="button"
                  onClick={() => setActiveTab('cure-plan')}
                  className={`pb-2.5 text-xs sm:text-sm font-semibold border-b-2 transition-colors flex items-center gap-2 ${
                    activeTab === 'cure-plan'
                      ? 'border-accent-primary text-ink-primary'
                      : 'border-transparent text-ink-secondary hover:text-ink-primary'
                  }`}
                >
                  <span>Recommended Cure Plan</span>
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-accent-tint text-accent-ink border border-hairline">
                    {curePlan.treatment_sequence.length} Steps
                  </span>
                </button>
              )}
            </div>

            {/* Tab A: Diagnosis & Probabilities */}
            {activeTab === 'diagnosis' && (
              <div className="space-y-4">
                <div className="space-y-2">
                  <p className="text-xs sm:text-sm text-ink-primary leading-relaxed">
                    {result.clinical_summary}
                  </p>
                  <div className="flex items-start gap-2 text-[11px] text-ink-secondary pt-1">
                    <Info className="w-3.5 h-3.5 flex-shrink-0 mt-0.5 text-ink-muted" />
                    <span>
                      Laboratory confirmation via 10–20% Potassium Hydroxide (KOH) microscopy or fungal culture is recommended prior to systemic therapy.
                    </span>
                  </div>
                </div>

                {/* Probability Vector */}
                {probEntries.length > 0 && (
                  <div className="border border-hairline rounded bg-subtle/30 p-3.5 space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-mono uppercase tracking-[0.08em] text-ink-secondary font-semibold">
                        Differential Probability Vector ({probEntries.length} Classes)
                      </span>

                      {isHealthy && (
                        <button
                          type="button"
                          onClick={() => setShowHealthyProbs(!showHealthyProbs)}
                          className="text-[11px] font-mono text-accent-ink hover:underline flex items-center gap-1"
                        >
                          <span>{showHealthyProbs ? 'Collapse' : 'Expand Vector'}</span>
                          {showHealthyProbs ? (
                            <ChevronUp className="w-3.5 h-3.5" />
                          ) : (
                            <ChevronDown className="w-3.5 h-3.5" />
                          )}
                        </button>
                      )}
                    </div>

                    {(isInfected || showHealthyProbs) && (
                      <div className="space-y-2 pt-1">
                        {probEntries.map(([className, prob], idx) => {
                          const pct = (prob * 100).toFixed(2);
                          const isTop = isHealthy
                            ? className.includes('Healthy')
                            : className === result.infection_subtype;
                          const isHealthyRow = className.includes('Healthy');

                          const barColor = isTop
                            ? isHealthyRow
                              ? '#0E7C47'
                              : '#B91C1C'
                            : isHealthyRow
                              ? 'var(--accent-primary)'
                              : 'var(--text-muted)';

                          return (
                            <div
                              key={className}
                              className="grid grid-cols-12 items-center gap-2 text-xs tabular-nums"
                            >
                              <div className="col-span-6 sm:col-span-5 truncate">
                                <span className="font-mono text-ink-muted mr-1.5">{idx + 1}.</span>
                                <span
                                  className={
                                    isTop ? 'font-bold text-ink-primary' : 'text-ink-secondary'
                                  }
                                  title={className}
                                >
                                  {className}
                                </span>
                              </div>

                              <div className="col-span-4 sm:col-span-5">
                                <div className="w-full h-2 rounded-sm bg-subtle border border-hairline overflow-hidden">
                                  <div
                                    className="h-full transition-all duration-300"
                                    style={{ width: `${pct}%`, backgroundColor: barColor }}
                                  />
                                </div>
                              </div>

                              <div className="col-span-2 text-right font-mono font-semibold text-ink-primary">
                                {pct}%
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Tab B: Recommended Cure Plan */}
            {activeTab === 'cure-plan' && isInfected && curePlan && (
              <div className="space-y-4 text-xs">
                {/* Total Expected Duration Callout */}
                <div className="px-3.5 py-2.5 rounded border border-hairline bg-accent-tint flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono uppercase tracking-[0.08em] text-[10px] font-bold text-accent-ink">
                    Total Expected Duration
                  </span>
                  <span className="font-semibold text-ink-primary">{curePlan.total_duration}</span>
                </div>

                <p className="text-ink-secondary leading-relaxed">{curePlan.summary}</p>

                {/* Live patient-education summary (MedlinePlus Connect) */}
                {curePlan.source_summary && curePlan.source_url && (
                  <div className="p-3 rounded border border-hairline bg-surface space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-[10px] font-mono uppercase tracking-wider font-bold text-ink-primary">
                        About this condition{curePlan.source_title ? ` — ${curePlan.source_title}` : ''}
                      </span>
                      {curePlan.icd10_code && (
                        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-subtle border border-hairline text-ink-secondary">
                          ICD-10 {curePlan.icd10_code}
                        </span>
                      )}
                    </div>
                    <div
                      className="medline-summary text-ink-secondary leading-relaxed space-y-1.5 [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5"
                      dangerouslySetInnerHTML={{ __html: sanitizeSummaryHtml(curePlan.source_summary) }}
                    />
                    <p className="text-[10px] text-ink-muted">
                      Source:{' '}
                      <a
                        href={curePlan.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="underline hover:text-ink-primary"
                      >
                        {curePlan.source_name ?? 'MedlinePlus'}
                      </a>
                      {curePlan.retrieved_at && (
                        <> · retrieved {new Date(curePlan.retrieved_at).toLocaleDateString()}</>
                      )}
                      {' '}· patient education, not a prescription
                    </p>
                  </div>
                )}

                {/* 2-Column Medication Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <div className="p-3 rounded border border-hairline bg-surface space-y-2">
                    <span className="block text-[10px] font-mono uppercase tracking-wider font-bold text-ink-primary">
                      Topical Ointments — OTC / First-Line
                    </span>
                    <ul className="space-y-1.5 list-disc list-inside text-ink-secondary">
                      {curePlan.topical_ointments.map((item) => (
                        <li key={item} className="leading-relaxed">
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-3 rounded border border-hairline bg-surface space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <span className="text-[10px] font-mono uppercase tracking-wider font-bold text-ink-primary">
                        Oral Antifungal Pills
                      </span>
                      <span
                        className="text-[9px] font-mono uppercase px-1.5 py-0.5 rounded border font-semibold"
                        style={{
                          backgroundColor: 'var(--status-nonskin-bg)',
                          borderColor: 'var(--status-nonskin-border)',
                          color: 'var(--status-nonskin-ink)',
                        }}
                      >
                        Physician Rx Required
                      </span>
                    </div>
                    <ul className="space-y-1.5 list-disc list-inside text-ink-secondary">
                      {curePlan.oral_pills.map((item) => (
                        <li key={item} className="leading-relaxed">
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Ordered Treatment Sequence Rail */}
                <div className="space-y-2">
                  <span className="block text-[10px] font-mono uppercase tracking-[0.08em] font-bold text-ink-secondary">
                    Step-by-Step Treatment Sequence
                  </span>
                  <div className="relative pl-3 space-y-2.5 border-l border-hairline ml-2.5">
                    {curePlan.treatment_sequence.map((step) => (
                      <div key={step.step_number} className="relative pl-4">
                        <span className="absolute -left-[22px] top-0.5 w-5 h-5 rounded-full bg-accent-primary text-white font-mono text-[10px] font-bold flex items-center justify-center">
                          {step.step_number}
                        </span>
                        <div className="p-2.5 rounded border border-hairline bg-subtle/30 space-y-0.5">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-bold text-ink-primary">{step.phase}</span>
                            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-surface border border-hairline text-ink-secondary">
                              {step.duration}
                            </span>
                          </div>
                          <p className="text-ink-secondary leading-relaxed">{step.action}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Home Remedies & Hygiene Containment */}
                <div className="p-3 rounded border border-hairline bg-subtle/40 space-y-1.5">
                  <span className="block text-[10px] font-mono uppercase tracking-[0.08em] font-bold text-ink-primary">
                    Home Remedies &amp; Hygiene Containment
                  </span>
                  <ul className="space-y-1 list-disc list-inside text-ink-secondary">
                    {curePlan.home_remedies_and_hygiene.map((item) => (
                      <li key={item} className="leading-relaxed">
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Medical Disclaimer */}
                <p className="text-[11px] text-ink-muted leading-relaxed pt-1 border-t border-hairline">
                  <strong className="text-ink-secondary">Medical Disclaimer:</strong>{' '}
                  {curePlan.medical_disclaimer}
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Compact Single-Line Instrument Telemetry Footer */}
      <div className="px-4 py-2 border-t border-hairline bg-subtle/50 flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono text-ink-secondary tabular-nums">
        <div className="flex flex-wrap items-center gap-3">
          <span>
            Latency: <strong className="text-ink-primary">{result.execution_metadata.latency_ms} ms</strong>
          </span>
          <span className="text-ink-muted">|</span>
          <span>
            Device: <strong className="text-ink-primary">{result.execution_metadata.device}</strong>
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <CheckCircle2 className="w-3 h-3 text-emerald-500" />
          <span>{result.execution_metadata.model_version}</span>
        </div>
      </div>
    </section>
  );
};
