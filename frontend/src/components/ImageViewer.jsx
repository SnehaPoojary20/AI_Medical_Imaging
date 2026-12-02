import { useState } from 'react'
import { assetUrl } from '../services/api'

export default function ImageViewer({ previewUrl, heatmapUrl, loading }) {
  const [tab, setTab] = useState('original')
  const showHeatmap = tab === 'heatmap' && heatmapUrl

  return (
    <section className="card viewer" aria-labelledby="viewer-title">
      <div className="viewer-header">
        <h2 id="viewer-title">Image viewer</h2>

        {heatmapUrl && (
          <div className="segmented" role="tablist" aria-label="Image view">
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'original'}
              className={tab === 'original' ? 'is-active' : ''}
              onClick={() => setTab('original')}
            >
              Original
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'heatmap'}
              className={tab === 'heatmap' ? 'is-active' : ''}
              onClick={() => setTab('heatmap')}
            >
              Grad-CAM
            </button>
          </div>
        )}
      </div>

      <div className="viewer-stage">
        {!previewUrl && (
          <p className="viewer-empty">Your scan will appear here.</p>
        )}

        {previewUrl && !showHeatmap && (
          <img src={previewUrl} alt="Uploaded scan" />
        )}

        {showHeatmap && (
          <img src={assetUrl(heatmapUrl)} alt="Grad-CAM heatmap over the scan" />
        )}

        {loading && (
          <div className="viewer-overlay" role="status">
            <span className="spinner" aria-hidden="true" />
            {loading}
          </div>
        )}
      </div>

      {showHeatmap && (
        <p className="muted small">
          Warmer colours mark regions that influenced the highlighted model
          output most. The map covers the central square of the scan — the
          part the model analysed. It is an explanation aid, not proof that a
          finding is present.
        </p>
      )}
    </section>
  )
}
