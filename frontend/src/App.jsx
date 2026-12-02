import { useCallback, useEffect, useRef, useState } from 'react'
import ImageViewer from './components/ImageViewer'
import ResultPanel from './components/ResultPanel'
import ReviewHistory from './components/ReviewHistory'
import ReviewPanel from './components/ReviewPanel'
import UploadPanel from './components/UploadPanel'
import {
  analyzeImage,
  checkHealth,
  convertDicom,
  isDicomFile,
  listReviews,
  validateFile,
} from './services/api'
import './App.css'

function App() {
  const [file, setFile] = useState(null) // what the user picked
  const [analysisFile, setAnalysisFile] = useState(null) // what is sent to the model
  const [previewUrl, setPreviewUrl] = useState('')
  const [analysis, setAnalysis] = useState(null)
  const [busy, setBusy] = useState('') // '', 'Converting DICOM…', 'Analyzing…'
  const [error, setError] = useState('')

  const [backendOnline, setBackendOnline] = useState(null) // null = checking
  const [reviews, setReviews] = useState([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [historyError, setHistoryError] = useState('')

  // Each selection gets an id so a slow response for an old file is ignored.
  const selectionId = useRef(0)
  const previewUrlRef = useRef('')

  const replacePreview = useCallback((url) => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current)
    previewUrlRef.current = url
    setPreviewUrl(url)
  }, [])

  useEffect(() => () => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current)
  }, [])

  const loadHistory = useCallback(async () => {
    setHistoryLoading(true)
    setHistoryError('')
    try {
      setReviews(await listReviews(20))
    } catch (err) {
      setHistoryError(err.message)
    } finally {
      setHistoryLoading(false)
    }
  }, [])

  const pingBackend = useCallback(async () => {
    try {
      await checkHealth()
      setBackendOnline(true)
      loadHistory()
    } catch {
      setBackendOnline(false)
    }
  }, [loadHistory])

  useEffect(() => {
    pingBackend()
  }, [pingBackend])

  function retryBackend() {
    setBackendOnline(null)
    pingBackend()
  }

  async function handleFileSelected(selected) {
    const problem = validateFile(selected)
    const id = ++selectionId.current

    setError('')
    setAnalysis(null)

    if (problem) {
      setFile(null)
      setAnalysisFile(null)
      replacePreview('')
      setError(problem)
      return
    }

    setFile(selected)

    if (!isDicomFile(selected)) {
      setAnalysisFile(selected)
      replacePreview(URL.createObjectURL(selected))
      return
    }

    // DICOM: convert to PNG on the backend, then use the PNG for everything.
    setAnalysisFile(null)
    replacePreview('')
    setBusy('Converting DICOM…')
    try {
      const png = await convertDicom(selected)
      if (id !== selectionId.current) return
      setAnalysisFile(new File([png], 'converted.png', { type: 'image/png' }))
      replacePreview(URL.createObjectURL(png))
    } catch (err) {
      if (id !== selectionId.current) return
      setFile(null)
      setError(err.message)
    } finally {
      if (id === selectionId.current) setBusy('')
    }
  }

  async function handleAnalyze() {
    if (!analysisFile) return
    const id = selectionId.current

    setError('')
    setAnalysis(null)
    setBusy('Analyzing… the first run can take a while while the model loads.')

    try {
      const result = await analyzeImage(analysisFile)
      if (id === selectionId.current) setAnalysis(result)
    } catch (err) {
      if (id === selectionId.current) setError(err.message)
    } finally {
      if (id === selectionId.current) setBusy('')
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <div>
          <h1>AI-Assisted Medical Imaging</h1>
          <p className="muted">
            Chest X-ray analysis with Grad-CAM explanations and a human
            review workflow.
          </p>
        </div>
        <div
          className={`status status-${
            backendOnline === null ? 'checking' : backendOnline ? 'online' : 'offline'
          }`}
          role="status"
        >
          <span className="dot" aria-hidden="true" />
          {backendOnline === null && 'Checking backend…'}
          {backendOnline === true && 'Backend online'}
          {backendOnline === false && (
            <>
              Backend offline
              <button type="button" className="link-button" onClick={retryBackend}>
                Retry
              </button>
            </>
          )}
        </div>
      </header>

      <p className="banner" role="note">
        <strong>Educational use only.</strong> This prototype is not a medical
        device and must not be used for diagnosis or treatment decisions.
      </p>

      {error && (
        <p className="alert alert-error" role="alert">
          {error}
        </p>
      )}

      <main className="layout">
        <div className="column">
          <UploadPanel
            file={file}
            busy={Boolean(busy)}
            canAnalyze={Boolean(analysisFile) && backendOnline !== false}
            onFileSelected={handleFileSelected}
            onAnalyze={handleAnalyze}
          />
          {analysis && <ResultPanel analysis={analysis} />}
          {analysis && (
            <ReviewPanel
              key={analysis.study_id}
              studyId={analysis.study_id}
              onSaved={loadHistory}
            />
          )}
        </div>

        <div className="column">
          <ImageViewer
            key={previewUrl}
            previewUrl={previewUrl}
            heatmapUrl={analysis?.heatmap_url}
            loading={busy}
          />
        </div>
      </main>

      <ReviewHistory
        reviews={reviews}
        loading={historyLoading}
        error={historyError}
        onRefresh={loadHistory}
      />

      <footer className="app-footer muted small">
        AIML-02 capstone prototype · model: TorchXRayVision DenseNet-121 ·
        outputs are research-grade and uncalibrated.
      </footer>
    </div>
  )
}

export default App
