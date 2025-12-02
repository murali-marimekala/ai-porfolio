"""
Experiment Tracking System
==========================

Advanced experiment tracking with MLflow integration, automated logging,
and performance analysis capabilities.
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

# Optional imports with fallbacks
try:
    import mlflow
    import mlflow.pytorch
    import mlflow.sklearn
    import mlflow.tensorflow

    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False
    print("Warning: MLflow not available. Install with: pip install mlflow")

try:
    import matplotlib.pyplot as plt
    import seaborn as sns

    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print(
        "Warning: Matplotlib not available. Install with: pip install matplotlib seaborn"
    )

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ExperimentTracker:
    """Advanced experiment tracking system with MLflow integration"""

    def __init__(
        self,
        experiment_name: str = "ai_projects_experiments",
        tracking_uri: str = "file:./mlruns",
    ):
        """
        Initialize experiment tracker

        Args:
            experiment_name: Name of the MLflow experiment
            tracking_uri: MLflow tracking URI
        """
        self.experiment_name = experiment_name
        self.tracking_uri = tracking_uri

        if MLFLOW_AVAILABLE:
            # Set MLflow tracking URI
            mlflow.set_tracking_uri(tracking_uri)
            mlflow.set_experiment(experiment_name)
        else:
            logger.warning("MLflow not available - experiment tracking disabled")

        # Create results directory
        self.results_dir = Path("experiment_results")
        self.results_dir.mkdir(exist_ok=True)

        logger.info(f"Experiment tracker initialized: {experiment_name}")

    def start_experiment(
        self, run_name: str, tags: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Start a new MLflow run

        Args:
            run_name: Name for this run
            tags: Additional tags for the run

        Returns:
            str: Run ID
        """
        if not MLFLOW_AVAILABLE:
            logger.warning("MLflow not available - cannot start experiment")
            return "mock_run_id"

        mlflow.start_run(run_name=run_name)

        if tags:
            for key, value in tags.items():
                mlflow.set_tag(key, value)

        run_id = mlflow.active_run().info.run_id
        logger.info(f"Started experiment run: {run_name} (ID: {run_id})")
        return run_id

    def log_parameters(self, params: Dict[str, Any]):
        """Log experiment parameters"""
        if not MLFLOW_AVAILABLE:
            logger.debug(f"Mock logging parameters: {list(params.keys())}")
            return

        for key, value in params.items():
            mlflow.log_param(key, value)
        logger.info(f"Logged {len(params)} parameters")

    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None):
        """Log experiment metrics"""
        if not MLFLOW_AVAILABLE:
            logger.debug(f"Mock logging metrics: {list(metrics.keys())}")
            return

        for key, value in metrics.items():
            if step is not None:
                mlflow.log_metric(key, value, step=step)
            else:
                mlflow.log_metric(key, value)
        logger.info(f"Logged {len(metrics)} metrics")

    def log_model(self, model, model_name: str, framework: str = "auto"):
        """
        Log model to MLflow

        Args:
            model: The trained model object
            model_name: Name for the model
            framework: ML framework (pytorch, sklearn, tensorflow, auto)
        """
        if not MLFLOW_AVAILABLE:
            logger.debug(f"Mock logging model: {model_name}")
            return

        try:
            if framework == "auto":
                # Auto-detect framework
                if hasattr(model, "predict") and hasattr(model, "fit"):
                    framework = "sklearn"
                elif hasattr(model, "forward"):
                    framework = "pytorch"
                elif hasattr(model, "predict") and hasattr(model, "compile"):
                    framework = "tensorflow"

            if framework == "pytorch":
                mlflow.pytorch.log_model(model, model_name)
            elif framework == "sklearn":
                mlflow.sklearn.log_model(model, model_name)
            elif framework == "tensorflow":
                mlflow.tensorflow.log_model(model, model_name)
            else:
                # Log as generic artifact
                model_path = self.results_dir / f"{model_name}.pkl"
                import pickle

                with open(model_path, "wb") as f:
                    pickle.dump(model, f)
                mlflow.log_artifact(str(model_path), "models")

            logger.info(f"Logged {framework} model: {model_name}")

        except Exception as e:
            logger.error(f"Failed to log model: {e}")

    def log_artifacts(self, artifact_path: str, artifact_name: Optional[str] = None):
        """Log artifacts (files/directories)"""
        if not MLFLOW_AVAILABLE:
            logger.debug(f"Mock logging artifact: {artifact_path}")
            return

        if artifact_name:
            mlflow.log_artifact(artifact_path, artifact_name)
        else:
            mlflow.log_artifact(artifact_path)
        logger.info(f"Logged artifact: {artifact_path}")

    def log_plots(self, plots: Dict[str, Any]):
        """Log matplotlib plots"""
        if not MATPLOTLIB_AVAILABLE or not MLFLOW_AVAILABLE:
            logger.debug(f"Mock logging {len(plots)} plots")
            return

        for name, fig in plots.items():
            plot_path = self.results_dir / f"{name}.png"
            fig.savefig(plot_path)
            mlflow.log_artifact(str(plot_path), "plots")
            plt.close(fig)
        logger.info(f"Logged {len(plots)} plots")

    def end_experiment(self):
        """End the current MLflow run"""
        if not MLFLOW_AVAILABLE:
            logger.debug("Mock ending experiment")
            return

        mlflow.end_run()
        logger.info("Ended experiment run")

    def get_experiment_results(self) -> pd.DataFrame:
        """Get all runs for the current experiment"""
        if not MLFLOW_AVAILABLE:
            logger.debug("Mock getting experiment results")
            return pd.DataFrame()

        experiment = mlflow.get_experiment_by_name(self.experiment_name)
        if experiment:
            runs = mlflow.search_runs(experiment_ids=[experiment.experiment_id])
            return runs
        return pd.DataFrame()

    def compare_runs(self, run_ids: List[str]) -> Dict[str, Any]:
        """Compare multiple runs"""
        experiment = mlflow.get_experiment_by_name(self.experiment_name)
        if not experiment:
            return {"error": "Experiment not found"}

        runs = mlflow.search_runs(
            experiment_ids=[experiment.experiment_id],
            filter_string=f"run_id IN ({','.join([f'\"{rid}\"' for rid in run_ids])})",
        )

        if runs.empty:
            return {"error": "No runs found"}

        comparison = {
            "run_count": len(runs),
            "runs": [],
            "best_run": None,
            "metrics_summary": {},
        }

        # Extract run information
        for _, run in runs.iterrows():
            run_info = {
                "run_id": run.run_id,
                "run_name": run.get("tags.mlflow.runName", "Unknown"),
                "status": run.status,
                "start_time": run.start_time,
                "end_time": run.end_time,
                "metrics": {},
                "params": {},
            }

            # Extract metrics and params
            for col in runs.columns:
                if col.startswith("metrics."):
                    metric_name = col.replace("metrics.", "")
                    run_info["metrics"][metric_name] = run[col]
                elif col.startswith("params."):
                    param_name = col.replace("params.", "")
                    run_info["params"][param_name] = run[col]

            comparison["runs"].append(run_info)

        # Find best run (assuming higher accuracy is better)
        if comparison["runs"]:
            best_run = max(
                comparison["runs"], key=lambda x: x["metrics"].get("accuracy", 0)
            )
            comparison["best_run"] = best_run

        return comparison

    def generate_experiment_report(self, output_path: Optional[str] = None) -> str:
        """Generate a comprehensive experiment report"""
        if output_path is None:
            output_path = str(
                self.results_dir
                / f"experiment_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )

        if not MLFLOW_AVAILABLE:
            report = {
                "error": "MLflow not available",
                "generated_at": datetime.now().isoformat(),
            }
        else:
            results = self.get_experiment_results()

            if results.empty:
                report = {"error": "No experiments found"}
            else:
                report = {
                    "experiment_name": self.experiment_name,
                    "generated_at": datetime.now().isoformat(),
                    "total_runs": len(results),
                    "summary": {
                        "status_distribution": results["status"]
                        .value_counts()
                        .to_dict()
                        if "status" in results.columns
                        else {},
                        "avg_runtime": results["end_time"]
                        .sub(results["start_time"])
                        .mean()
                        if "end_time" in results.columns
                        and "start_time" in results.columns
                        else None,
                    },
                    "runs": [],
                }

                # Add run details
                for _, run in results.iterrows():
                    run_data = {
                        "run_id": run.run_id,
                        "run_name": run.get("tags.mlflow.runName", "Unknown"),
                        "status": run.status if "status" in run else "Unknown",
                        "start_time": run.start_time if "start_time" in run else None,
                        "metrics": {},
                        "params": {},
                    }

                    # Extract metrics and params
                    for col in results.columns:
                        if col.startswith("metrics."):
                            metric_name = col.replace("metrics.", "")
                            run_data["metrics"][metric_name] = run[col]
                        elif col.startswith("params."):
                            param_name = col.replace("params.", "")
                            run_data["params"][param_name] = run[col]

                    report["runs"].append(run_data)

        # Save report
        with open(output_path, "w") as f:
            json.dump(report, f, indent=2, default=str)

        logger.info(f"Experiment report saved to: {output_path}")
        return output_path


# Global experiment tracker
tracker = ExperimentTracker()


def quick_experiment(func):
    """Decorator for quick experiment tracking"""

    def wrapper(*args, **kwargs):
        # Extract experiment info from kwargs
        experiment_name = kwargs.pop(
            "experiment_name", f"experiment_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
        run_name = kwargs.pop("run_name", func.__name__)

        # Start experiment
        tracker.start_experiment(run_name, {"function": func.__name__})

        try:
            # Run the function
            result = func(*args, **kwargs)

            # Log result if it's a dict with metrics
            if isinstance(result, dict) and "metrics" in result:
                tracker.log_metrics(result["metrics"])
                if "model" in result:
                    tracker.log_model(result["model"], f"{run_name}_model")

            return result

        finally:
            tracker.end_experiment()

    return wrapper


# Example usage functions
def log_training_metrics(
    epoch: int,
    loss: float,
    accuracy: float,
    val_loss: Optional[float] = None,
    val_accuracy: Optional[float] = None,
):
    """Log training metrics for a specific epoch"""
    metrics = {"train_loss": loss, "train_accuracy": accuracy}

    if val_loss is not None:
        metrics["val_loss"] = val_loss
    if val_accuracy is not None:
        metrics["val_accuracy"] = val_accuracy

    tracker.log_metrics(metrics, step=epoch)


def create_performance_plots(metrics_history: Dict[str, List[float]]) -> Dict[str, Any]:
    """Create performance visualization plots"""
    if not MATPLOTLIB_AVAILABLE:
        logger.warning("Matplotlib not available for plotting")
        return {}

    plots = {}

    # Training curves
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    if "train_loss" in metrics_history:
        axes[0].plot(metrics_history["train_loss"], label="Training Loss")
    if "val_loss" in metrics_history:
        axes[0].plot(metrics_history["val_loss"], label="Validation Loss")
    axes[0].set_title("Loss Curves")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Loss")
    axes[0].legend()

    if "train_accuracy" in metrics_history:
        axes[1].plot(metrics_history["train_accuracy"], label="Training Accuracy")
    if "val_accuracy" in metrics_history:
        axes[1].plot(metrics_history["val_accuracy"], label="Validation Accuracy")
    axes[1].set_title("Accuracy Curves")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Accuracy")
    axes[1].legend()

    plots["training_curves"] = fig

    return plots


if __name__ == "__main__":
    print("AI Experiment Tracking System")
    print("============================")
    print(f"MLflow Tracking URI: {tracker.tracking_uri}")
    print(f"Experiment: {tracker.experiment_name}")
    print("\nAvailable features:")
    print("- start_experiment(): Start tracking a new experiment")
    print("- log_parameters(): Log model parameters")
    print("- log_metrics(): Log performance metrics")
    print("- log_model(): Log trained models")
    print("- compare_runs(): Compare multiple experiment runs")
    print("- generate_experiment_report(): Create detailed experiment reports")
    print("\nUse @quick_experiment decorator for automatic tracking!")
