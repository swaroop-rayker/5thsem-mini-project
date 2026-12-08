/**
 * Browser-side capture-quality check, mirroring backend/app/services/image_processor.py
 * (measure_image_quality / image_quality_issues). Change both together; the backend re-checks
 * every upload and stays authoritative.
 */

export const MIN_IMAGE_SIDE_PX = 224;
export const QUALITY_ANALYSIS_MAX_SIDE = 512;
export const BLUR_MIN_LAPLACIAN_VARIANCE = 10;
export const BRIGHTNESS_MIN = 45;
export const BRIGHTNESS_MAX = 235;

export interface QualityMetrics {
  width: number;
  height: number;
  laplacianVariance: number;
  meanBrightness: number;
}

export interface QualityIssue {
  code: 'IMAGE_RESOLUTION_TOO_LOW' | 'IMAGE_TOO_DARK' | 'IMAGE_OVEREXPOSED' | 'IMAGE_TOO_BLURRY';
  message: string;
}

/** Downscales to <= 512 px, converts to luma (ITU-R 601, as PIL "L"), then measures. */
export function measureImageQuality(img: HTMLImageElement): QualityMetrics {
  const width = img.naturalWidth;
  const height = img.naturalHeight;
  const scale = Math.min(1, QUALITY_ANALYSIS_MAX_SIDE / Math.max(width, height));
  const w = Math.max(3, Math.round(width * scale));
  const h = Math.max(3, Math.round(height * scale));

  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  if (!ctx) return { width, height, laplacianVariance: Infinity, meanBrightness: 128 };
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'medium';
  ctx.drawImage(img, 0, 0, w, h);
  const { data } = ctx.getImageData(0, 0, w, h);

  const gray = new Float64Array(w * h);
  let sum = 0;
  for (let i = 0, p = 0; i < gray.length; i += 1, p += 4) {
    const l = Math.round((data[p] * 299 + data[p + 1] * 587 + data[p + 2] * 114) / 1000);
    gray[i] = l;
    sum += l;
  }

  // 4-neighbour Laplacian over the interior, then its variance (Welford-free two-pass).
  const n = (w - 2) * (h - 2);
  const lap = new Float64Array(n);
  let k = 0;
  let lapSum = 0;
  for (let y = 1; y < h - 1; y += 1) {
    for (let x = 1; x < w - 1; x += 1) {
      const i = y * w + x;
      const v = gray[i - w] + gray[i + w] + gray[i - 1] + gray[i + 1] - 4 * gray[i];
      lap[k] = v;
      lapSum += v;
      k += 1;
    }
  }
  const lapMean = lapSum / n;
  let sq = 0;
  for (let i = 0; i < n; i += 1) sq += (lap[i] - lapMean) ** 2;

  return {
    width,
    height,
    laplacianVariance: sq / n,
    meanBrightness: sum / gray.length,
  };
}

export function imageQualityIssues(m: QualityMetrics): QualityIssue[] {
  const issues: QualityIssue[] = [];
  if (Math.min(m.width, m.height) < MIN_IMAGE_SIDE_PX) {
    issues.push({
      code: 'IMAGE_RESOLUTION_TOO_LOW',
      message: `The photo is only ${m.width}×${m.height} px. Retake it at full camera resolution (at least ${MIN_IMAGE_SIDE_PX} px on the shortest side).`,
    });
  }
  if (m.meanBrightness < BRIGHTNESS_MIN) {
    issues.push({
      code: 'IMAGE_TOO_DARK',
      message: 'The photo is too dark. Retake it in daylight or under brighter light.',
    });
  } else if (m.meanBrightness > BRIGHTNESS_MAX) {
    issues.push({
      code: 'IMAGE_OVEREXPOSED',
      message: 'The photo is washed out. Retake it without direct flash or sun glare.',
    });
  }
  if (m.laplacianVariance < BLUR_MIN_LAPLACIAN_VARIANCE) {
    issues.push({
      code: 'IMAGE_TOO_BLURRY',
      message:
        'The photo looks blurry. Hold the camera steady 10–15 cm from the skin and tap the screen to focus before taking it.',
    });
  }
  return issues;
}
