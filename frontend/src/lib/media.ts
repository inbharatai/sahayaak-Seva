export async function mediaToScreeningImage(file: File): Promise<File> {
  if (file.type.startsWith('image/')) {
    return file;
  }

  if (!file.type.startsWith('video/')) {
    throw new Error('Please upload an image or video file.');
  }

  const objectUrl = URL.createObjectURL(file);
  try {
    const video = document.createElement('video');
    video.preload = 'metadata';
    video.muted = true;
    video.src = objectUrl;

    await new Promise<void>((resolve, reject) => {
      video.onloadedmetadata = () => resolve();
      video.onerror = () => reject(new Error('Unable to read the selected video.'));
    });

    const seekTo = Number.isFinite(video.duration) && video.duration > 1 ? 1 : 0;
    await new Promise<void>((resolve, reject) => {
      const onSeeked = () => {
        video.removeEventListener('seeked', onSeeked);
        resolve();
      };
      video.addEventListener('seeked', onSeeked);
      video.currentTime = seekTo;
      setTimeout(() => {
        video.removeEventListener('seeked', onSeeked);
        reject(new Error('Video frame extraction timed out.'));
      }, 5000);
    });

    const maxWidth = 1280;
    const scale = Math.min(1, maxWidth / Math.max(video.videoWidth, 1));
    const width = Math.max(1, Math.round(video.videoWidth * scale));
    const height = Math.max(1, Math.round(video.videoHeight * scale));

    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    if (!ctx) {
      throw new Error('Unable to process selected media.');
    }
    ctx.drawImage(video, 0, 0, width, height);

    const blob = await new Promise<Blob>((resolve, reject) => {
      canvas.toBlob((b) => {
        if (b) resolve(b);
        else reject(new Error('Could not extract a frame from this video.'));
      }, 'image/jpeg', 0.88);
    });

    const baseName = file.name.replace(/\.[^/.]+$/, '');
    return new File([blob], `${baseName}-frame.jpg`, { type: 'image/jpeg' });
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

const MAX_UPLOAD_SIZE_MB = 20;
const MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024;

export function validateUploadFile(
  file: File,
  allowedTypes: string[],
  maxSizeMB: number = MAX_UPLOAD_SIZE_MB,
): string | null {
  const maxBytes = maxSizeMB * 1024 * 1024;
  if (file.size > maxBytes) {
    return `File too large (${(file.size / 1024 / 1024).toFixed(1)} MB). Maximum: ${maxSizeMB} MB`;
  }
  if (allowedTypes.length > 0 && !allowedTypes.some((t) => file.type.startsWith(t))) {
    return `Unsupported file type: ${file.type || 'unknown'}`;
  }
  return null;
}
