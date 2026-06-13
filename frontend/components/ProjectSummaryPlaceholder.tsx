type ProjectSummaryPlaceholderProps = {
  projectId?: string;
};

const summaryItems = [
  { label: "Experiment", value: "Muon lifetime" },
  { label: "Dataset", value: "Not uploaded" },
  { label: "Artifacts", value: "0 available" }
];

export function ProjectSummaryPlaceholder({ projectId }: ProjectSummaryPlaceholderProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Project summary</h2>
        <span className="status-pill">Draft</span>
      </div>
      <div className="summary-grid">
        {summaryItems.map((item) => (
          <div className="metric-tile" key={item.label}>
            <span>{item.label}</span>
            <strong>{item.value}</strong>
          </div>
        ))}
      </div>
      {projectId ? <p className="muted">Project ID: {projectId}</p> : null}
    </section>
  );
}

