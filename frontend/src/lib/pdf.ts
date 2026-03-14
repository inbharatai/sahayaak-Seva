import { jsPDF } from 'jspdf';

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

export function exportTextToPdf(filename: string, title: string, sections: Array<{ heading?: string; body: string }>) {
  const doc = new jsPDF();
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(16);
  doc.text(title, 10, 16);

  let y = 28;
  for (const section of sections) {
    if (section.heading) {
      if (y > 270) {
        doc.addPage();
        y = 20;
      }
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(12);
      doc.text(section.heading, 10, y);
      y += 8;
    }

    doc.setFont('helvetica', 'normal');
    doc.setFontSize(10);
    y = addWrappedText(doc, section.body, y);
    y += 6;
  }

  doc.save(filename.endsWith('.pdf') ? filename : `${filename}.pdf`);
}
