type PageProps = {
  params: {
    id: string;
  };
};

export default function ReportsPage({ params }: PageProps) {
  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Report</p>
        <h1>{params.id}</h1>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Report exports</h2>
          <span className="status-pill">Not generated</span>
        </div>
        <div className="artifact-grid">
          <div className="artifact-card">DOCX</div>
          <div className="artifact-card">PDF</div>
          <div className="artifact-card">Content JSON</div>
        </div>
      </section>
    </main>
  );
}

