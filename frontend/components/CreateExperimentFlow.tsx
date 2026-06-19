"use client";

import Link from "next/link";
import { FormEvent, useMemo, useState } from "react";

import {
  createExperimentDraft,
  formatExperimentStatus,
  isReviewRequired,
  listExperimentSummaries,
  type ExperimentSummary
} from "@/features/experiments";

export function CreateExperimentFlow() {
  const initialProjects = useMemo(() => listExperimentSummaries(), []);
  const [projects, setProjects] = useState<ExperimentSummary[]>(initialProjects);
  const [title, setTitle] = useState("Muon lifetime teaching lab");
  const [inputPrompt, setInputPrompt] = useState(
    "Create an undergraduate teaching design for measuring the muon lifetime with detector timing data."
  );

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const project = createExperimentDraft({
      title,
      input_prompt: inputPrompt
    });

    setProjects((current) => [
      {
        id: project.id,
        title: project.title,
        status: project.status,
        updated_at: project.updated_at,
        review_status: null
      },
      ...current.filter((item) => item.id !== project.id)
    ]);
  }

  return (
    <section className="workspace-grid">
      <div className="panel">
        <div className="panel-header">
          <h2>Create experiment project</h2>
          <span className="status-pill">Muon lifetime</span>
        </div>

        <form className="form-grid" onSubmit={handleSubmit}>
          <label>
            <span>Title</span>
            <input value={title} onChange={(event) => setTitle(event.target.value)} required />
          </label>
          <label>
            <span>Prompt</span>
            <textarea
              value={inputPrompt}
              onChange={(event) => setInputPrompt(event.target.value)}
              required
              rows={5}
            />
          </label>
          <div className="form-actions">
            <button type="submit">Create project</button>
          </div>
        </form>

      </div>

      <div className="list-panel">
        {projects.map((experiment) => (
          <Link className="row-link" href={`/experiments/${experiment.id}`} key={experiment.id}>
            <span>
              <strong>{experiment.title}</strong>
              <small>{experiment.id}</small>
            </span>
            <span className={isReviewRequired(experiment.review_status) ? "status-pill warn" : "status-pill"}>
              {isReviewRequired(experiment.review_status) ? "Review required" : formatExperimentStatus(experiment.status)}
            </span>
            <span className="muted">{new Date(experiment.updated_at).toLocaleDateString()}</span>
          </Link>
        ))}
      </div>
    </section>
  );
}
