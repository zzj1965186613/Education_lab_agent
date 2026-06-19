import {
  buildAnalysisResultRequest,
  formatAnalysisNumber,
  type AnalysisResultReviewResponse,
  type FitParameter
} from "@/features/analysis";

type AnalysisResultReviewProps = {
  experimentId: string;
  review: AnalysisResultReviewResponse | null;
};

const fitParameterLabels: Record<string, string> = {
  amplitude: "Amplitude",
  lifetime: "Lifetime",
  background: "Background"
};

export function AnalysisResultReview({ experimentId, review }: AnalysisResultReviewProps) {
  if (review === null) {
    return (
      <main className="page-stack">
        <section className="page-heading">
          <p className="eyebrow">Analysis</p>
          <h1>{experimentId}</h1>
        </section>
        <section className="empty-state">
          <h2>No persisted result</h2>
          <span>Analysis review displays stored `analysis_result_json` only after a succeeded job.</span>
        </section>
      </main>
    );
  }

  const result = review.analysis_result_json;
  const histogram = result.histogram;
  const fit = result.fit;
  const fitQuality = result.fit_quality;
  const resultRequest = buildAnalysisResultRequest(review.analysis_job.analysis_job_id);

  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Analysis result</p>
        <h1>{review.analysis_job.analysis_job_id}</h1>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Review summary</h2>
          <span className="status-pill">{result.status}</span>
        </div>
        <div className="analysis-grid">
          <div className="metric-tile">
            <span>Lifetime</span>
            <strong>
              {formatAnalysisNumber(fit.lifetime.value)} {fit.lifetime.unit}
            </strong>
          </div>
          <div className="metric-tile">
            <span>95% confidence interval</span>
            <strong>{formatConfidenceInterval(fit.lifetime)}</strong>
          </div>
          <div className="metric-tile">
            <span>Reduced chi-square</span>
            <strong>{formatAnalysisNumber(fitQuality.reduced_chi_square)}</strong>
          </div>
        </div>
      </section>

      <section className="analysis-review-grid">
        <section className="panel">
          <div className="panel-header">
            <h2>Fit parameters</h2>
            <span className="status-pill">{fit.model}</span>
          </div>
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Parameter</th>
                  <th>Value</th>
                  <th>Std. error</th>
                  <th>Unit</th>
                  <th>Confidence interval</th>
                </tr>
              </thead>
              <tbody>
                {fit.parameter_order.map((parameterName) => {
                  const parameter = fit[parameterName as keyof typeof fit] as FitParameter;
                  return (
                    <tr key={parameterName}>
                      <td>{fitParameterLabels[parameterName] ?? parameterName}</td>
                      <td>{formatAnalysisNumber(parameter.value)}</td>
                      <td>{formatAnalysisNumber(parameter.standard_error)}</td>
                      <td>{parameter.unit}</td>
                      <td>{formatConfidenceInterval(parameter)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <h2>Fit quality</h2>
            <span className="status-pill">{fitQuality.fit_quality_label}</span>
          </div>
          <dl className="detail-list">
            <div>
              <dt>Chi-square</dt>
              <dd>{formatAnalysisNumber(fitQuality.chi_square)}</dd>
            </div>
            <div>
              <dt>Degrees of freedom</dt>
              <dd>{fitQuality.degrees_of_freedom}</dd>
            </div>
            <div>
              <dt>Diagnostics</dt>
              <dd>{fitQuality.diagnostic_codes.join(", ")}</dd>
            </div>
            <div>
              <dt>API request</dt>
              <dd>
                {resultRequest.method} {resultRequest.endpoint}
              </dd>
            </div>
          </dl>
        </section>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Histogram</h2>
          <span className="status-pill">{histogram.source_format}</span>
        </div>
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>Bin start (us)</th>
                <th>Bin end (us)</th>
                <th>Center (us)</th>
                <th>Count</th>
              </tr>
            </thead>
            <tbody>
              {histogram.counts.map((count, index) => (
                <tr key={`${histogram.bin_starts_us[index]}-${index}`}>
                  <td>{formatAnalysisNumber(histogram.bin_starts_us[index])}</td>
                  <td>{formatAnalysisNumber(histogram.bin_ends_us[index])}</td>
                  <td>{formatAnalysisNumber(histogram.bin_centers_us[index])}</td>
                  <td>{formatAnalysisNumber(count, 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Residuals</h2>
          <span className="status-pill">{result.diagnostic_codes.join(", ")}</span>
        </div>
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>Bin center (us)</th>
                <th>Observed</th>
                <th>Fitted</th>
                <th>Residual</th>
                <th>Normalized residual</th>
              </tr>
            </thead>
            <tbody>
              {result.residuals.map((residual, index) => (
                <tr key={`${histogram.bin_centers_us[index]}-${index}`}>
                  <td>{formatAnalysisNumber(histogram.bin_centers_us[index])}</td>
                  <td>{formatAnalysisNumber(histogram.counts[index], 0)}</td>
                  <td>{formatAnalysisNumber(result.fitted_counts[index])}</td>
                  <td>{formatAnalysisNumber(residual)}</td>
                  <td>{formatAnalysisNumber(result.normalized_residuals[index])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Chart artifacts</h2>
          <span className="status-pill">{review.chart_artifacts.length} linked</span>
        </div>
        <div className="artifact-grid">
          {review.chart_artifacts.map((artifact) => (
            <article className="artifact-card" key={artifact.artifact_id}>
              <strong>{artifact.filename}</strong>
              <span>{artifact.artifact_type}</span>
              <span>{artifact.content_type}</span>
              <span>{artifact.storage_uri}</span>
              <span>checksum: {artifact.checksum_sha256}</span>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}

function formatConfidenceInterval(parameter: FitParameter): string {
  const interval = parameter.confidence_interval_95 ?? parameter.confidence_interval;
  if (!interval || interval.length !== 2) {
    return "--";
  }

  return `${formatAnalysisNumber(interval[0])} to ${formatAnalysisNumber(interval[1])} ${parameter.unit}`;
}
