import { ExperimentDesignWorkspace } from "@/components/ExperimentDesignWorkspace";
import { getExperimentWorkspace } from "@/features/experiments";

type PageProps = {
  params: {
    id: string;
  };
};

export default function ExperimentDetailPage({ params }: PageProps) {
  const project = getExperimentWorkspace(params.id);

  return <ExperimentDesignWorkspace initialProject={project} />;
}
