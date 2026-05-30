'use client';

import { useCallback, useEffect, useState } from 'react';
import { patientsAPI, reportsAPI, scannerAPI } from '@/lib/api';
import { validateUploadFile } from '@/lib/media';
import { useTranslation } from '@/lib/i18n';
import type { Document, Patient } from '@/lib/types';

type ReviewDraft = {
  doctor_name: string;
  doctor_registration: string;
  doctor_notes: string;
};

const MEDIA_KIND_OPTIONS = [
  'document',
  'prescription',
  'lab_report',
  'xray',
  'ultrasound',
  'general_image',
  'video',
] as const;

function parseAnalysis(media: Document): Record<string, unknown> {
  try {
    return media.ai_analysis ? JSON.parse(media.ai_analysis) : {};
  } catch {
    return {};
  }
}

function reviewBadgeClass(reviewStatus: string | null | undefined) {
  if (reviewStatus === 'reviewed') return 'bg-emerald-100 text-emerald-700';
  if (reviewStatus === 'pending_review') return 'bg-amber-100 text-amber-700';
  return 'bg-slate-100 text-slate-700';
}

export default function PatientMediaVault({ patient }: { patient: Patient }) {
  const { t } = useTranslation();
  const [mediaItems, setMediaItems] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [selectedKind, setSelectedKind] = useState<(typeof MEDIA_KIND_OPTIONS)[number]>('document');
  const [workerNote, setWorkerNote] = useState('');
  const [status, setStatus] = useState<{ type: 'error' | 'success'; message: string } | null>(null);
  const [reviewDrafts, setReviewDrafts] = useState<Record<number, ReviewDraft>>({});
  const [busyMediaId, setBusyMediaId] = useState<number | null>(null);

  const loadMedia = useCallback(async () => {
    try {
      setLoading(true);
      const data = await patientsAPI.listMedia(patient.id);
      setMediaItems(data);
      setReviewDrafts((prev) => {
        const next = { ...prev };
        data.forEach((item) => {
          next[item.id] = next[item.id] || {
            doctor_name: item.doctor_name || '',
            doctor_registration: item.doctor_registration || '',
            doctor_notes: item.doctor_notes || '',
          };
        });
        return next;
      });
    } catch (error) {
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : t('patients.media_upload_failed'),
      });
    } finally {
      setLoading(false);
    }
  }, [patient.id, t]);

  useEffect(() => {
    void loadMedia();
  }, [loadMedia]);

  function mediaKindLabel(kind: string | null | undefined) {
    const normalized = kind || 'document';
    const label = t(`patients.media_kind_${normalized}`);
    return label === `patients.media_kind_${normalized}` ? normalized.replace(/_/g, ' ') : label;
  }

  function updateReviewDraft(mediaId: number, field: keyof ReviewDraft, value: string) {
    setReviewDrafts((prev) => ({
      ...prev,
      [mediaId]: {
        doctor_name: prev[mediaId]?.doctor_name || '',
        doctor_registration: prev[mediaId]?.doctor_registration || '',
        doctor_notes: prev[mediaId]?.doctor_notes || '',
        [field]: value,
      },
    }));
  }

  async function handleUpload(file: File) {
    const validationError = validateUploadFile(file, ['image/', 'application/pdf', 'video/']);
    if (validationError) {
      setStatus({ type: 'error', message: validationError });
      return;
    }

    try {
      setUploading(true);
      await patientsAPI.uploadMedia(patient.id, file, {
        media_kind: selectedKind,
        source_type: 'upload',
        worker_note: workerNote,
      });
      setWorkerNote('');
      setStatus({ type: 'success', message: t('patients.media_saved') });
      await loadMedia();
    } catch (error) {
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : t('patients.media_upload_failed'),
      });
    } finally {
      setUploading(false);
    }
  }

  async function handleDownload(media: Document) {
    try {
      setBusyMediaId(media.id);
      const blob = await scannerAPI.downloadDocument(media.id);
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = objectUrl;
      link.download = media.filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(objectUrl);
    } catch (error) {
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : t('patients.media_download'),
      });
    } finally {
      setBusyMediaId(null);
    }
  }

  async function handleDelete(media: Document) {
    if (!window.confirm(t('patients.media_delete_confirm'))) return;
    try {
      setBusyMediaId(media.id);
      await scannerAPI.deleteDocument(media.id);
      setStatus({ type: 'success', message: t('patients.media_delete') });
      await loadMedia();
    } catch (error) {
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : t('patients.media_upload_failed'),
      });
    } finally {
      setBusyMediaId(null);
    }
  }

  async function handleReview(media: Document) {
    const draft = reviewDrafts[media.id];
    if (!draft?.doctor_name || !draft?.doctor_registration) {
      setStatus({ type: 'error', message: t('patients.media_review_failed') });
      return;
    }

    try {
      setBusyMediaId(media.id);
      await patientsAPI.reviewMedia(media.id, draft.doctor_name, draft.doctor_registration, draft.doctor_notes);
      setStatus({ type: 'success', message: t('patients.media_reviewed') });
      await loadMedia();
    } catch (error) {
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : t('patients.media_review_failed'),
      });
    } finally {
      setBusyMediaId(null);
    }
  }

  async function handleAddToReport(media: Document) {
    const analysis = parseAnalysis(media);
    const summary = typeof analysis.summary === 'string' ? analysis.summary : 'No AI summary available.';
    const disclaimer = typeof analysis.disclaimer === 'string'
      ? analysis.disclaimer
      : 'AI-assisted screening only. Not a final medical diagnosis.';
    const lines = [
      `Patient: ${patient.name} (${patient.type})`,
      `Media: ${media.filename}`,
      `Kind: ${mediaKindLabel(media.media_kind)}`,
      `Review status: ${media.review_status || 'not_required'}`,
      `Created: ${new Date(media.created_at).toLocaleString('en-IN')}`,
      '',
      'AI Summary:',
      summary,
      '',
      'Extracted Text:',
      media.extracted_text || 'No extracted text available.',
      '',
      'Doctor Review:',
      media.doctor_name ? `${media.doctor_name} (${media.doctor_registration || 'registration pending'})` : 'Pending',
      media.doctor_notes || 'No doctor notes added yet.',
      '',
      'Disclaimer:',
      disclaimer,
    ];

    try {
      setBusyMediaId(media.id);
      await reportsAPI.createReport({
        report_type: 'patient_media',
        title: `Patient Media Report - ${patient.name} - ${media.filename}`,
        content: lines.join('\n'),
        children_count: patient.type === 'child' ? 1 : 0,
        mothers_count: patient.type === 'mother' ? 1 : 0,
        visits_count: 0,
        worker_name: 'Patient Media Vault',
        report_date: new Date().toISOString().slice(0, 10),
      });
      setStatus({ type: 'success', message: t('patients.media_report_created') });
    } catch (error) {
      setStatus({
        type: 'error',
        message: error instanceof Error ? error.message : t('patients.media_report_failed'),
      });
    } finally {
      setBusyMediaId(null);
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h4 className="text-sm font-bold text-slate-900">{t('patients.media_section_title')}</h4>
          <p className="text-xs text-slate-600 mt-1">{t('patients.media_section_desc')}</p>
        </div>
        <span className="rounded-full bg-amber-100 px-3 py-1 text-[11px] font-semibold text-amber-700">
          {t('patients.media_review_required')}
        </span>
      </div>

      {status && (
        <div className={`rounded-lg px-3 py-2 text-xs font-medium ${status.type === 'error' ? 'bg-red-50 text-red-700 border border-red-200' : 'bg-emerald-50 text-emerald-700 border border-emerald-200'}`}>
          {status.message}
        </div>
      )}

      <div className="grid gap-3 md:grid-cols-[180px_1fr_auto]">
        <select
          value={selectedKind}
          onChange={(event) => setSelectedKind(event.target.value as (typeof MEDIA_KIND_OPTIONS)[number])}
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
        >
          {MEDIA_KIND_OPTIONS.map((kind) => (
            <option key={kind} value={kind}>{mediaKindLabel(kind)}</option>
          ))}
        </select>

        <input
          type="text"
          value={workerNote}
          onChange={(event) => setWorkerNote(event.target.value)}
          placeholder={t('patients.media_helper')}
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
        />

        <label className={`inline-flex cursor-pointer items-center justify-center rounded-lg px-4 py-2 text-sm font-medium text-white ${uploading ? 'bg-slate-400' : 'bg-slate-900 hover:bg-slate-800'}`}>
          {uploading ? '...' : t('patients.upload_media')}
          <input
            type="file"
            accept="image/*,application/pdf,video/*"
            className="hidden"
            disabled={uploading}
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) {
                void handleUpload(file);
              }
              event.target.value = '';
            }}
          />
        </label>
      </div>

      <p className="text-xs text-slate-500">{t('patients.media_screening_hint')}</p>

      {loading ? (
        <div className="flex justify-center py-4">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-slate-400 border-t-transparent" />
        </div>
      ) : mediaItems.length === 0 ? (
        <div className="rounded-lg border border-dashed border-slate-300 bg-white px-4 py-6 text-center text-sm text-slate-500">
          {t('patients.media_none')}
        </div>
      ) : (
        <div className="space-y-3">
          {mediaItems.map((media) => {
            const analysis = parseAnalysis(media);
            const summary = typeof analysis.summary === 'string' ? analysis.summary : '';
            const disclaimer = typeof analysis.disclaimer === 'string' ? analysis.disclaimer : '';
            const reviewDraft = reviewDrafts[media.id] || { doctor_name: '', doctor_registration: '', doctor_notes: '' };
            const isPendingReview = media.review_status === 'pending_review';

            return (
              <div key={media.id} className="rounded-xl border border-slate-200 bg-white p-4 space-y-3">
                <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-slate-900">{media.filename}</span>
                      <span className="rounded-full bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-blue-700">{mediaKindLabel(media.media_kind)}</span>
                      <span className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${reviewBadgeClass(media.review_status)}`}>
                        {media.review_status === 'reviewed' ? t('patients.media_reviewed') : isPendingReview ? t('patients.media_review_pending') : t('patients.media_ready')}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-500">{new Date(media.created_at).toLocaleString('en-IN')}</p>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => void handleDownload(media)}
                      disabled={busyMediaId === media.id}
                      className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                    >
                      {t('patients.media_download')}
                    </button>
                    <button
                      onClick={() => void handleAddToReport(media)}
                      disabled={busyMediaId === media.id}
                      className="rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-700 disabled:opacity-50"
                    >
                      {t('patients.media_add_report')}
                    </button>
                    <button
                      onClick={() => void handleDelete(media)}
                      disabled={busyMediaId === media.id}
                      className="rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50 disabled:opacity-50"
                    >
                      {t('patients.media_delete')}
                    </button>
                  </div>
                </div>

                {summary && <p className="text-sm text-slate-700">{summary}</p>}
                {media.extracted_text && (
                  <div className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    <div className="font-semibold text-slate-700 mb-1">Extracted Text</div>
                    <p className="line-clamp-4 whitespace-pre-wrap">{media.extracted_text}</p>
                  </div>
                )}
                {disclaimer && (
                  <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                    {disclaimer}
                  </div>
                )}

                {(isPendingReview || media.review_status === 'reviewed') && (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-3">
                    <div className="grid gap-3 md:grid-cols-2">
                      <input
                        type="text"
                        value={reviewDraft.doctor_name}
                        onChange={(event) => updateReviewDraft(media.id, 'doctor_name', event.target.value)}
                        placeholder={t('patients.media_doctor_name')}
                        className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                      />
                      <input
                        type="text"
                        value={reviewDraft.doctor_registration}
                        onChange={(event) => updateReviewDraft(media.id, 'doctor_registration', event.target.value)}
                        placeholder={t('patients.media_doctor_registration')}
                        className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                      />
                    </div>
                    <textarea
                      value={reviewDraft.doctor_notes}
                      onChange={(event) => updateReviewDraft(media.id, 'doctor_notes', event.target.value)}
                      placeholder={t('patients.media_doctor_notes')}
                      rows={3}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                    />
                    {isPendingReview && (
                      <button
                        onClick={() => void handleReview(media)}
                        disabled={busyMediaId === media.id}
                        className="rounded-lg bg-emerald-600 px-3 py-2 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                      >
                        {t('patients.media_mark_reviewed')}
                      </button>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}