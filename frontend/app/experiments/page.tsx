import { CreateExperimentFlow } from "@/components/CreateExperimentFlow";

export default function ExperimentsPage() {
  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Experiments</p>
        <h1>Project list</h1>
      </section>

      <CreateExperimentFlow />
    </main>
  );
}
