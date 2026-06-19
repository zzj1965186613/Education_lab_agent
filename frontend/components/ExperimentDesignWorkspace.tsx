"use client";

import { FormEvent, useState } from "react";

import {
  EXPERIMENT_DESIGN_SECTION_LABELS,
  REQUIRED_EXPERIMENT_DESIGN_SECTIONS,
  formatExperimentStatus,
  isReviewRequired,
  requestDesignGeneration,
  type DesignJobSummary,
  type ExperimentProject,
  type GenerateDesignInput,
  type KnowledgeRef
} from "@/features/experiments";

type ExperimentDesignWorkspaceProps = {
  initialProject: ExperimentProject;
};

const defaultDesignInput: GenerateDesignInput = {
  teaching_level: "undergraduate",
  language: "en",
  template_version: "mvp-design-v1",
  prompt_options: {
    emphasis: "teaching objectives, safety, analysis planning"
  }
};

export function ExperimentDesignWorkspace({ initialProject }: ExperimentDesignWorkspaceProps) {
  const [project, setProject] = useState(initialProject);
  const [teachingLevel, setTeachingLevel] = useState(defaultDesignInput.teaching_level);
  const [language, setLanguage] = useState(defaultDesignInput.language);
  const [templateVersion, setTemplateVersion] = useState(defaultDesignInput.template_version);
  const [lastJob, setLastJob] = useState<DesignJobSummary | null>(null);

  const design = project.generated_design_json;
  const reviewRequired = isReviewRequired(design?.review_status);

  function handleRequestDesign(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const job = requestDesignGeneration(project.id, {
      teaching_level: teachingLevel,
      language,
      template_version: templateVersion,
      prompt_options: defaultDesignInput.prompt_options
    });

    setLastJob(job);
    setProject((current) => ({
      ...current,
      status: current.generated_design_json ? current.status : "generating_design",
      updated_at: job.requested_at
    }));
  }

  return (
    <main className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">Experiment</p>
        <h1>{project.title}</h1>
      </section>

      <section className="workspace-grid">
        <div className="panel">
          <div className="panel-header">
            <h2>Project</h2>
            <span className={reviewRequired ? "status-pill warn" : "status-pill"}>
              {reviewRequired ? "Review required" : formatExperimentStatus(project.status)}
            </span>
          </div>
          <dl className="detail-list">
            <div>
              <dt>Project ID</dt>
              <dd>{project.id}</dd>
            </div>
            <div>
              <dt>Type</dt>
              <dd>{project.experiment_type}</dd>
            </div>
            <div>
              <dt>Prompt</dt>
              <dd>{project.input_prompt}</dd>
            </div>
          </dl>
        </div>

        <div className="panel">
          <div className="panel-header">
            <h2>Design request</h2>
            {lastJob ? <span className="status-pill">{lastJob.status}</span> : null}
          </div>
          <form className="form-grid compact" onSubmit={handleRequestDesign}>
            <label>
              <span>Teaching level</span>
              <select value={teachingLevel} onChange={(event) => setTeachingLevel(event.target.value)}>
                <option value="undergraduate">Undergraduate</option>
                <option value="high_school">High school</option>
                <option value="graduate">Graduate</option>
              </select>
            </label>
            <label>
              <span>Language</span>
              <select value={language} onChange={(event) => setLanguage(event.target.value)}>
                <option value="en">English</option>
                <option value="zh-CN">Chinese</option>
              </select>
            </label>
            <label>
              <span>Template</span>
              <input value={templateVersion} onChange={(event) => setTemplateVersion(event.target.value)} />
            </label>
            <div className="form-actions">
              <button type="submit">Request design</button>
            </div>
          </form>
        </div>
      </section>

      {design ? (
        <>
          {reviewRequired ? (
            <section className="review-banner" role="status">
              <strong>Review required</strong>
              <span>review_status: {design.review_status}</span>
            </section>
          ) : null}

          <section className="design-section-grid" aria-label="Structured experiment design">
            {REQUIRED_EXPERIMENT_DESIGN_SECTIONS.map((sectionKey) => (
              <article className="design-section" key={sectionKey}>
                <h2>{EXPERIMENT_DESIGN_SECTION_LABELS[sectionKey]}</h2>
                <ol>
                  {design.sections[sectionKey].map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ol>
              </article>
            ))}
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Knowledge refs</h2>
              <span className={reviewRequired ? "status-pill warn" : "status-pill"}>{design.review_status}</span>
            </div>
            <div className="knowledge-ref-list">
              {design.knowledge_refs.map((ref) => (
                <KnowledgeRefRow key={ref.knowledge_chunk_id} refItem={ref} />
              ))}
            </div>
          </section>
        </>
      ) : (
        <section className="empty-state">
          <h2>No design content</h2>
          <span>{formatExperimentStatus(project.status)}</span>
        </section>
      )}
    </main>
  );
}

function KnowledgeRefRow({ refItem }: { refItem: KnowledgeRef }) {
  const status = refItem.status ?? refItem.review_status ?? "approved";

  return (
    <article className="knowledge-ref-row">
      <div>
        <strong>{refItem.citation_label ?? refItem.section_title}</strong>
        <span>{refItem.source_path}</span>
      </div>
      <span>{refItem.section_title}</span>
      <span>{refItem.version}</span>
      <span className={isReviewRequired(status) ? "status-pill warn" : "status-pill"}>
        {isReviewRequired(status) ? "Review required" : status}
      </span>
    </article>
  );
}
