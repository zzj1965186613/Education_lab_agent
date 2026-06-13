import Link from "next/link";

const experiments = [
  {
    id: "exp_muon_lifetime_demo",
    title: "Muon lifetime teaching lab",
    status: "Draft",
    updated: "No API data"
  }
];

export default function ExperimentsPage() {
  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Experiments</p>
        <h1>Project list</h1>
      </section>

      <section className="list-panel">
        {experiments.map((experiment) => (
          <Link className="row-link" href={`/experiments/${experiment.id}`} key={experiment.id}>
            <span>
              <strong>{experiment.title}</strong>
              <small>{experiment.id}</small>
            </span>
            <span className="status-pill">{experiment.status}</span>
            <span className="muted">{experiment.updated}</span>
          </Link>
        ))}
      </section>
    </main>
  );
}

