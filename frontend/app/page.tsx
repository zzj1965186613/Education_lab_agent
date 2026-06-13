import { ProjectSummaryPlaceholder } from "@/components/ProjectSummaryPlaceholder";
import { WorkflowCard } from "@/components/WorkflowCard";

const workflow = [
  { label: "Design", status: "Ready" },
  { label: "Dataset", status: "Pending" },
  { label: "Analysis", status: "Pending" },
  { label: "Report", status: "Pending" },
  { label: "PPT", status: "Pending" }
];

export default function HomePage() {
  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Workspace</p>
        <h1>Muon lifetime teaching lab</h1>
      </section>

      <section className="workspace-grid">
        <ProjectSummaryPlaceholder />
        <div className="panel">
          <div className="panel-header">
            <h2>MVP flow</h2>
          </div>
          <div className="workflow-strip">
            {workflow.map((item) => (
              <WorkflowCard key={item.label} label={item.label} status={item.status} />
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}

