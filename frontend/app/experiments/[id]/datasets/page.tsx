type PageProps = {
  params: {
    id: string;
  };
};

export default function DatasetPage({ params }: PageProps) {
  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Dataset</p>
        <h1>{params.id}</h1>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>CSV intake</h2>
          <span className="status-pill">Shell</span>
        </div>
        <div className="upload-zone">Dataset upload target</div>
      </section>
    </main>
  );
}

