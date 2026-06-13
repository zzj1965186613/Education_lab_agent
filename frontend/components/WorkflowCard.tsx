type WorkflowCardProps = {
  label: string;
  status: string;
};

export function WorkflowCard({ label, status }: WorkflowCardProps) {
  return (
    <div className="workflow-card">
      <span>{label}</span>
      <strong>{status}</strong>
    </div>
  );
}

