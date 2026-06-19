import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const frontendRoot = new URL("../", import.meta.url);
const requiredSections = [
  "objectives",
  "principles",
  "equipment",
  "procedures",
  "precautions",
  "data_processing_plan",
  "error_analysis_guidance",
  "report_outline",
  "ppt_outline"
];

async function readText(relativePath) {
  return readFile(new URL(relativePath, frontendRoot), "utf8");
}

async function readDemoProjects() {
  return JSON.parse(await readText("features/experiments/demo-projects.json"));
}

test("demo design fixture follows the TASK-206 structured design contract", async () => {
  const payload = await readDemoProjects();
  const design = payload.experiments[0].generated_design_json;

  assert.equal(design.schema_version, "experiment_design.v1");
  assert.equal(design.experiment_id, payload.experiments[0].id);
  assert.deepEqual(Object.keys(design.sections), requiredSections);
  for (const sectionKey of requiredSections) {
    assert.ok(Array.isArray(design.sections[sectionKey]), `${sectionKey} should be an array`);
    assert.ok(design.sections[sectionKey].length > 0, `${sectionKey} should be populated`);
  }
});

test("review-required generated design is backed by review-required knowledge refs", async () => {
  const payload = await readDemoProjects();
  const design = payload.experiments[0].generated_design_json;

  assert.equal(design.review_status, "draft_review_required");
  assert.ok(
    design.knowledge_refs.some((ref) => ref.status === "draft_review_required"),
    "expected at least one draft review-required knowledge ref"
  );
});

test("experiment UI pages wire project creation, design request, and structured display components", async () => {
  const experimentsPage = await readText("app/experiments/page.tsx");
  const detailPage = await readText("app/experiments/[id]/page.tsx");
  const designComponent = await readText("components/ExperimentDesignWorkspace.tsx");

  assert.match(experimentsPage, /CreateExperimentFlow/);
  assert.match(detailPage, /ExperimentDesignWorkspace/);
  assert.match(designComponent, /requestDesignGeneration/);
  assert.match(designComponent, /REQUIRED_EXPERIMENT_DESIGN_SECTIONS/);
  assert.match(designComponent, /Knowledge refs/);
  assert.match(designComponent, /Review required/);
});

test("frontend request builders preserve documented TASK-207 API endpoints", async () => {
  const featureSource = await readText("features/experiments/index.ts");

  assert.match(featureSource, /endpoint: "\/api\/v1\/experiments"/);
  assert.match(featureSource, /\/api\/v1\/experiments\/\$\{experimentId\}\/generate-design/);
  assert.match(featureSource, /"Idempotency-Key"/);
  assert.match(featureSource, /prompt_options/);
  assert.match(featureSource, /teaching_level/);
  assert.match(featureSource, /template_version/);
});
