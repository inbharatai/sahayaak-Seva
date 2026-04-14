'use client';

import { useState, useEffect, useRef } from 'react';
import { scannerAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';
import { buildDocumentShareText, shareFiles, shareText, shareToWhatsApp } from '@/lib/share';
import { exportTextToPdf } from '@/lib/pdf';
import { validateUploadFile } from '@/lib/media';

import type { Document } from '@/lib/types';

type AIAnalysisValue = string | number | boolean | null | AIAnalysisValue[] | { [key: string]: AIAnalysisValue };

function parseAiAnalysis(value: string | null | undefined): AIAnalysisValue | null {
  if (!value) return null;
  try {
    return JSON.parse(value) as AIAnalysisValue;
  } catch {
    return value;
  }
}

function formatAiValue(value: AIAnalysisValue): string {
  if (value === null) return '—';
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return String(value);
  }
  return JSON.stringify(value, null, 2);
}

function AIAnalysisPanel({
  analysis,
  t,
  onFieldsEdited,
}: {
  analysis: AIAnalysisValue | null;
  t: (key: string) => string;
  onFieldsEdited?: (editedFields: Record<string, string>) => Promise<void> | void;
}) {
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);

  if (!analysis) return null;

  if (typeof analysis === 'string') {
    return (
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 space-y-2">
        <h3 className="text-sm font-semibold text-amber-900">{t('scanner.ai_analysis')}</h3>
        <pre className="text-sm whitespace-pre-wrap text-amber-900 font-sans">{analysis}</pre>
      </div>
    );
  }

  if (Array.isArray(analysis)) {
    return (
      <div className="bg-white border rounded-xl p-4 space-y-3">
        <h3 className="text-sm font-semibold text-gray-900">{t('scanner.ai_analysis')}</h3>
        <pre className="text-sm whitespace-pre-wrap text-gray-700 font-sans">{JSON.stringify(analysis, null, 2)}</pre>
      </div>
    );
  }

  const objectAnalysis = analysis as Record<string, AIAnalysisValue>;
  const documentType = formatAiValue(objectAnalysis.document_type ?? null);
  const confidence = formatAiValue(objectAnalysis.confidence ?? null);
  const action = objectAnalysis.action_for_worker;
  const flags = objectAnalysis.flags;
  const summary = objectAnalysis.summary;
  const rawText = objectAnalysis.readable_text ?? objectAnalysis.raw_text;
  const specialKeys = new Set([
    'document_type',
    'confidence',
    'action_for_worker',
    'flags',
    'summary',
    'readable_text',
    'raw_text',
  ]);
  const keyFields = Object.entries(objectAnalysis).filter(([key, value]) => !specialKeys.has(key) && value !== null && value !== '');

  const handleFieldChange = (key: string, val: string) => {
    setEdits((prev) => ({ ...prev, [key]: val }));
  };

  const getFieldValue = (key: string, original: AIAnalysisValue) =>
    key in edits ? edits[key] : formatAiValue(original);

  const hasEdits = Object.keys(edits).length > 0;

  const handleSaveEdits = async () => {
    setSaving(true);
    try {
      await onFieldsEdited?.(edits);
      setEditing(false);
      setEdits({});
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-3 rounded-xl border bg-white p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-seva-50 px-3 py-1 text-xs font-semibold text-seva-800">
            {t('scanner.ai_doc_type')}: {documentType}
          </span>
          <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800">
            {t('scanner.ai_confidence')}: {confidence}
          </span>
        </div>
        {keyFields.length > 0 && (
          <button
            onClick={() => setEditing(!editing)}
            className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${
              editing
                ? 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                : 'bg-seva-100 text-seva-700 hover:bg-seva-200'
            }`}
          >
            {editing ? t('scanner.done_editing') : t('scanner.edit_fields')}
          </button>
        )}
      </div>

      {summary && (
        <div className="rounded-lg bg-slate-50 p-3">
          <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-600">{t('scanner.ai_summary')}</h4>
          {editing ? (
            <textarea
              className="w-full text-sm text-slate-800 bg-white border rounded p-2 font-sans resize-y"
              rows={2}
              value={getFieldValue('summary', summary)}
              onChange={(e) => handleFieldChange('summary', e.target.value)}
            />
          ) : (
            <p className="text-sm text-slate-800">{getFieldValue('summary', summary)}</p>
          )}
        </div>
      )}

      {keyFields.length > 0 && (
        <div className="space-y-2">
          <h4 className="text-sm font-semibold text-gray-900">
            {t('scanner.ai_key_fields')}
            {hasEdits && <span className="ml-2 text-xs text-amber-600 font-normal">({t('scanner.edited')})</span>}
          </h4>
          <div className="grid gap-3 md:grid-cols-2">
            {keyFields.map(([key, value]) => (
              <div key={key} className={`rounded-lg border p-3 ${key in edits ? 'bg-amber-50 border-amber-200' : 'bg-gray-50'}`}>
                <div className="text-xs font-semibold uppercase tracking-wide text-gray-500">{key.replace(/_/g, ' ')}</div>
                {editing ? (
                  <textarea
                    className="mt-1 w-full text-sm text-gray-800 bg-white border rounded p-2 font-sans resize-y"
                    rows={Math.min(4, Math.max(1, formatAiValue(value).split('\n').length))}
                    value={getFieldValue(key, value)}
                    onChange={(e) => handleFieldChange(key, e.target.value)}
                  />
                ) : (
                  <pre className="mt-1 whitespace-pre-wrap text-sm text-gray-800 font-sans">{getFieldValue(key, value)}</pre>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {hasEdits && (
        <div className="flex items-center gap-2">
          <button
            onClick={handleSaveEdits}
            disabled={saving}
            className="px-4 py-2 bg-seva-600 text-white rounded-lg text-sm font-medium hover:bg-seva-700"
          >
            {saving ? t('common.saving') : t('scanner.save_corrections')}
          </button>
          <button
            onClick={() => { setEdits({}); setEditing(false); }}
            className="px-4 py-2 bg-gray-100 text-gray-600 rounded-lg text-sm font-medium hover:bg-gray-200"
          >
            {t('scanner.discard_edits')}
          </button>
        </div>
      )}

      {action && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3">
          <h4 className="mb-1 text-sm font-semibold text-emerald-900">{t('scanner.ai_action')}</h4>
          <p className="text-sm text-emerald-900">{formatAiValue(action)}</p>
        </div>
      )}

      {flags && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3">
          <h4 className="mb-1 text-sm font-semibold text-rose-900">{t('scanner.ai_flags')}</h4>
          <pre className="whitespace-pre-wrap text-sm text-rose-900 font-sans">{formatAiValue(flags)}</pre>
        </div>
      )}

      {rawText && (
        <div className="space-y-2">
          <h4 className="text-sm font-semibold text-gray-900">{t('scanner.ai_raw_text')}</h4>
          <pre className="rounded-lg bg-gray-50 p-3 whitespace-pre-wrap text-sm text-gray-700 font-sans">{formatAiValue(rawText)}</pre>
        </div>
      )}
    </div>
  );
}

export default function ScannerPage() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [selectedDoc, setSelectedDoc] = useState<Document | null>(null);
  const [aiAnalysis, setAiAnalysis] = useState<AIAnalysisValue | null>(null);
  const [aiAnalyzing, setAiAnalyzing] = useState(false);
  const [category, setCategory] = useState('general');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [cameraActive, setCameraActive] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const { t, locale } = useTranslation();
  const [aiAssistResult, setAiAssistResult] = useState('');
  const [aiAssistLoading, setAiAssistLoading] = useState(false);
  const [toast, setToast] = useState<{ type: 'error' | 'success'; message: string } | null>(null);

  const handleAiAssist = async (action: 'rewrite' | 'correct' | 'write') => {
    if (!selectedDoc?.extracted_text) return;
    setAiAssistLoading(true);
    try {
      const r = await scannerAPI.aiAssist(action, selectedDoc.extracted_text);
      setAiAssistResult(r.result);
    } catch { setAiAssistResult('AI assist failed.'); }
    setAiAssistLoading(false);
  };

  useEffect(() => { loadDocuments(); }, []);
  useEffect(() => () => stopCamera(), []);

  function openDocument(doc: Document | null) {
    setSelectedDoc(doc);
    setAiAnalysis(parseAiAnalysis(doc?.ai_analysis));
  }

  async function loadDocuments() {
    try {
      const data = await scannerAPI.listDocuments();
      setDocuments(data);
    } catch (e) { console.error('Failed to load documents:', e); }
    finally { setLoading(false); }
  }

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const validationError = validateUploadFile(file, ['image/', 'application/pdf']);
    if (validationError) {
      setToast({ type: 'error', message: validationError });
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }
    setScanning(true);
    try {
      const result = await scannerAPI.scan(file, category);
      openDocument(result);
      await loadDocuments();
    } catch (err: unknown) {
      setToast({ type: 'error', message: t('errors.scan_failed') + ': ' + (err instanceof Error ? err.message : t('errors.unknown_error')) });
    } finally {
      setScanning(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  }

  async function startCamera() {
    if (!navigator.mediaDevices?.getUserMedia) {
      setToast({ type: 'error', message: t('scanner.camera_denied') });
      return;
    }
    try {
      let stream: MediaStream;
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: 'environment' },
            width: { ideal: 1920 },
            height: { ideal: 1080 },
          },
        });
      } catch (e) {
        console.error('Preferred camera not available, using fallback:', e);
        stream = await navigator.mediaDevices.getUserMedia({ video: true });
      }
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
      }
      setCameraActive(true);
    } catch (e) {
      console.error('Camera access denied:', e);
      setToast({ type: 'error', message: t('scanner.camera_denied') });
    }
  }

  function capturePhoto() {
    if (!videoRef.current || !canvasRef.current) return;
    const canvas = canvasRef.current;
    const video = videoRef.current;
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0);

    canvas.toBlob(async (blob) => {
      if (!blob) return;
      const file = new File([blob], 'camera-scan.jpg', { type: 'image/jpeg' });
      stopCamera();
      setScanning(true);
      try {
        const result = await scannerAPI.scan(file, category);
        openDocument(result);
        await loadDocuments();
      } catch (err: unknown) {
        setToast({ type: 'error', message: `${t('scanner.scan_failed')}: ` + (err instanceof Error ? err.message : 'Unknown error') });
      } finally {
        setScanning(false);
      }
    }, 'image/jpeg', 0.9);
  }

  function stopCamera() {
    if (videoRef.current?.srcObject) {
      (videoRef.current.srcObject as MediaStream).getTracks().forEach(t => t.stop());
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  }

  async function deleteDocument(id: number) {
    if (!confirm(t('scanner.delete_confirm'))) return;
    try {
      await scannerAPI.deleteDocument(id);
      if (selectedDoc?.id === id) {
        setSelectedDoc(null);
        setAiAnalysis(null);
      }
      await loadDocuments();
    } catch (e) { console.error('Failed to delete document:', e); }
  }

  async function handleReanalyzeDocument() {
    if (!selectedDoc) return;
    setAiAnalyzing(true);
    try {
      const result = await scannerAPI.analyzeDocument(selectedDoc.id);
      openDocument(result);
      setDocuments((current) => current.map((doc) => (doc.id === result.id ? result : doc)));
    } catch (err: unknown) {
      setToast({ type: 'error', message: `${t('scanner.scan_failed')}: ${err instanceof Error ? err.message : 'Unknown error'}` });
    } finally {
      setAiAnalyzing(false);
    }
  }

  async function handleShareDocument(doc: Document) {
    let result = 'unsupported';
    const shareTextPayload = buildDocumentShareText(doc.filename, doc.extracted_text || '', doc.category);

    try {
      const blob = await scannerAPI.downloadDocument(doc.id);
      const file = new File([blob], doc.filename, { type: doc.file_type || blob.type || 'application/octet-stream' });
      result = await shareFiles(doc.filename, shareTextPayload, [file]);
    } catch (e) {
      console.error('Share file download failed, falling back to text:', e);
      result = await shareText(doc.filename, shareTextPayload);
    }

    if (result === 'copied') {
      setToast({ type: 'success', message: t('scanner.text_copied') });
    }
  }

  async function handleWhatsAppDocument(doc: Document) {
    const shareTextPayload = buildDocumentShareText(doc.filename, doc.extracted_text || '', doc.category);

    try {
      const blob = await scannerAPI.downloadDocument(doc.id);
      const file = new File([blob], doc.filename, { type: doc.file_type || blob.type || 'application/octet-stream' });
      await shareToWhatsApp(doc.filename, shareTextPayload, [file]);
    } catch (e) {
      console.error('WhatsApp file share failed, falling back to text:', e);
      await shareToWhatsApp(doc.filename, shareTextPayload);
    }
  }

  async function exportDocumentPdf(doc: Document) {
    await exportTextToPdf(doc.filename, doc.filename, [
      { heading: 'Category', body: doc.category || 'general' },
      { heading: 'Extracted Text', body: doc.extracted_text || 'No extracted text available.' },
    ], locale);
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {toast && (
        <div className={`flex items-start gap-3 px-4 py-3 rounded-lg text-sm font-medium ${toast.type === 'error' ? 'bg-red-50 text-red-700 border border-red-200' : 'bg-green-50 text-green-700 border border-green-200'}`}>
          <span className="flex-1">{toast.message}</span>
          <button onClick={() => setToast(null)} className="text-lg leading-none opacity-60 hover:opacity-100">&times;</button>
        </div>
      )}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">📄 {t('scanner.title')}</h1>
        <p className="text-gray-500 text-sm">{t('scanner.subtitle')}</p>
      </div>

      {/* Scanner Controls */}
      <div className="bg-white rounded-xl border p-4 space-y-4">
        <div className="flex flex-wrap gap-3 items-center">
          <select value={category} onChange={e => setCategory(e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm">
            <option value="general">{t('scanner.general')}</option>
            <option value="aadhaar">{t('scanner.aadhaar')}</option>
            <option value="ration_card">{t('scanner.ration_card')}</option>
            <option value="health_record">{t('scanner.health_record')}</option>
            <option value="birth_cert">{t('scanner.birth_cert')}</option>
            <option value="scheme_form">{t('scanner.scheme_form')}</option>
          </select>

          <button onClick={() => fileInputRef.current?.click()}
            className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">
            📁 {t('scanner.upload_image')}
          </button>
          <input ref={fileInputRef} type="file" accept="image/*,application/pdf" onChange={handleFileUpload} className="hidden" />

          {!cameraActive ? (
            <button onClick={startCamera}
              className="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm font-medium hover:bg-blue-600">
              📸 {t('scanner.use_camera')}
            </button>
          ) : (
            <div className="flex gap-2">
              <button onClick={capturePhoto}
                className="px-4 py-2 bg-green-500 text-white rounded-lg text-sm font-medium hover:bg-green-600">
                ✅ {t('scanner.capture')}
              </button>
              <button onClick={stopCamera}
                className="px-4 py-2 bg-red-500 text-white rounded-lg text-sm font-medium hover:bg-red-600">
                ❌ {t('scanner.cancel_camera')}
              </button>
            </div>
          )}
        </div>

        {scanning && (
          <div className="flex items-center gap-2 text-sm text-gray-500">
            <div className="animate-spin w-4 h-4 border-2 border-seva-500 border-t-transparent rounded-full" />
            {t('scanner.scanning')}
          </div>
        )}

        {/* Camera Preview */}
        {cameraActive && (
          <div className="relative">
            <video ref={videoRef} className="w-full max-w-md rounded-lg" autoPlay playsInline />
            <canvas ref={canvasRef} className="hidden" />
          </div>
        )}
      </div>

      {/* Scan Result */}
      {selectedDoc && (
        <div className="bg-white rounded-xl border p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-gray-800">📋 {t('scanner.scan_result')}</h2>
            <button onClick={() => openDocument(null)} className="text-gray-400 hover:text-gray-600 text-sm">✕ {t('scanner.close')}</button>
          </div>
          <div className="text-sm text-gray-500">{t('scanner.file')}: {selectedDoc.filename} | {t('common.category')}: {selectedDoc.category}</div>
          {selectedDoc.requires_review && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
              {(selectedDoc.review_reasons || []).join(', ')}
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => exportDocumentPdf(selectedDoc)}
              className="px-3 py-2 rounded-lg bg-seva-50 text-seva-700 text-xs font-medium hover:bg-seva-100 min-h-[44px]"
            >
              {t('common.export_pdf')}
            </button>
            <button
              onClick={() => handleShareDocument(selectedDoc)}
              className="px-3 py-2 rounded-lg bg-gray-100 text-gray-700 text-xs font-medium hover:bg-gray-200 min-h-[44px]"
            >
              {t('common.share')}
            </button>
            <button
              onClick={() => handleWhatsAppDocument(selectedDoc)}
              className="px-3 py-2 rounded-lg bg-green-100 text-green-700 text-xs font-medium hover:bg-green-200 min-h-[44px]"
            >
              {t('common.whatsapp')}
            </button>
            <button
              onClick={handleReanalyzeDocument}
              disabled={aiAnalyzing}
              className="px-3 py-2 rounded-lg bg-blue-100 text-blue-700 text-xs font-medium hover:bg-blue-200 disabled:opacity-60 min-h-[44px]"
            >
              {aiAnalyzing ? t('scanner.ai_analyzing') : t('scanner.ai_reanalyze')}
            </button>
          </div>
          {aiAnalyzing && (
            <div className="flex items-center gap-2 text-sm text-blue-600">
              <div className="animate-spin w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full" />
              {t('scanner.ai_analyzing')}
            </div>
          )}
          {aiAnalysis ? (
            <AIAnalysisPanel
              analysis={aiAnalysis}
              t={t}
              onFieldsEdited={async (editedFields) => {
                if (!selectedDoc || !aiAnalysis || typeof aiAnalysis === 'string' || Array.isArray(aiAnalysis)) return;
                const merged = { ...(aiAnalysis as Record<string, AIAnalysisValue>) };
                for (const [key, value] of Object.entries(editedFields)) {
                  merged[key] = value;
                }
                const updated = await scannerAPI.updateDocumentAnalysis(selectedDoc.id, merged as Record<string, unknown>, true, Object.keys(editedFields));
                openDocument(updated);
                setDocuments((current) => current.map((doc) => (doc.id === updated.id ? updated : doc)));
                setToast({ type: 'success', message: t('scanner.save_corrections') });
              }}
            />
          ) : (
            <div className="rounded-xl border border-dashed border-gray-300 bg-gray-50 p-4 text-sm text-gray-500">
              {t('scanner.ai_unavailable')}
            </div>
          )}
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-sm font-medium text-gray-700">{t('scanner.extracted_text')}:</h3>
              <div className="flex gap-1">
                <button onClick={() => handleAiAssist('rewrite')} disabled={aiAssistLoading || !selectedDoc.extracted_text}
                  className="px-2 py-1 text-xs bg-blue-100 text-blue-700 rounded hover:bg-blue-200 disabled:opacity-50">Rewrite</button>
                <button onClick={() => handleAiAssist('correct')} disabled={aiAssistLoading || !selectedDoc.extracted_text}
                  className="px-2 py-1 text-xs bg-green-100 text-green-700 rounded hover:bg-green-200 disabled:opacity-50">Correct</button>
              </div>
            </div>
            <pre className="text-sm text-gray-600 whitespace-pre-wrap font-sans">{selectedDoc.extracted_text || t('scanner.no_text')}</pre>
          </div>
          {aiAssistLoading && <div className="text-center py-4 text-gray-400 text-sm">{t('common.loading')}</div>}
          {aiAssistResult && !aiAssistLoading && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-semibold text-blue-800">AI Result</h3>
              </div>
              <pre className="text-sm text-blue-900 whitespace-pre-wrap font-sans">{aiAssistResult}</pre>
            </div>
          )}
        </div>
      )}

      {/* Documents List */}
      <div className="bg-white rounded-xl border">
        <div className="p-4 border-b">
          <h2 className="font-semibold text-gray-800">📂 {t('scanner.scanned_docs')} ({documents.length})</h2>
        </div>
        <div className="divide-y">
          {documents.map(doc => (
            <div key={doc.id} className="p-4 flex items-center justify-between hover:bg-gray-50">
              <button onClick={() => openDocument(doc)} className="text-left flex-1">
                <div className="font-medium text-sm text-gray-800">{doc.filename}</div>
                <div className="text-xs text-gray-400">
                  {doc.category} • {doc.created_at}
                  {doc.extracted_text && ` • ${doc.extracted_text.slice(0, 60)}...`}
                </div>
              </button>
              <div className="flex items-center gap-1">
                <button onClick={() => handleShareDocument(doc)} className="p-2.5 text-gray-400 hover:text-blue-500 text-sm min-w-[44px] min-h-[44px] flex items-center justify-center" aria-label={`Share ${doc.filename}`}>📤</button>
                <button onClick={() => deleteDocument(doc.id)} className="p-2.5 text-gray-400 hover:text-red-500 text-sm min-w-[44px] min-h-[44px] flex items-center justify-center" aria-label={`Delete ${doc.filename}`}>🗑️</button>
              </div>
            </div>
          ))}
          {documents.length === 0 && (
            <div className="p-8 text-center text-gray-400">
              <div className="text-4xl mb-2">📄</div>
              <p>{t('scanner.no_documents')}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
