"""Dataset repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import DatasetMetadata


class DatasetNotFoundError(LookupError):
    """Raised when a dataset id does not exist."""


class DatasetConflictError(ValueError):
    """Raised when a dataset id already exists."""


class DatasetRepository(Protocol):
    """Storage-independent dataset metadata repository."""

    def add(self, dataset: DatasetMetadata) -> DatasetMetadata:
        """Persist a new dataset record."""

    def get(self, dataset_id: str) -> DatasetMetadata:
        """Return a dataset by id."""

    def update(self, dataset: DatasetMetadata) -> DatasetMetadata:
        """Replace an existing dataset record."""

    def list_by_experiment(self, experiment_id: str) -> list[DatasetMetadata]:
        """List datasets owned by an experiment."""


class InMemoryDatasetRepository:
    """In-memory repository for unit tests and early API validation."""

    def __init__(self) -> None:
        self._datasets: dict[str, DatasetMetadata] = {}

    def add(self, dataset: DatasetMetadata) -> DatasetMetadata:
        if dataset.id in self._datasets:
            raise DatasetConflictError(f"Dataset already exists: {dataset.id}")

        self._datasets[dataset.id] = dataset
        return dataset

    def get(self, dataset_id: str) -> DatasetMetadata:
        try:
            return self._datasets[dataset_id]
        except KeyError as exc:
            raise DatasetNotFoundError(f"Dataset not found: {dataset_id}") from exc

    def update(self, dataset: DatasetMetadata) -> DatasetMetadata:
        if dataset.id not in self._datasets:
            raise DatasetNotFoundError(f"Dataset not found: {dataset.id}")

        self._datasets[dataset.id] = dataset
        return dataset

    def list_by_experiment(self, experiment_id: str) -> list[DatasetMetadata]:
        return [
            dataset
            for dataset in self._datasets.values()
            if dataset.experiment_id == experiment_id
        ]
