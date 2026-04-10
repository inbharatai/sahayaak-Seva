/**
 * Offline Audio Queue — IndexedDB-based queue for audio recordings
 * that are too large for localStorage. Auto-processes on reconnect.
 */

const DB_NAME = 'rhcf_audio_queue';
const DB_VERSION = 1;
const STORE_NAME = 'pending_audio';

export interface QueuedAudio {
  id?: number;
  blob: Blob;
  filename: string;
  language: string;
  workflow: 'survey' | 'feedback' | 'prescription' | 'patient_form' | 'transcribe';
  context: string;
  queuedAt: string;
}

function openDB(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'id', autoIncrement: true });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function enqueueAudio(item: Omit<QueuedAudio, 'id' | 'queuedAt'>): Promise<number> {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);
    const record: QueuedAudio = { ...item, queuedAt: new Date().toISOString() };
    const req = store.add(record);
    req.onsuccess = () => resolve(req.result as number);
    req.onerror = () => reject(req.error);
  });
}

export async function getQueuedAudioCount(): Promise<number> {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readonly');
    const store = tx.objectStore(STORE_NAME);
    const req = store.count();
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function getAllQueuedAudio(): Promise<QueuedAudio[]> {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readonly');
    const store = tx.objectStore(STORE_NAME);
    const req = store.getAll();
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function removeQueuedAudio(id: number): Promise<void> {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);
    const req = store.delete(id);
    req.onsuccess = () => resolve();
    req.onerror = () => reject(req.error);
  });
}

/**
 * Process all queued audio items: transcribe + extract, then remove from queue.
 * Returns number of successfully processed items.
 */
export async function processAudioQueue(
  transcribeFn: (file: File, language: string) => Promise<string>,
  extractFn: (transcript: string, mode: string, context?: string) => Promise<unknown>,
  onItem?: (item: QueuedAudio, result: unknown) => void,
): Promise<number> {
  const items = await getAllQueuedAudio();
  let processed = 0;

  for (const item of items) {
    try {
      const file = new File([item.blob], item.filename, { type: item.blob.type });
      const transcript = await transcribeFn(file, item.language);

      let result: unknown = { transcript };
      if (item.workflow !== 'transcribe') {
        result = await extractFn(transcript, item.workflow, item.context);
      }

      onItem?.(item, result);
      await removeQueuedAudio(item.id!);
      processed++;
    } catch {
      // Leave failed items in queue for retry
    }
  }

  return processed;
}
