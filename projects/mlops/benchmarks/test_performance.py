"""
Performance benchmarks for AI Projects Repository

This module contains performance benchmarks for various AI/ML operations
to ensure optimal performance and detect regressions.
"""

import time

import numpy as np
import pytest

from benchmarks.performance_monitor import AIModelBenchmark, benchmark, monitor


class TestPerformanceBenchmarks:
    """Performance benchmark tests."""

    def setup_method(self):
        """Set up test environment."""
        self.ai_benchmark = AIModelBenchmark()

    @pytest.mark.performance
    @benchmark("simple_computation")
    def test_simple_computation_performance(self):
        """Benchmark simple numerical computation."""
        result = 0
        for i in range(100000):
            result += i**2
        return result

    @pytest.mark.performance
    @benchmark("matrix_operations", iterations=3)
    def test_matrix_operations_performance(self):
        """Benchmark matrix operations."""
        # Create large matrices
        A = np.random.rand(1000, 1000)
        B = np.random.rand(1000, 1000)

        # Perform matrix multiplication
        C = np.dot(A, B)
        return C.sum()

    @pytest.mark.performance
    @benchmark("memory_intensive_operation")
    def test_memory_intensive_operation(self):
        """Benchmark memory-intensive operations."""
        # Create large data structures
        data = []
        for i in range(10000):
            data.append(np.random.rand(100, 100))

        # Process data
        result = sum(np.sum(arr) for arr in data)
        return result

    @pytest.mark.performance
    def test_ai_model_comparison(self):
        """Compare performance of different model-like operations."""

        def simple_model(input_data):
            """Simulate a simple model prediction."""
            time.sleep(0.01)  # Simulate processing time
            return np.sum(input_data) * 2

        def complex_model(input_data):
            """Simulate a more complex model."""
            time.sleep(0.05)  # Simulate longer processing time
            result = np.sum(input_data)
            for _ in range(10):
                result = np.sin(result) + np.cos(result)
            return result

        models = {
            "simple_model": simple_model,
            "complex_model": complex_model,
        }

        input_data = np.random.rand(100, 100)

        # Run comparison
        results_df = self.ai_benchmark.compare_models(models, input_data)

        # Verify results
        assert len(results_df) == 2
        assert "simple_model_inference" in results_df["operation"].values
        assert "complex_model_inference" in results_df["operation"].values

        # Complex model should take longer
        simple_time = results_df[results_df["operation"] == "simple_model_inference"][
            "execution_time"
        ].iloc[0]
        complex_time = results_df[results_df["operation"] == "complex_model_inference"][
            "execution_time"
        ].iloc[0]
        assert complex_time > simple_time

    @pytest.mark.slow
    @pytest.mark.performance
    def test_large_scale_processing(self):
        """Benchmark large-scale data processing."""

        @benchmark("large_scale_processing")
        def process_large_data():
            # Simulate processing large datasets
            total = 0
            for batch in range(100):
                batch_data = np.random.rand(1000, 1000)
                total += np.sum(batch_data**2)
            return total

        result = process_large_data()

        # Verify performance monitoring captured the operation
        assert "large_scale_processing" in monitor.current_metrics
        metrics = monitor.current_metrics["large_scale_processing"]

        # Check that all expected metrics are present
        required_metrics = [
            "execution_time",
            "memory_peak_mb",
            "cpu_start_percent",
            "cpu_end_percent",
        ]
        for metric in required_metrics:
            assert metric in metrics
            assert isinstance(metrics[metric], (int, float))

        # Verify reasonable ranges
        assert metrics["execution_time"] > 0
        assert metrics["memory_peak_mb"] > 0

    def test_performance_regression_detection(self):
        """Test performance regression detection capabilities."""

        @benchmark("regression_test_operation")
        def test_operation():
            time.sleep(0.1)  # Consistent baseline operation
            return 42

        # Establish baseline
        result1 = test_operation()
        monitor.set_baseline("regression_test_operation")

        # Run again (should not trigger regression)
        result2 = test_operation()
        regression_detected = monitor.check_regression(
            "regression_test_operation", tolerance=0.5
        )

        assert (
            not regression_detected
        )  # Should not detect regression for similar performance
        assert result1 == result2 == 42

    @pytest.mark.memory
    def test_memory_monitoring(self):
        """Test memory usage monitoring."""

        @benchmark("memory_test")
        def memory_heavy_operation():
            # Create objects that consume memory
            large_list = [np.random.rand(100, 100) for _ in range(100)]
            result = sum(np.sum(arr) for arr in large_list)
            return result

        result = memory_heavy_operation()

        # Verify memory metrics were captured
        assert "memory_test" in monitor.current_metrics
        metrics = monitor.current_metrics["memory_test"]

        assert "memory_peak_mb" in metrics
        assert metrics["memory_peak_mb"] > 0  # Should have consumed some memory

        # Verify result is reasonable
        assert isinstance(result, (int, float))
        assert result > 0


class TestBenchmarkUtilities:
    """Test utility functions for benchmarking."""

    def test_monitor_initialization(self):
        """Test that performance monitor initializes correctly."""
        from benchmarks.performance_monitor import PerformanceMonitor

        monitor = PerformanceMonitor()

        assert hasattr(monitor, "baseline_metrics")
        assert hasattr(monitor, "current_metrics")
        assert hasattr(monitor, "thresholds")

        # Check default thresholds
        assert "memory_mb" in monitor.thresholds
        assert "execution_time" in monitor.thresholds
        assert "cpu_percent" in monitor.thresholds

    def test_ai_benchmark_initialization(self):
        """Test AI benchmark class initialization."""
        from benchmarks.performance_monitor import AIModelBenchmark

        ai_bench = AIModelBenchmark()

        assert hasattr(ai_bench, "monitor")
        assert hasattr(ai_bench, "benchmark_inference")
        assert hasattr(ai_bench, "benchmark_training")
        assert hasattr(ai_bench, "compare_models")
