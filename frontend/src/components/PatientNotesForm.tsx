import React from 'react';
import { ClipboardList } from 'lucide-react';
import { PatientNotes } from '../types';

export const EMPTY_PATIENT_NOTES: PatientNotes = {
  pregnant_or_breastfeeding: false,
  liver_disease: false,
  diabetes: false,
  child_under_12: false,
  other_medication: false,
};

const OPTIONS: { key: keyof PatientNotes; label: string }[] = [
  { key: 'pregnant_or_breastfeeding', label: 'Pregnant or breastfeeding' },
  { key: 'liver_disease', label: 'Liver disease' },
  { key: 'diabetes', label: 'Diabetes' },
  { key: 'child_under_12', label: 'Child under 12' },
  { key: 'other_medication', label: 'Takes other regular medication' },
];

interface PatientNotesFormProps {
  value: PatientNotes;
  onChange: (next: PatientNotes) => void;
  disabled?: boolean;
}

/** Optional patient context. It only highlights existing cure-plan warnings. */
export const PatientNotesForm: React.FC<PatientNotesFormProps> = ({ value, onChange, disabled }) => (
  <fieldset
    disabled={disabled}
    className="mt-4 w-full bg-surface border border-hairline rounded-md p-4 space-y-2.5 disabled:opacity-60"
  >
    <legend className="px-1 flex items-center gap-1.5 text-[11px] font-mono uppercase tracking-[0.08em] text-ink-secondary font-semibold">
      <ClipboardList className="w-3.5 h-3.5" />
      Patient Notes (optional)
    </legend>
    <p className="text-[11px] text-ink-muted leading-relaxed">
      Tick anything that applies. Matching warnings in the cure plan will be highlighted; nothing
      else changes.
    </p>
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1.5">
      {OPTIONS.map(({ key, label }) => (
        <label key={key} className="flex items-center gap-2 text-xs text-ink-primary cursor-pointer">
          <input
            type="checkbox"
            checked={value[key]}
            onChange={(e) => onChange({ ...value, [key]: e.target.checked })}
            className="accent-[var(--accent-primary)] w-3.5 h-3.5"
          />
          {label}
        </label>
      ))}
    </div>
  </fieldset>
);
