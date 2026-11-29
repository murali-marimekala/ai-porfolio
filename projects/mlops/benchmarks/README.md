# Performance Monitoring & Optimization

This directory contains comprehensive performance monitoring and benchmarking tools for the AI Projects Repository, designed to ensure optimal performance of AI/ML workloads and detect performance regressions.

## 🚀 Overview

The performance monitoring system provides:

- **Real-time Performance Tracking**: Monitor execution time, memory usage, and CPU utilization
- **AI/ML Benchmarking**: Specialized benchmarks for machine learning operations
- **Regression Detection**: Automatically detect performance degradation
- **Comprehensive Reporting**: Generate detailed performance reports and visualizations
- **CI/CD Integration**: Automated performance testing in GitHub Actions

## 📁 Directory Structure

```
benchmarks/
├── performance_monitor.py      # Core performance monitoring classes
├── test_performance.py         # Performance benchmark tests
└── README.md                   # This file

performance.ini                 # Performance configuration
.github/workflows/performance.yml  # CI/CD performance monitoring
scripts/run_performance_benchmarks.py  # Local benchmark runner
requirements/performance.txt    # Performance monitoring dependencies
```

## 🛠️ Installation

Install the required dependencies:

```bash
pip install -r requirements/performance.txt
```

Required packages:
- `psutil`: System and process utilities
- `numpy`: Numerical computing
- `pandas`: Data analysis and manipulation
- `memory-profiler`: Memory usage profiling
- `pytest-benchmark`: Benchmarking framework

## 🚀 Quick Start

### Run Performance Benchmarks Locally

```bash
# Run all benchmarks
python scripts/run_performance_benchmarks.py

# Run with custom output directory
python scripts/run_performance_benchmarks.py --output-dir my-results

# Run specific benchmark tests
pytest benchmarks/test_performance.py::TestPerformanceBenchmarks::test_simple_computation_performance -v
```

### Use Performance Monitoring in Code

```python
from benchmarks.performance_monitor import benchmark, monitor, AIModelBenchmark

# Decorate functions for automatic monitoring
@benchmark("my_function")
def my_function():
    # Your code here
    return result

# Manual monitoring
with monitor.monitor("operation_name"):
    # Your code here
    pass

# AI model benchmarking
ai_bench = AIModelBenchmark()
metrics = ai_bench.benchmark_inference(model_function, input_data, "my_model")
```

## 📊 Performance Metrics

The system tracks the following metrics:

- **Execution Time**: Wall-clock time for operation completion
- **Memory Usage**: Peak memory consumption (current and peak)
- **CPU Utilization**: CPU usage percentage during execution
- **Memory Leak Detection**: Memory growth analysis
- **Performance Regression**: Comparison against baseline metrics

## ⚙️ Configuration

Performance thresholds and settings are configured in `performance.ini`:

```ini
[thresholds]
max_execution_time = 30.0    # Maximum execution time in seconds
max_memory_mb = 500.0        # Maximum memory usage in MB
max_cpu_percent = 80.0       # Maximum CPU usage percentage
regression_tolerance = 0.10  # Allowed performance change (10%)

[benchmarks]
iterations = 3               # Number of benchmark iterations
model_inference_iterations = 10  # Iterations for AI model benchmarks
```

## 🔍 Benchmark Categories

### Core Benchmarks

1. **Simple Computation**: Basic numerical operations
2. **Matrix Operations**: Linear algebra computations
3. **Memory Intensive**: Large data structure operations
4. **AI Model Comparison**: Compare different model implementations

### Custom Benchmarks

Create custom benchmarks by extending the test classes:

```python
import pytest
from benchmarks.performance_monitor import benchmark

class TestCustomBenchmarks:
    @pytest.mark.performance
    @benchmark("custom_operation")
    def test_custom_operation(self):
        # Your benchmark code here
        pass
```

## 📈 CI/CD Integration

Performance monitoring is automatically run in GitHub Actions:

- **On every PR**: Performance regression detection
- **On main branch pushes**: Full benchmark suite
- **Daily scheduled runs**: Long-term performance trending

### Performance Reports

CI/CD generates:
- JSON performance reports
- HTML coverage reports
- PR comments with performance summaries
- Artifact storage for historical comparison

## 🎯 Performance Regression Detection

The system automatically detects performance regressions by:

1. **Baseline Establishment**: Store performance metrics from main branch
2. **Threshold Comparison**: Compare against configurable thresholds
3. **Regression Alerts**: Notify when performance degrades beyond tolerance
4. **Historical Tracking**: Maintain performance history for trending

### Regression Analysis

```python
# Set baseline after successful run
monitor.set_baseline("operation_name")

# Check for regression (returns True if regression detected)
regression = monitor.check_regression("operation_name", tolerance=0.1)
```

## 📋 Best Practices

### Writing Benchmarks

1. **Use Appropriate Markers**: Mark tests with `@pytest.mark.performance`
2. **Multiple Iterations**: Use iterations for statistical significance
3. **Realistic Data**: Use production-like data sizes and patterns
4. **Isolate Operations**: Benchmark specific operations, not entire workflows
5. **Document Expectations**: Include expected performance ranges

### Performance Monitoring

1. **Strategic Placement**: Monitor critical paths and bottlenecks
2. **Resource Awareness**: Consider memory and CPU constraints
3. **Baseline Updates**: Regularly update baselines as code improves
4. **Alert Thresholds**: Set appropriate thresholds for your use case

### AI/ML Specific

1. **Model Size Awareness**: Consider model size in memory benchmarks
2. **Batch Processing**: Benchmark different batch sizes
3. **Hardware Acceleration**: Monitor GPU/TPU utilization when applicable
4. **Inference vs Training**: Separate benchmarks for different phases

## 🐛 Troubleshooting

### Common Issues

**Import Errors**: Ensure all dependencies are installed
```bash
pip install -r requirements/performance.txt
```

**Memory Issues**: Reduce data sizes for local testing
```python
# Use smaller datasets for development
data = np.random.rand(100, 100)  # Instead of (1000, 1000)
```

**CI/CD Failures**: Check GitHub Actions logs for specific errors

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🤝 Contributing

When adding new benchmarks:

1. Follow the existing test structure
2. Add appropriate pytest markers
3. Include docstrings and comments
4. Update this README if needed
5. Test locally before committing

## 📈 Performance History

Performance results are stored as CI/CD artifacts and can be accessed through:

- GitHub Actions runs
- Performance reports in `performance-results/` directory
- Historical comparisons in PR comments

## 🔗 Related Documentation

- [Main Repository README](../README.md)
- [Testing Guidelines](../CONTRIBUTING.md#testing)
- [CI/CD Pipeline](../.github/workflows/ci.yml)
