import { jsPDF } from 'jspdf';

// Font cache: avoids re-fetching TTF files on repeated exports
const fontCache = new Map<string, string>();

const FONT_MAP: Record<string, { file: string; name: string }> = {
  hi: { file: '/fonts/NotoSansDevanagari-Variable.ttf', name: 'NotoSansDevanagari' },
  mr: { file: '/fonts/NotoSansDevanagari-Variable.ttf', name: 'NotoSansDevanagari' },
  bn: { file: '/fonts/NotoSansBengali-Variable.ttf', name: 'NotoSansBengali' },
};

async function loadFont(doc: jsPDF, lang?: string): Promise<string> {
  const entry = lang ? FONT_MAP[lang] : undefined;
  if (!entry) return 'helvetica';

  try {
    let base64 = fontCache.get(entry.name);
    if (!base64) {
      const res = await fetch(entry.file);
      if (!res.ok) return 'helvetica';
      const buf = await res.arrayBuffer();
      const bytes = new Uint8Array(buf);
      let binary = '';
      for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
      base64 = btoa(binary);
      fontCache.set(entry.name, base64);
    }
    doc.addFileToVFS(`${entry.name}.ttf`, base64);
    doc.addFont(`${entry.name}.ttf`, entry.name, 'normal');
    return entry.name;
  } catch {
    return 'helvetica';
  }
}

function setFont(doc: jsPDF, fontName: string, style: string, size: number) {
  if (fontName === 'helvetica') {
    doc.setFont('helvetica', style);
  } else {
    // Custom fonts only have 'normal' style registered
    doc.setFont(fontName, 'normal');
  }
  doc.setFontSize(size);
}

function addWrappedText(doc: jsPDF, text: string, startY: number) {
  const pageWidth = doc.internal.pageSize.getWidth();
  const lines = doc.splitTextToSize(text, pageWidth - 20);
  let y = startY;

  for (const line of lines) {
    if (y > 280) {
      doc.addPage();
      y = 20;
    }
    doc.text(line, 10, y);
    y += 7;
  }

  return y;
}

export async function exportTextToPdf(filename: string, title: string, sections: Array<{ heading?: string; body: string }>, language?: string) {
  const doc = new jsPDF();
  const fontName = await loadFont(doc, language);
  setFont(doc, fontName, 'bold', 16);
  doc.text(title, 10, 16);

  let y = 28;
  for (const section of sections) {
    if (section.heading) {
      if (y > 270) {
        doc.addPage();
        y = 20;
      }
      setFont(doc, fontName, 'bold', 12);
      doc.text(section.heading, 10, y);
      y += 8;
    }

    setFont(doc, fontName, 'normal', 10);
    y = addWrappedText(doc, section.body, y);
    y += 6;
  }

  doc.save(filename.endsWith('.pdf') ? filename : `${filename}.pdf`);
}

export async function exportPrescriptionPdf(
  filename: string,
  data: {
    patient_name?: string | null;
    patient_age?: string | null;
    patient_gender?: string | null;
    diagnosis?: string | null;
    chief_complaints?: string[];
    medications?: Array<{
      name?: string | null;
      dosage?: string | null;
      frequency?: string | null;
      duration?: string | null;
      route?: string;
      instructions?: string | null;
    }>;
    investigations_ordered?: string[];
    advice?: string[];
    follow_up?: string | null;
    referral?: string | null;
    summary?: string | null;
    disclaimer?: string;
    red_flags?: string[];
    historical_comparison?: { anomalies?: string[]; improvements?: string[]; concerns?: string[] } | null;
  },
  doctorInfo?: { name?: string; registration?: string; clinic?: string; address?: string },
  language?: string,
  isVerified?: boolean
) {
  const doc = new jsPDF();
  const fontName = await loadFont(doc, language);
  const pw = doc.internal.pageSize.getWidth();
  const ph = doc.internal.pageSize.getHeight();
  const margin = 12;
  const contentWidth = pw - margin * 2;

  // RHCF brand color
  const brandR = 34, brandG = 120, brandB = 74; // green

  // ── Green accent border ──
  doc.setDrawColor(brandR, brandG, brandB);
  doc.setLineWidth(1.5);
  doc.rect(6, 6, pw - 12, ph - 12);

  // ── Header bar ──
  doc.setFillColor(brandR, brandG, brandB);
  doc.rect(6, 6, pw - 12, 22, 'F');

  // Try to load RHCF logo
  try {
    const logoRes = await fetch('/icons/logo-512.png');
    if (logoRes.ok) {
      const buf = await logoRes.arrayBuffer();
      const bytes = new Uint8Array(buf);
      let binary = '';
      for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
      const logoB64 = btoa(binary);
      doc.addImage(`data:image/png;base64,${logoB64}`, 'PNG', margin, 8, 18, 18);
    }
  } catch { /* logo optional */ }

  setFont(doc, fontName, 'bold', 16);
  doc.setTextColor(255, 255, 255);
  doc.text('RHCF Seva', 34, 18);
  setFont(doc, fontName, 'normal', 8);
  doc.text('Rural Health Care Foundation', 34, 24);

  setFont(doc, fontName, 'bold', 10);
  doc.text('PRESCRIPTION', pw - margin, 18, { align: 'right' });

  // Reset text color
  doc.setTextColor(0, 0, 0);

  let y = 34;

  // ── Doctor info ──
  if (doctorInfo?.name || doctorInfo?.clinic) {
    setFont(doc, fontName, 'bold', 10);
    if (doctorInfo.name) { doc.text(`Dr. ${doctorInfo.name}`, margin, y); y += 5; }
    setFont(doc, fontName, 'normal', 8);
    if (doctorInfo.registration) { doc.text(`Reg: ${doctorInfo.registration}`, margin, y); y += 4; }
    if (doctorInfo.clinic) { doc.text(doctorInfo.clinic, margin, y); y += 4; }
    if (doctorInfo.address) { doc.text(doctorInfo.address, margin, y); y += 4; }
    y += 2;
  }

  // Date on the right
  setFont(doc, fontName, 'normal', 9);
  doc.text(`Date: ${new Date().toLocaleDateString('en-IN')}`, pw - margin, 34, { align: 'right' });

  // ── Separator ──
  doc.setDrawColor(brandR, brandG, brandB);
  doc.setLineWidth(0.5);
  doc.line(margin, y, pw - margin, y);
  y += 6;

  // ── Patient Box ──
  doc.setFillColor(245, 250, 245);
  doc.roundedRect(margin, y - 2, contentWidth, 16, 2, 2, 'F');
  setFont(doc, fontName, 'bold', 10);
  const patientParts = [
    data.patient_name && `Name: ${data.patient_name}`,
    data.patient_age && `Age: ${data.patient_age}`,
    data.patient_gender && `Gender: ${data.patient_gender}`,
  ].filter(Boolean);
  doc.text(patientParts.join('    |    '), margin + 4, y + 6);
  y += 18;

  // ── Red Flags Warning ──
  if (data.red_flags?.length) {
    doc.setFillColor(255, 240, 240);
    const rfHeight = 6 + data.red_flags.length * 5;
    doc.roundedRect(margin, y, contentWidth, rfHeight, 2, 2, 'F');
    doc.setDrawColor(220, 50, 50);
    doc.setLineWidth(0.3);
    doc.roundedRect(margin, y, contentWidth, rfHeight, 2, 2, 'S');
    setFont(doc, fontName, 'bold', 9);
    doc.setTextColor(200, 30, 30);
    doc.text('⚠ RED FLAGS', margin + 4, y + 5);
    setFont(doc, fontName, 'normal', 8);
    for (let i = 0; i < data.red_flags.length; i++) {
      doc.text(`• ${data.red_flags[i]}`, margin + 8, y + 10 + i * 5);
    }
    doc.setTextColor(0, 0, 0);
    y += rfHeight + 4;
  }

  // ── Chief Complaints ──
  if (data.chief_complaints?.length) {
    y = sectionHeader(doc, fontName, 'Chief Complaints', margin, y, brandR, brandG, brandB);
    setFont(doc, fontName, 'normal', 9);
    for (const c of data.chief_complaints) {
      if (y > 270) { doc.addPage(); y = 20; }
      doc.text(`• ${c}`, margin + 4, y); y += 5;
    }
    y += 3;
  }

  // ── Diagnosis ──
  if (data.diagnosis) {
    y = sectionHeader(doc, fontName, 'Diagnosis', margin, y, brandR, brandG, brandB);
    setFont(doc, fontName, 'normal', 9);
    y = addWrappedText(doc, data.diagnosis, y);
    y += 4;
  }

  // ── Rx Medication Table ──
  if (data.medications?.length) {
    y = sectionHeader(doc, fontName, 'Rx — Medications', margin, y, brandR, brandG, brandB);

    // Table header
    const cols = [margin, margin + 8, margin + 55, margin + 85, margin + 110, margin + 135];
    doc.setFillColor(brandR, brandG, brandB);
    doc.rect(margin, y, contentWidth, 6, 'F');
    setFont(doc, fontName, 'bold', 7);
    doc.setTextColor(255, 255, 255);
    doc.text('#', cols[0] + 1, y + 4);
    doc.text('Medicine', cols[1] + 1, y + 4);
    doc.text('Dosage', cols[2] + 1, y + 4);
    doc.text('Frequency', cols[3] + 1, y + 4);
    doc.text('Duration', cols[4] + 1, y + 4);
    doc.text('Instructions', cols[5] + 1, y + 4);
    doc.setTextColor(0, 0, 0);
    y += 8;

    setFont(doc, fontName, 'normal', 8);
    for (let i = 0; i < data.medications.length; i++) {
      if (y > 268) { doc.addPage(); y = 20; }
      const med = data.medications[i];
      const rowY = y + 4;
      // Alternate row shading
      if (i % 2 === 0) {
        doc.setFillColor(248, 252, 248);
        doc.rect(margin, y, contentWidth, 7, 'F');
      }
      doc.text(`${i + 1}`, cols[0] + 1, rowY);
      doc.text((med.name || '—').substring(0, 20), cols[1] + 1, rowY);
      doc.text((med.dosage || '—').substring(0, 12), cols[2] + 1, rowY);
      doc.text((med.frequency || '—').substring(0, 12), cols[3] + 1, rowY);
      doc.text((med.duration || '—').substring(0, 10), cols[4] + 1, rowY);
      doc.text((med.instructions || '—').substring(0, 20), cols[5] + 1, rowY);
      y += 7;
    }
    y += 4;
  }

  // ── Investigations ──
  if (data.investigations_ordered?.length) {
    y = sectionHeader(doc, fontName, 'Investigations Ordered', margin, y, brandR, brandG, brandB);
    setFont(doc, fontName, 'normal', 9);
    for (const inv of data.investigations_ordered) {
      if (y > 270) { doc.addPage(); y = 20; }
      doc.text(`• ${inv}`, margin + 4, y); y += 5;
    }
    y += 3;
  }

  // ── Advice ──
  if (data.advice?.length) {
    y = sectionHeader(doc, fontName, 'Advice', margin, y, brandR, brandG, brandB);
    setFont(doc, fontName, 'normal', 9);
    for (const a of data.advice) {
      if (y > 270) { doc.addPage(); y = 20; }
      doc.text(`• ${a}`, margin + 4, y); y += 5;
    }
    y += 3;
  }

  // ── Historical Comparison ──
  if (data.historical_comparison) {
    const hc = data.historical_comparison;
    if (hc.anomalies?.length || hc.improvements?.length || hc.concerns?.length) {
      y = sectionHeader(doc, fontName, 'Historical Comparison', margin, y, brandR, brandG, brandB);
      setFont(doc, fontName, 'normal', 8);
      if (hc.anomalies?.length) {
        doc.setTextColor(200, 30, 30);
        for (const a of hc.anomalies) { if (y > 270) { doc.addPage(); y = 20; } doc.text(`▲ ${a}`, margin + 4, y); y += 4; }
      }
      if (hc.improvements?.length) {
        doc.setTextColor(30, 130, 60);
        for (const im of hc.improvements) { if (y > 270) { doc.addPage(); y = 20; } doc.text(`▼ ${im}`, margin + 4, y); y += 4; }
      }
      if (hc.concerns?.length) {
        doc.setTextColor(180, 120, 0);
        for (const c of hc.concerns) { if (y > 270) { doc.addPage(); y = 20; } doc.text(`● ${c}`, margin + 4, y); y += 4; }
      }
      doc.setTextColor(0, 0, 0);
      y += 3;
    }
  }

  // ── Follow-up / Referral ──
  if (data.follow_up || data.referral) {
    if (y > 260) { doc.addPage(); y = 20; }
    setFont(doc, fontName, 'bold', 9);
    if (data.follow_up) { doc.text(`Follow-up: ${data.follow_up}`, margin, y); y += 5; }
    if (data.referral) { doc.text(`Referral: ${data.referral}`, margin, y); y += 5; }
    y += 3;
  }

  // ── Signature & Verification Block ──
  y = Math.max(y + 8, ph - 62);
  if (y > ph - 50) { doc.addPage(); y = ph - 62; }

  // Verification status box
  if (isVerified) {
    doc.setFillColor(240, 255, 240);
    doc.roundedRect(margin, y, contentWidth, 10, 1, 1, 'F');
    doc.setDrawColor(30, 130, 60);
    doc.setLineWidth(0.3);
    doc.roundedRect(margin, y, contentWidth, 10, 1, 1, 'S');
    setFont(doc, fontName, 'bold', 8);
    doc.setTextColor(30, 130, 60);
    doc.text('✓ VERIFIED & APPROVED BY DOCTOR', margin + 4, y + 6);
    setFont(doc, fontName, 'normal', 7);
    doc.text(`Date: ${new Date().toLocaleDateString('en-IN')}`, pw - margin - 4, y + 6, { align: 'right' });
    doc.setTextColor(0, 0, 0);
    y += 14;
  }

  // Doctor signature + stamp area (two columns)
  const sigColWidth = (contentWidth - 10) / 2;
  const sigColLeft = margin;
  const sigColRight = margin + sigColWidth + 10;

  // Signature line
  doc.setDrawColor(0);
  doc.setLineWidth(0.3);
  doc.line(sigColLeft, y + 14, sigColLeft + sigColWidth, y + 14);
  setFont(doc, fontName, 'normal', 7);
  doc.text("Doctor's Signature", sigColLeft + sigColWidth / 2, y + 19, { align: 'center' });

  // Pre-filled doctor name/reg below signature
  if (doctorInfo?.name) {
    setFont(doc, fontName, 'bold', 7);
    doc.text(`Dr. ${doctorInfo.name}`, sigColLeft + sigColWidth / 2, y + 24, { align: 'center' });
  }
  if (doctorInfo?.registration) {
    setFont(doc, fontName, 'normal', 6);
    doc.text(`Reg No: ${doctorInfo.registration}`, sigColLeft + sigColWidth / 2, y + 28, { align: 'center' });
  }

  // Stamp / Seal area (right column)
  doc.setDrawColor(180);
  doc.setLineWidth(0.2);
  doc.setLineDashPattern([2, 2], 0);
  doc.roundedRect(sigColRight, y, sigColWidth, 28, 2, 2, 'S');
  doc.setLineDashPattern([], 0);
  setFont(doc, fontName, 'normal', 7);
  doc.setTextColor(150, 150, 150);
  doc.text('Stamp / Seal', sigColRight + sigColWidth / 2, y + 15, { align: 'center' });
  doc.setTextColor(0, 0, 0);
  y += 32;

  // ── Footer ──
  doc.setDrawColor(brandR, brandG, brandB);
  doc.setLineWidth(0.5);
  doc.line(margin, ph - 18, pw - margin, ph - 18);
  setFont(doc, fontName, 'italic', 7);
  doc.setTextColor(100, 100, 100);
  doc.text('RHCF Seva — Rural Health Care Foundation', margin, ph - 13);
  doc.text(data.disclaimer || 'DRAFT — Must be reviewed and signed by a licensed physician before use', pw / 2, ph - 9, { align: 'center' });
  doc.setTextColor(0, 0, 0);

  doc.save(filename.endsWith('.pdf') ? filename : `${filename}.pdf`);
}

function sectionHeader(doc: jsPDF, fontName: string, title: string, x: number, y: number, r: number, g: number, b: number): number {
  if (y > 262) { doc.addPage(); y = 20; }
  doc.setDrawColor(r, g, b);
  doc.setLineWidth(0.4);
  doc.line(x, y, x + 40, y);
  setFont(doc, fontName, 'bold', 10);
  doc.setTextColor(r, g, b);
  doc.text(title, x, y + 5);
  doc.setTextColor(0, 0, 0);
  return y + 10;
}
