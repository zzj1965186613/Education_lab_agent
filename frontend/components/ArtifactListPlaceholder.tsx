const artifacts = ["Design JSON", "Analysis JSON", "Report PDF", "PPTX"];

export function ArtifactListPlaceholder() {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Artifacts</h2>
        <span className="status-pill">Empty</span>
      </div>
      <div className="artifact-grid">
        {artifacts.map((artifact) => (
          <div className="artifact-card" key={artifact}>
            {artifact}
          </div>
        ))}
      </div>
    </section>
  );
}

