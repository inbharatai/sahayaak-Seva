import { getPreferredWhatsAppNumber } from '@/lib/settings';

export async function shareText(title: string, text: string) {
  if (typeof navigator !== 'undefined' && navigator.share) {
    await navigator.share({ title, text });
    return 'shared';
  }

  if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return 'copied';
  }

  return 'unsupported';
}

export async function shareFiles(title: string, text: string, files: File[]) {
  if (
    typeof navigator !== 'undefined' &&
    navigator.share &&
    navigator.canShare &&
    navigator.canShare({ files })
  ) {
    await navigator.share({ title, text, files });
    return 'shared';
  }

  return shareText(title, text);
}

export async function shareToWhatsApp(title: string, text: string, files?: File[]) {
  if (files && files.length > 0) {
    const result = await shareFiles(title, text, files);
    if (result === 'shared') {
      return result;
    }
  }

  const pickedNumber = await getFastWhatsAppRecipient();
  openWhatsAppShare(text, pickedNumber || undefined);
  return 'shared';
}

function normalizeWhatsAppNumber(number: string) {
  return number.replace(/[^\d]/g, '');
}

export function canPickContacts() {
  return (
    typeof navigator !== 'undefined' &&
    'contacts' in navigator &&
    typeof (navigator as Navigator & {
      contacts?: { select: (properties: string[], options?: { multiple?: boolean }) => Promise<Array<{ tel?: string[] }>> }
    }).contacts?.select === 'function'
  );
}

export async function pickContactPhoneNumber() {
  if (canPickContacts()) {
    try {
      const contacts = await (navigator as Navigator & {
        contacts: { select: (properties: string[], options?: { multiple?: boolean }) => Promise<Array<{ tel?: string[] }>> }
      }).contacts.select(['tel'], { multiple: false });
      return contacts[0]?.tel?.[0] || '';
    } catch {
      return '';
    }
  }

  return '';
}

export async function getFastWhatsAppRecipient() {
  const savedNumber = getPreferredWhatsAppNumber();
  if (savedNumber) {
    return normalizeWhatsAppNumber(savedNumber);
  }

  const contactNumber = await pickContactPhoneNumber();
  if (contactNumber) {
    return normalizeWhatsAppNumber(contactNumber);
  }

  return '';
}

export function openWhatsAppShare(text: string, phoneNumber?: string) {
  if (typeof window === 'undefined') return;
  const number = phoneNumber ? `${normalizeWhatsAppNumber(phoneNumber)}/` : '';
  const url = `https://wa.me/${number}?text=${encodeURIComponent(text)}`;
  window.open(url, '_blank', 'noopener,noreferrer');
}

export function buildNoteShareText(title: string, content: string) {
  return `${title}\n\n${content}\n\nShared from Sahaayak Seva`;
}

export function buildReportShareText(title: string, content: string, summary: string) {
  return `${title}\n\n${summary}\n\n${content || ''}\n\nShared from Sahaayak Seva`;
}

export function buildReminderShareText(title: string, description: string, dueDate: string) {
  return `${title}\n\n${description || ''}\nDue: ${dueDate}\n\nShared from Sahaayak Seva`;
}

export function buildDocumentShareText(filename: string, extractedText: string, category?: string | null) {
  const categoryLine = category ? `Category: ${category}\n` : '';
  return `${filename}\n${categoryLine}\n${extractedText || 'No extracted text available.'}\n\nShared from Sahaayak Seva`;
}

export function downloadReminderIcs(reminderId: number, apiBase: string) {
  const url = `${apiBase}/api/notes/reminders/${reminderId}/ical`;
  const a = document.createElement('a');
  a.href = url;
  a.download = '';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}

