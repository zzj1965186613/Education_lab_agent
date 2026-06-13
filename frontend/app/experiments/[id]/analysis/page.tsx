type PageProps = {
  params: {
    id: string;
  };
};

export default function AnalysisPage({ params }: PageProps) {
  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Analysis</p>
        <h1>{params.id}</h1>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Fit review</h2>
          <span className="status-pill">Awaiting result</span>
        </div>
        <div className="analysis-grid">
          <div className="metric-tile">
            <span>Lifetime</span>
            <strong>--</strong>
          </div>
          <div className="metric-tile">
            <span>Uncertainty</span>
            <strong>--</strong>
          </div>
          <div className="metric-tile">
            <span>Reduced chi-square</span>
            <strong>--</strong>
          </div>
        </div>
      </section>
    </main>
  );
}

