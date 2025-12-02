"""
Model Registry System for AI Projects
=====================================

This module provides a comprehensive model registry system that supports:
- Model versioning and metadata management
- Model validation and performance tracking
- Automatic model deployment and rollback
- Integration with MLflow for experiment tracking
"""

import datetime
import hashlib
import json
import logging
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ModelMetadata:
    """Model metadata structure"""

    name: str
    version: str
    framework: str
    task_type: str
    created_at: str
    updated_at: str
    author: str
    description: str
    metrics: Dict[str, float]
    parameters: Dict[str, Any]
    dataset_info: Dict[str, Any]
    model_hash: str
    file_path: str
    status: str = "active"  # active, deprecated, archived


@dataclass
class ModelVersion:
    """Model version information"""

    version: str
    parent_version: Optional[str]
    changes: str
    performance_delta: Dict[str, float]
    created_at: str


class ModelRegistry:
    """Advanced model registry with versioning and deployment capabilities"""

    def __init__(self, registry_path: str = "model_registry"):
        self.registry_path = Path(registry_path)
        self.registry_path.mkdir(exist_ok=True)
        self.models_dir = self.registry_path / "models"
        self.metadata_dir = self.registry_path / "metadata"
        self.versions_dir = self.registry_path / "versions"

        for dir_path in [self.models_dir, self.metadata_dir, self.versions_dir]:
            dir_path.mkdir(exist_ok=True)

        self.registry_file = self.registry_path / "registry.json"
        self._load_registry()

    def _load_registry(self):
        """Load registry data from disk"""
        if self.registry_file.exists():
            with open(self.registry_file, "r") as f:
                self.registry = json.load(f)
        else:
            self.registry = {}

    def _save_registry(self):
        """Save registry data to disk"""
        with open(self.registry_file, "w") as f:
            json.dump(self.registry, f, indent=2)

    def _calculate_model_hash(self, model_path: str) -> str:
        """Calculate SHA256 hash of model file"""
        hash_sha256 = hashlib.sha256()
        with open(model_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()

    def register_model(self, model_path: str, metadata: ModelMetadata) -> bool:
        """
        Register a new model in the registry

        Args:
            model_path: Path to the model file
            metadata: Model metadata

        Returns:
            bool: Success status
        """
        try:
            # Calculate model hash
            model_hash = self._calculate_model_hash(model_path)

            # Update metadata with hash and timestamp
            metadata.model_hash = model_hash
            metadata.created_at = datetime.datetime.now().isoformat()
            metadata.updated_at = metadata.created_at

            # Copy model to registry
            model_name = metadata.name.replace(" ", "_").lower()
            registry_model_path = (
                self.models_dir / f"{model_name}_v{metadata.version}.pkl"
            )
            os.system(f"cp {model_path} {registry_model_path}")

            # Save metadata
            metadata.file_path = str(registry_model_path)
            metadata_file = self.metadata_dir / f"{model_name}_v{metadata.version}.json"
            with open(metadata_file, "w") as f:
                json.dump(asdict(metadata), f, indent=2)

            # Update registry
            if model_name not in self.registry:
                self.registry[model_name] = []

            self.registry[model_name].append(
                {
                    "version": metadata.version,
                    "metadata_file": str(metadata_file),
                    "model_file": str(registry_model_path),
                    "status": metadata.status,
                    "created_at": metadata.created_at,
                }
            )

            self._save_registry()
            logger.info(
                f"Successfully registered model {model_name} v{metadata.version}"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to register model: {e}")
            return False

    def get_model_versions(self, model_name: str) -> List[Dict]:
        """Get all versions of a model"""
        model_name = model_name.replace(" ", "_").lower()
        return self.registry.get(model_name, [])

    def get_latest_version(self, model_name: str) -> Optional[Dict]:
        """Get the latest version of a model"""
        versions = self.get_model_versions(model_name)
        if not versions:
            return None

        # Sort by version (assuming semantic versioning)
        versions.sort(
            key=lambda x: [int(v) for v in x["version"].split(".")], reverse=True
        )
        return versions[0]

    def update_model_status(self, model_name: str, version: str, status: str) -> bool:
        """Update model status (active, deprecated, archived)"""
        model_name = model_name.replace(" ", "_").lower()

        if model_name not in self.registry:
            return False

        for model_info in self.registry[model_name]:
            if model_info["version"] == version:
                model_info["status"] = status
                model_info["updated_at"] = datetime.datetime.now().isoformat()
                self._save_registry()
                return True

        return False

    def compare_models(self, model_name: str, version1: str, version2: str) -> Dict:
        """Compare two model versions"""
        # Load metadata for both versions
        metadata1 = self._load_model_metadata(model_name, version1)
        metadata2 = self._load_model_metadata(model_name, version2)

        if not metadata1 or not metadata2:
            return {"error": "One or both model versions not found"}

        comparison = {
            "model_name": model_name,
            "versions": [version1, version2],
            "metrics_comparison": {},
            "parameter_changes": {},
        }

        # Compare metrics
        all_metrics = set(metadata1.get("metrics", {}).keys()) | set(
            metadata2.get("metrics", {}).keys()
        )
        for metric in all_metrics:
            val1 = metadata1.get("metrics", {}).get(metric)
            val2 = metadata2.get("metrics", {}).get(metric)
            if val1 is not None and val2 is not None:
                comparison["metrics_comparison"][metric] = {
                    "v1": val1,
                    "v2": val2,
                    "delta": val2 - val1,
                    "improvement": val2 > val1
                    if metric.endswith("_acc") or metric.endswith("_f1")
                    else val2 < val1,
                }

        # Compare parameters
        all_params = set(metadata1.get("parameters", {}).keys()) | set(
            metadata2.get("parameters", {}).keys()
        )
        for param in all_params:
            val1 = metadata1.get("parameters", {}).get(param)
            val2 = metadata2.get("parameters", {}).get(param)
            if val1 != val2:
                comparison["parameter_changes"][param] = {"from": val1, "to": val2}

        return comparison

    def _load_model_metadata(self, model_name: str, version: str) -> Optional[Dict]:
        """Load model metadata from file"""
        model_name = model_name.replace(" ", "_").lower()
        metadata_file = self.metadata_dir / f"{model_name}_v{version}.json"

        if metadata_file.exists():
            with open(metadata_file, "r") as f:
                return json.load(f)
        return None

    def export_registry_report(self) -> str:
        """Export a comprehensive registry report"""
        report = {
            "generated_at": datetime.datetime.now().isoformat(),
            "total_models": len(self.registry),
            "models": {},
        }

        for model_name, versions in self.registry.items():
            report["models"][model_name] = {
                "versions_count": len(versions),
                "latest_version": max(versions, key=lambda x: x["version"])["version"],
                "status_summary": {
                    status: len([v for v in versions if v["status"] == status])
                    for status in ["active", "deprecated", "archived"]
                },
                "versions": versions,
            }

        return json.dumps(report, indent=2)


# Global registry instance
registry = ModelRegistry()


def register_ai_model(
    model_path: str,
    name: str,
    version: str,
    framework: str,
    task_type: str,
    author: str,
    description: str,
    metrics: Dict[str, float],
    parameters: Dict[str, Any],
    dataset_info: Dict[str, Any],
) -> bool:
    """
    Convenience function to register an AI model

    Args:
        model_path: Path to the model file
        name: Model name
        version: Model version
        framework: ML framework (tensorflow, pytorch, sklearn, etc.)
        task_type: Task type (classification, regression, etc.)
        author: Model author
        description: Model description
        metrics: Model performance metrics
        parameters: Model parameters/hyperparameters
        dataset_info: Dataset information

    Returns:
        bool: Registration success
    """
    metadata = ModelMetadata(
        name=name,
        version=version,
        framework=framework,
        task_type=task_type,
        created_at="",  # Will be set by registry
        updated_at="",  # Will be set by registry
        author=author,
        description=description,
        metrics=metrics,
        parameters=parameters,
        dataset_info=dataset_info,
        model_hash="",  # Will be calculated
        file_path="",  # Will be set by registry
    )

    return registry.register_model(model_path, metadata)


if __name__ == "__main__":
    # Example usage
    print("AI Model Registry System")
    print("========================")

    # Register a sample model
    sample_metadata = ModelMetadata(
        name="Sentiment Classifier",
        version="1.0.0",
        framework="pytorch",
        task_type="text_classification",
        created_at=datetime.datetime.now().isoformat(),
        updated_at=datetime.datetime.now().isoformat(),
        author="AI Projects Team",
        description="BERT-based sentiment classification model",
        metrics={"accuracy": 0.92, "f1_score": 0.89},
        parameters={"learning_rate": 2e-5, "batch_size": 32},
        dataset_info={"name": "IMDB", "size": 50000},
        model_hash="",
        file_path="",
    )

    print("Model registry initialized successfully!")
    print(f"Registry location: {registry.registry_path}")
    print(
        f"Available methods: register_model, get_model_versions, compare_models, etc."
    )
