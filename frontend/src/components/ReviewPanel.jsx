import { useState } from 'react'
import { createReview } from '../services/api'

const NOTES_LIMIT = 1000

export default function ReviewPanel({ studyId, onSaved }) {
  const [decision, setDecision] = useState('')
  const [reviewer, setReviewer] = useState('')
  const [notes, setNotes] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    if (!decision) {
      setError('Choose approve or reject first.')
      return
    }

    setSaving(true)
    setError('')
    setSaved(null)

    try {
      const record = await createReview({
        studyId,
        decision,
        notes: notes.trim(),
        reviewer: reviewer.trim(),
      })
      setSaved(record)
      setNotes('')
      onSaved?.(record)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="card" aria-labelledby="review-title">
      <h2 id="review-title">3. Review</h2>
      <p className="muted small">
        Recording a decision logs a workflow action in the audit trail. It is
        not a clinical diagnosis.
      </p>

      <form onSubmit={handleSubmit} noValidate>
        <fieldset className="decision">
          <legend className="sr-only">Decision</legend>
          {['approve', 'reject'].map((value) => (
            <label
              key={value}
              className={`decision-option ${value}${decision === value ? ' is-selected' : ''}`}
            >
              <input
                type="radio"
                name="decision"
                value={value}
                checked={decision === value}
                onChange={() => setDecision(value)}
              />
              {value === 'approve' ? 'Approve' : 'Reject'}
            </label>
          ))}
        </fieldset>

        <label className="field">
          <span>Reviewer (optional)</span>
          <input
            type="text"
            value={reviewer}
            maxLength={100}
            onChange={(event) => setReviewer(event.target.value)}
            placeholder="Name or ID"
          />
        </label>

        <label className="field">
          <span>Notes (optional)</span>
          <textarea
            rows={3}
            value={notes}
            maxLength={NOTES_LIMIT}
            onChange={(event) => setNotes(event.target.value)}
          />
          <small className="muted">
            {notes.length}/{NOTES_LIMIT}
          </small>
        </label>

        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Saving…' : 'Save decision'}
        </button>
      </form>

      <div aria-live="polite">
        {error && <p className="alert alert-error">{error}</p>}
        {saved && (
          <p className="alert alert-success">
            Decision “{saved.decision}” recorded (review #{saved.id}).
          </p>
        )}
      </div>
    </section>
  )
}
