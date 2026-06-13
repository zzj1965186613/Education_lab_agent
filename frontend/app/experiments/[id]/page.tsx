import { ArtifactListPlaceholder } from "@/components/ArtifactListPlaceholder";
import { ProjectSummaryPlaceholder } from "@/components/ProjectSummaryPlaceholder";

type PageProps = {
  params: {
    id: string;
  };
};

export default function ExperimentDetailPage({ params }: PageProps) {
  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Experiment</p>
        <h1>{params.id}</h1>
      </section>

      <section className="workspace-grid">
        <ProjectSummaryPlaceholder projectId={params.id} />
        <ArtifactListPlaceholder />
      </section>
    </main>
  );
}

