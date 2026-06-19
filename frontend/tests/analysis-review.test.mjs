import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const frontendRoot = new URL("../", import.meta.url);

async function readText(relativePath) {
  return readFile(new URL(relativePath, frontendRoot), "utf8");
}

async function readAnalysisFixture() {
  return JSON.parse(await readText("features/analysis/demo-analysis-result.json"));
}

test("analysis review fixture follows the persisted TASK-307 API response shape", async () => {
  const payload = await readAnalysisFixture();
  const review = payload.analysis_results[0];
  const result = review.analysis_result_json;

  assert.equal(review.schema_version, "analysis_result_review.v1");
  assert.equal(review.result_artifact.artifact_type, "analysis_result_json");
  assert.equal(review.chart_artifacts[0].artifact_type, "chart_svg");
  assert.ok(Array.isArray(result.histogram.counts));
  assert.ok(Array.isArray(result.fit.parameter_order));
  assert.ok(Array.isArray(result.residuals));
  assert.ok(Array.isArray(result.normalized_residuals));
  assert.ok(Array.isArray(result.fitted_counts));
  assert.ok(result.fit.lifetime.confidence_interval_95.length === 2);
  assert.equal(result.fit_quality.diagnostic_codes[0], "OK");
});

test("analysis review UI is wired to the result endpoint and persisted response fields", async () => {
  const featureSource = await readText("features/analysis/index.ts");
  const pageSource = await readText("app/experiments/[id]/analysis/page.tsx");
  const componentSource = await readText("components/AnalysisResultReview.tsx");

  assert.match(featureSource, /\/api\/v1\/analysis-jobs\/\$\{analysisJobId\}\/result/);
  assert.match(pageSource, /getAnalysisResultReviewForExperiment/);
  assert.match(pageSource, /AnalysisResultReview/);
  assert.match(componentSource, /analysis_result_json/);
  assert.match(componentSource, /chart_artifacts/);
  assert.match(componentSource, /confidence_interval_95/);
  assert.match(componentSource, /normalized_residuals/);

  assert.doesNotMatch(componentSource, /Math\.(exp|log|sqrt|pow)/);
  assert.doesNotMatch(componentSource, /reduce\(/);
  assert.doesNotMatch(componentSource, /chiSquare|reducedChiSquare|curveFit|leastSquares/);
});
