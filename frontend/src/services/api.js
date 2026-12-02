// Thin client for the FastAPI backend.

export const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

export const MAX_UPLOAD_MB = 10
export const IMAGE_EXTENSIONS = ['.png', '.jpg', '.jpeg']
export const DICOM_EXTENSIONS = ['.dcm', '.dicom']
export const ACCEPTED_EXTENSIONS = [...IMAGE_EXTENSIONS, ...DICOM_EXTENSIONS]

export class ApiError extends Error {
  constructor(message, status = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function extensionOf(name) {
  const dot = name.lastIndexOf('.')
  return dot === -1 ? '' : name.slice(dot).toLowerCase()
}

export function isDicomFile(file) {
  return DICOM_EXTENSIONS.includes(extensionOf(file.name))
}

/** Returns an error message for an unsupported file, or null when it is fine. */
export function validateFile(file) {
  if (!ACCEPTED_EXTENSIONS.includes(extensionOf(file.name))) {
    return `Unsupported file type. Use ${ACCEPTED_EXTENSIONS.join(', ')}.`
  }
  if (file.size === 0) return 'The selected file is empty.'
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
    return `The file is larger than ${MAX_UPLOAD_MB} MB.`
  }
  return null
}

// FastAPI returns `detail` as a string, or as a list for validation errors.
function describeDetail(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((item) => item?.msg)
      .filter(Boolean)
      .join('; ')
  }
  return null
}

async function request(path, options) {
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, options)
  } catch {
    throw new ApiError(
      `Cannot reach the backend at ${API_BASE}. Make sure it is running.`,
    )
  }

  if (!response.ok) {
    let message = `Request failed (${response.status}).`
    try {
      const body = await response.json()
      message = describeDetail(body.detail) || message
    } catch {
      // The body was not JSON; keep the generic message.
    }
    throw new ApiError(message, response.status)
  }

  return response
}

function uploadBody(file) {
  const form = new FormData()
  form.append('file', file)
  return { method: 'POST', body: form }
}

export async function checkHealth() {
  const response = await request('/api/health')
  return response.json()
}

/** Converts a DICOM file to a PNG Blob for preview and analysis. */
export async function convertDicom(file) {
  const response = await request('/api/dicom/convert', uploadBody(file))
  return response.blob()
}

export async function analyzeImage(file) {
  const response = await request('/api/analysis', uploadBody(file))
  return response.json()
}

export async function createReview({ studyId, decision, notes, reviewer }) {
  const response = await request('/api/reviews', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      study_id: studyId,
      decision,
      notes: notes || null,
      reviewer: reviewer || null,
    }),
  })
  return response.json()
}

export async function listReviews(limit = 20) {
  const response = await request(`/api/reviews?limit=${limit}`)
  return response.json()
}

/** Turns a backend-relative path (such as a heatmap URL) into a full URL. */
export function assetUrl(path) {
  return `${API_BASE}${path}`
}
