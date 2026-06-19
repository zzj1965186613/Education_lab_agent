"""Analysis job repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import AnalysisJobRecord


class AnalysisJobNotFoundError(LookupError):
    """Raised when an analysis job id does not exist."""


class AnalysisJobConflictError(ValueError):
    """Raised when an analysis job id already exists."""


class AnalysisJobRepository(Protocol):
    """Storage-independent analysis job metadata repository."""

    def add(self, analysis_job: AnalysisJobRecord) -> AnalysisJobRecord:
        """Persist a new analysis job record."""

    def get(self, analysis_job_id: str) -> AnalysisJobRecord:
        """Return an analysis job by id."""

    def update(self, analysis_job: AnalysisJobRecord) -> AnalysisJobRecord:
        """Replace an existing analysis job record."""

    def find_by_job_id(self, job_id: str) -> AnalysisJobRecord | None:
        """Return an analysis job for a generic job id, if present."""

    def list_by_dataset(self, dataset_id: str) -> list[AnalysisJobRecord]:
        """List analysis jobs for a dataset."""

    def list_by_experiment(self, experiment_id: str) -> list[AnalysisJobRecord]:
        """List analysis jobs for an experiment."""


class InMemoryAnalysisJobRepository:
    """In-memory repository for unit tests and early service validation."""

    def __init__(self) -> None:
        self._analysis_jobs: dict[str, AnalysisJobRecord] = {}
        self._job_index: dict[str, str] = {}

    def add(self, analysis_job: AnalysisJobRecord) -> AnalysisJobRecord:
        if analysis_job.id in self._analysis_jobs:
            raise AnalysisJobConflictError(f"Analysis job already exists: {analysis_job.id}")

        if analysis_job.job_id in self._job_index:
            raise AnalysisJobConflictError(f"Generic job already has an analysis job: {analysis_job.job_id}")

        self._analysis_jobs[analysis_job.id] = analysis_job
        self._job_index[analysis_job.job_id] = analysis_job.id
        return analysis_job

    def get(self, analysis_job_id: str) -> AnalysisJobRecord:
        try:
            return self._analysis_jobs[analysis_job_id]
        except KeyError as exc:
            raise AnalysisJobNotFoundError(f"Analysis job not found: {analysis_job_id}") from exc

    def update(self, analysis_job: AnalysisJobRecord) -> AnalysisJobRecord:
        if analysis_job.id not in self._analysis_jobs:
            raise AnalysisJobNotFoundError(f"Analysis job not found: {analysis_job.id}")

        previous = self._analysis_jobs[analysis_job.id]
        if previous.job_id != analysis_job.job_id:
            self._job_index.pop(previous.job_id, None)
            if analysis_job.job_id in self._job_index:
                raise AnalysisJobConflictError(f"Generic job already has an analysis job: {analysis_job.job_id}")
            self._job_index[analysis_job.job_id] = analysis_job.id

        self._analysis_jobs[analysis_job.id] = analysis_job
        return analysis_job

    def find_by_job_id(self, job_id: str) -> AnalysisJobRecord | None:
        analysis_job_id = self._job_index.get(job_id)
        if analysis_job_id is None:
            return None
        return self._analysis_jobs[analysis_job_id]

    def list_by_dataset(self, dataset_id: str) -> list[AnalysisJobRecord]:
        return [
            analysis_job
            for analysis_job in self._analysis_jobs.values()
            if analysis_job.dataset_id == dataset_id
        ]

    def list_by_experiment(self, experiment_id: str) -> list[AnalysisJobRecord]:
        return [
            analysis_job
            for analysis_job in self._analysis_jobs.values()
            if analysis_job.experiment_id == experiment_id
        ]
