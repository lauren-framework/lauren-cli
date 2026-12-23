"""Performance benchmarks for lauren-cli.

These tests are excluded from the default test run (``-m 'not benchmark'``).
Run them explicitly with::

    nox -s benchmark
    # or:
    pytest -m benchmark tests/benchmarks/
"""

from __future__ import annotations

import pytest

from lauren_cli.templates.full import full_project_files
from lauren_cli.templates.generators import controller_files, normalise_name, resource_files
from lauren_cli.templates.minimal import minimal_project_files


@pytest.mark.benchmark
def test_normalise_name_performance(benchmark) -> None:
    """Benchmark name normalisation."""
    benchmark(normalise_name, "MyComplexServiceName")


@pytest.mark.benchmark
def test_minimal_project_generation(benchmark) -> None:
    """Benchmark minimal project template generation."""
    benchmark(minimal_project_files, "my-project", "my_project", ">=1.0")


@pytest.mark.benchmark
def test_full_project_generation(benchmark) -> None:
    """Benchmark full project template generation."""
    benchmark(full_project_files, "my-project", "my_project", ">=1.0")


@pytest.mark.benchmark
def test_resource_generation(benchmark) -> None:
    """Benchmark resource code generation."""
    benchmark(resource_files, "user", "myapp")


@pytest.mark.benchmark
def test_controller_generation_100x(benchmark) -> None:
    """Benchmark controller generation called repeatedly."""

    def generate_100():
        for i in range(100):
            controller_files(f"resource{i}", "myapp", no_spec=True)

    benchmark(generate_100)
