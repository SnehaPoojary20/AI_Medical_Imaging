function percent(score) {
  return `${(score * 100).toFixed(1)}%`
}

export default function ResultPanel({ analysis }) {
  return (
    <section className="card" aria-labelledby="result-title">
      <h2 id="result-title">2. Model output</h2>

      <p className="eyebrow">Highest-scoring output</p>
      <p className="result-label">{analysis.prediction}</p>
      <p className="muted small">
        Model score {percent(analysis.confidence)} — an uncalibrated score,
        not the probability that the condition is present.
      </p>

      <h3>Top outputs</h3>
      <ul className="findings">
        {analysis.findings.map((finding) => (
          <li key={finding.label}>
            <span className="finding-name">{finding.label}</span>
            <span
              className="bar"
              role="img"
              aria-label={`${finding.label}: ${percent(finding.score)}`}
            >
              <span
                className="bar-fill"
                style={{ width: `${Math.max(finding.score * 100, 1)}%` }}
              />
            </span>
            <span className="finding-score">{percent(finding.score)}</span>
          </li>
        ))}
      </ul>

      <dl className="meta">
        <div>
          <dt>Model</dt>
          <dd>{analysis.model_name}</dd>
        </div>
        <div>
          <dt>Study ID</dt>
          <dd className="mono">{analysis.study_id}</dd>
        </div>
      </dl>

      <p className="notice">{analysis.disclaimer}</p>
    </section>
  )
}
