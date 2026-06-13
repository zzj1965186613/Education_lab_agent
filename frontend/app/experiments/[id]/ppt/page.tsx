type PageProps = {
  params: {
    id: string;
  };
};

export default function PptPage({ params }: PageProps) {
  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">PPT</p>
        <h1>{params.id}</h1>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Courseware package</h2>
          <span className="status-pill">Not generated</span>
        </div>
        <div className="slide-strip">
          <span>Title</span>
          <span>Objectives</span>
          <span>Analysis</span>
          <span>Discussion</span>
        </div>
      </section>
    </main>
  );
}

