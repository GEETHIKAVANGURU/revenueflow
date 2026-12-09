
"""Test RevenueFlow pipeline failure handling."""

import subprocess
import sys

import run_pipeline


def test_pipeline_reports_dbt_failure(tmp_path, monkeypatch, capsys):
    # Create a fake dbt executable path.
    dbt_exe = tmp_path / ".venv-dbt" / "Scripts" / "dbt.exe"
    dbt_exe.parent.mkdir(parents=True)
    dbt_exe.touch()

    # Use a temporary project directory.
    monkeypatch.setattr(run_pipeline, "ROOT", tmp_path)

    # Dummy credentials; no real database connection.
    monkeypatch.setattr(
        run_pipeline,
        "get_database_url",
        lambda: (
            "postgresql://revenueflow:"
            "unit-test-only@localhost:5433/revenueflow"
        ),
    )

    monkeypatch.setattr(sys, "argv", ["run_pipeline.py"])

    # Simulate dbt failing with exit code 7.
    def simulate_failure(command, **kwargs):
        raise subprocess.CalledProcessError(7, command)

    monkeypatch.setattr(
        run_pipeline.subprocess,
        "run",
        simulate_failure,
    )

    result = run_pipeline.main()
    output = capsys.readouterr()

    assert result == 7
    assert "Pipeline FAILED" in output.err
    assert "completed successfully" not in output.out
