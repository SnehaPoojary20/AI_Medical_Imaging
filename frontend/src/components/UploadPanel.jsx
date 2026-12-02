import { useRef, useState } from 'react'
import { ACCEPTED_EXTENSIONS, MAX_UPLOAD_MB } from '../services/api'

export default function UploadPanel({ file, busy, onFileSelected, onAnalyze, canAnalyze }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  function handleFiles(fileList) {
    const selected = fileList?.[0]
    if (selected) onFileSelected(selected)
  }

  function handleDrop(event) {
    event.preventDefault()
    setDragging(false)
    if (!busy) handleFiles(event.dataTransfer.files)
  }

  return (
    <section className="card" aria-labelledby="upload-title">
      <h2 id="upload-title">1. Upload a scan</h2>

      <div
        className={`dropzone${dragging ? ' is-dragging' : ''}`}
        onDragOver={(event) => {
          event.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <p className="dropzone-title">Drag a chest X-ray here</p>
        <p className="muted">
          PNG, JPG or DICOM (.dcm) · up to {MAX_UPLOAD_MB} MB
        </p>
        <button
          type="button"
          className="btn btn-secondary"
          disabled={busy}
          onClick={() => inputRef.current?.click()}
        >
          Choose file
        </button>
        <input
          ref={inputRef}
          type="file"
          hidden
          accept={ACCEPTED_EXTENSIONS.join(',')}
          onChange={(event) => {
            handleFiles(event.target.files)
            event.target.value = '' // allow re-selecting the same file
          }}
        />
      </div>

      {file && (
        <p className="file-name" title={file.name}>
          Selected: <strong>{file.name}</strong>
        </p>
      )}

      <button
        type="button"
        className="btn btn-primary"
        disabled={!canAnalyze || busy}
        onClick={onAnalyze}
      >
        {busy ? 'Working…' : 'Analyze image'}
      </button>
    </section>
  )
}
