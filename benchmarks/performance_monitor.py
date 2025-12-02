"""
Performance Benchmarking Suite for AI Projects Repository

This module provides comprehensive performance monitoring and benchmarking
capabilities for AI/ML workloads, including memory usage, execution times,
and performance regression detection.
"""

import logging
import time
import tracemalloc
from contextlib import contextmanager
from functools import wraps
from typing import Any, Callable, Dict, List, Optional

import numpy as np
import pandas as pd
import psutil

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Comprehensive performance monitoring for AI/ML operations."""

    def __init__(self):
        self.baseline_metrics = {}
        self.current_metrics = {}
        self.thresholds = {
            "memory_mb": 500,  # Max memory usage in MB
            "execution_time": 30.0,  # Max execution time in seconds
            "cpu_percent": 80.0,  # Max CPU usage percentage
        }

    @contextmanager
    def monitor(self, operation_name: str):
        """Context manager for monitoring performance metrics."""
        # Start monitoring
        tracemalloc.start()
        start_time = time.time()
        start_cpu = psutil.cpu_percent(interval=None)
        process = psutil.Process()
        start_memory = process.memory_info().rss / 1024 / 1024  # MB

        try:
            yield
        finally:
            # Collect metrics
            end_time = time.time()
            end_cpu = psutil.cpu_percent(interval=None)
            end_memory = process.memory_info().rss / 1024 / 1024  # MB

            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            metrics = {
                "operation": operation_name,
                "execution_time": end_time - start_time,
                "memory_start_mb": start_memory,
                "memory_end_mb": end_memory,
                "memory_peak_mb": peak / 1024 / 1024,
                "cpu_start_percent": start_cpu,
                "cpu_end_percent": end_cpu,
                "timestamp": time.time(),
            }

            self.current_metrics[operation_name] = metrics
            self._check_thresholds(metrics)
            self._log_metrics(metrics)

    def monitor_decorator(self, operation_name: Optional[str] = None):
        """Decorator for monitoring function performance."""

        def decorator(func: Callable) -> Callable:
            name = operation_name or f"{func.__module__}.{func.__name__}"

            @wraps(func)
            def wrapper(*args, **kwargs):
                with self.monitor(name):
                    return func(*args, **kwargs)

            return wrapper

        return decorator

    def _check_thresholds(self, metrics: Dict[str, Any]) -> None:
        """Check if metrics exceed defined thresholds."""
        issues = []

        if metrics["memory_peak_mb"] > self.thresholds["memory_mb"]:
            issues.append(
                f"Memory usage ({metrics['memory_peak_mb']:.1f}MB) exceeds threshold ({self.thresholds['memory_mb']}MB)"
            )

        if metrics["execution_time"] > self.thresholds["execution_time"]:
            issues.append(
                f"Execution time ({metrics['execution_time']:.2f}s) exceeds threshold ({self.thresholds['execution_time']}s)"
            )

        if metrics["cpu_end_percent"] > self.thresholds["cpu_percent"]:
            issues.append(
                f"CPU usage ({metrics['cpu_end_percent']:.1f}%) exceeds threshold ({self.thresholds['cpu_percent']}%)"
            )

        if issues:
            logger.warning(f"Performance issues detected for {metrics['operation']}:")
            for issue in issues:
                logger.warning(f"  - {issue}")

    def _log_metrics(self, metrics: Dict[str, Any]) -> None:
        """Log performance metrics."""
        logger.info(f"Performance metrics for {metrics['operation']}:")
        logger.info(f"  Execution time: {metrics['execution_time']:.3f}s")
        logger.info(
            f"  Memory usage: {metrics['memory_start_mb']:.1f}MB → {metrics['memory_end_mb']:.1f}MB (peak: {metrics['memory_peak_mb']:.1f}MB)"
        )
        logger.info(
            f"  CPU usage: {metrics['cpu_start_percent']:.1f}% → {metrics['cpu_end_percent']:.1f}%"
        )

    def set_baseline(self, operation_name: str) -> None:
        """Set current metrics as baseline for regression detection."""
        if operation_name in self.current_metrics:
            self.baseline_metrics[operation_name] = self.current_metrics[
                operation_name
            ].copy()
            logger.info(f"Baseline set for {operation_name}")

    def check_regression(self, operation_name: str, tolerance: float = 0.1) -> bool:
        """Check for performance regression against baseline."""
        if (
            operation_name not in self.baseline_metrics
            or operation_name not in self.current_metrics
        ):
            return False

        baseline = self.baseline_metrics[operation_name]
        current = self.current_metrics[operation_name]

        regression_detected = False

        # Check execution time regression
        time_ratio = current["execution_time"] / baseline["execution_time"]
        if time_ratio > (1 + tolerance):
            logger.warning(
                f"Performance regression in {operation_name}: execution time increased by {((time_ratio - 1) * 100):.1f}%"
            )
            regression_detected = True

        # Check memory regression
        memory_ratio = current["memory_peak_mb"] / baseline["memory_peak_mb"]
        if memory_ratio > (1 + tolerance):
            logger.warning(
                f"Performance regression in {operation_name}: memory usage increased by {((memory_ratio - 1) * 100):.1f}%"
            )
            regression_detected = True

        return regression_detected


# Global performance monitor instance
monitor = PerformanceMonitor()


def benchmark(operation_name: Optional[str] = None, iterations: int = 1):
    """Decorator for benchmarking functions."""

    def decorator(func: Callable) -> Callable:
        name = operation_name or f"{func.__module__}.{func.__name__}"

        @wraps(func)
        def wrapper(*args, **kwargs):
            results = []
            result = None

            for i in range(iterations):
                iter_name = f"{name}_iter_{i+1}" if iterations > 1 else name

                with monitor.monitor(iter_name):
                    result = func(*args, **kwargs)

                if iterations > 1:
                    results.append(monitor.current_metrics[iter_name])

            # Aggregate results for multiple iterations
            if iterations > 1:
                avg_metrics = aggregate_metrics(results)
                monitor.current_metrics[name] = avg_metrics
                monitor._log_metrics(avg_metrics)

            return result

        return wrapper

    return decorator


def aggregate_metrics(metrics_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate metrics from multiple iterations."""
    if not metrics_list:
        return {}

    # Use the first metric as template
    aggregated = metrics_list[0].copy()

    # Calculate averages for numeric metrics
    numeric_keys = [
        "execution_time",
        "memory_start_mb",
        "memory_end_mb",
        "memory_peak_mb",
        "cpu_start_percent",
        "cpu_end_percent",
    ]

    for key in numeric_keys:
        if key in aggregated:
            values = [m[key] for m in metrics_list]
            aggregated[key] = np.mean(values)
            aggregated[f"{key}_std"] = np.std(values)

    aggregated["iterations"] = len(metrics_list)
    return aggregated


class AIModelBenchmark:
    """Specialized benchmarking for AI/ML models."""

    def __init__(self):
        self.monitor = PerformanceMonitor()

    def benchmark_inference(
        self,
        model_func: Callable,
        input_data: Any,
        model_name: str,
        iterations: int = 10,
    ) -> Dict[str, Any]:
        """Benchmark AI model inference performance."""
        logger.info(f"Benchmarking {model_name} inference with {iterations} iterations")

        results = []
        final_result = None

        for i in range(iterations):
            iter_name = f"{model_name}_inference_iter_{i+1}"

            with self.monitor.monitor(iter_name):
                final_result = model_func(input_data)

            results.append(self.monitor.current_metrics[iter_name])

        # Aggregate results
        avg_metrics = aggregate_metrics(results) if results else {}
        avg_metrics["operation"] = f"{model_name}_inference"
        self.monitor.current_metrics[f"{model_name}_inference"] = avg_metrics
        self.monitor._log_metrics(avg_metrics)

        # Add AI-specific metrics
        if final_result is not None and hasattr(final_result, "__len__"):
            try:
                length = len(final_result)
                if length > 0:
                    avg_metrics["output_size"] = (
                        length
                        if isinstance(final_result, (list, tuple, np.ndarray))
                        else 1
                    )
            except (TypeError, AttributeError):
                avg_metrics["output_size"] = 1

        return avg_metrics

    def benchmark_training(
        self, train_func: Callable, model_name: str, epochs: int = 1
    ) -> Dict[str, Any]:
        """Benchmark AI model training performance."""
        logger.info(f"Benchmarking {model_name} training for {epochs} epochs")

        @benchmark(f"{model_name}_training")
        def run_training():
            return train_func(epochs=epochs)

        results = run_training()
        return self.monitor.current_metrics[f"{model_name}_training"]

    def compare_models(
        self, models: Dict[str, Callable], input_data: Any
    ) -> pd.DataFrame:
        """Compare performance of multiple models."""
        results = []

        for model_name, model_func in models.items():
            try:
                metrics = self.benchmark_inference(model_func, input_data, model_name)
                results.append(metrics)
            except Exception as e:
                logger.error(f"Failed to benchmark {model_name}: {e}")
                results.append(
                    {
                        "operation": f"{model_name}_inference",
                        "error": str(e),
                        "execution_time": float("inf"),
                        "memory_peak_mb": float("inf"),
                    }
                )

        return pd.DataFrame(results)


# Utility functions for common AI operations
def profile_memory_usage(func: Callable) -> Callable:
    """Profile memory usage of a function."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        tracemalloc.start()
        result = func(*args, **kwargs)
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        logger.info(
            f"Memory usage for {func.__name__}: current={current/1024/1024:.1f}MB, peak={peak/1024/1024:.1f}MB"
        )
        return result

    return wrapper


def time_execution(func: Callable) -> Callable:
    """Time the execution of a function."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        execution_time = time.time() - start_time

        logger.info(f"Execution time for {func.__name__}: {execution_time:.3f}s")
        return result

    return wrapper


def monitor_func(operation_name: Optional[str] = None):
    """Decorator for monitoring function performance using global monitor instance."""

    def decorator(func: Callable) -> Callable:
        name = operation_name or f"{func.__module__}.{func.__name__}"

        @wraps(func)
        def wrapper(*args, **kwargs):
            with monitor.monitor(name):
                return func(*args, **kwargs)

        return wrapper

    return decorator


# Export key classes and functions
__all__ = [
    "PerformanceMonitor",
    "AIModelBenchmark",
    "benchmark",
    "profile_memory_usage",
    "time_execution",
    "monitor_func",
]
