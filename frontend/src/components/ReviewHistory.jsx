function formatDate(value) {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString()
}

export default function ReviewHistory({ reviews, loading, error, onRefresh }) {
  return (
    <section className="card history" aria-labelledby="history-title">
      <div className="history-header">
        <h2 id="history-title">Review history</h2>
        <button
          type="button"
          className="btn btn-secondary btn-small"
          onClick={onRefresh}
          disabled={loading}
        >
          {loading ? 'Loading…' : 'Refresh'}
        </button>
      </div>

      {error && <p className="alert alert-error">{error}</p>}

      {!error && reviews.length === 0 && !loading && (
        <p className="muted">No reviews recorded yet.</p>
      )}

      {reviews.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th scope="col">When</th>
                <th scope="col">Study</th>
                <th scope="col">Model output</th>
                <th scope="col">Decision</th>
                <th scope="col">Reviewer</th>
                <th scope="col">Notes</th>
              </tr>
            </thead>
            <tbody>
              {reviews.map((review) => (
                <tr key={review.id}>
                  <td>{formatDate(review.created_at)}</td>
                  <td className="mono" title={review.study_id}>
                    {review.study_id.slice(0, 8)}
                  </td>
                  <td>
                    {review.model_prediction
                      ? `${review.model_prediction} (${(review.model_confidence * 100).toFixed(0)}%)`
                      : '—'}
                  </td>
                  <td>
                    <span className={`badge badge-${review.decision}`}>
                      {review.decision}
                    </span>
                  </td>
                  <td>{review.reviewer || '—'}</td>
                  <td className="notes-cell">{review.notes || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
