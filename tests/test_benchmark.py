import pytest
from qiskit import QuantumCircuit

from qcompiler import benchmark
from qcompiler.benchmark import BenchmarkMetrics, evaluate_circuit, run_qiskit_transpiler
from qcompiler.hardware import HardwareTarget


def test_benchmark_metrics_stores_all_fields():
    metrics = BenchmarkMetrics(
        compiler="qiskit-o3",
        depth=7,
        total_gates=12,
        two_q_gates=3,
        estimated_fidelity=0.5,
    )

    assert metrics.compiler == "qiskit-o3"
    assert metrics.depth == 7
    assert metrics.total_gates == 12
    assert metrics.two_q_gates == 3
    assert metrics.estimated_fidelity == 0.5


def test_evaluate_empty_circuit_returns_zero_metrics():
    target = HardwareTarget.linear_4q()

    metrics = evaluate_circuit(QuantumCircuit(2), target, "empty")

    assert metrics.compiler == "empty"
    assert metrics.depth == 0
    assert metrics.total_gates == 0
    assert metrics.two_q_gates == 0
    assert metrics.estimated_fidelity == 1.0


def test_evaluate_counts_only_native_gates_and_estimates_fidelity():
    target = HardwareTarget.linear_4q()
    qc = QuantumCircuit(2)
    qc.rz(0.25, 0)
    qc.sx(1)
    qc.x(0)
    qc.cz(0, 1)
    qc.h(1)

    metrics = evaluate_circuit(qc, target, "custom")

    assert metrics.compiler == "custom"
    assert metrics.depth == qc.depth()
    assert metrics.total_gates == 4
    assert metrics.two_q_gates == 1
    assert metrics.estimated_fidelity == pytest.approx(
        (1.0 - target.error_1q) ** 3 * (1.0 - target.error_2q)
    )


def test_evaluate_uses_configured_native_gate_sets():
    target = HardwareTarget(
        name="custom",
        coupling_graph=HardwareTarget.linear_4q().coupling_graph,
        native_1q_gates=frozenset({"h"}),
        native_2q_gates=frozenset({"cx"}),
        error_1q=0.01,
        error_2q=0.05,
    )
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.h(1)
    qc.cx(0, 1)
    qc.rz(0.1, 0)

    metrics = evaluate_circuit(qc, target, "configured")

    assert metrics.total_gates == 3
    assert metrics.two_q_gates == 1
    assert metrics.estimated_fidelity == pytest.approx(
        (1.0 - 0.01) ** 2 * (1.0 - 0.05)
    )


def test_run_qiskit_transpiler_uses_bidirectional_coupling_and_native_basis(monkeypatch):
    target = HardwareTarget.linear_4q()
    qc = QuantumCircuit(2)
    qc.cz(0, 1)
    returned_circuit = QuantumCircuit(2)
    captured = {}

    class CapturingCouplingMap:
        def __init__(self, edges):
            captured["coupling_edges"] = set(edges)

    def capturing_transpile(circuit, **kwargs):
        captured["circuit"] = circuit
        captured["kwargs"] = kwargs
        return returned_circuit

    monkeypatch.setattr(benchmark, "CouplingMap", CapturingCouplingMap)
    monkeypatch.setattr(benchmark, "transpile", capturing_transpile)

    result = run_qiskit_transpiler(qc, target, opt_level=3)

    assert result is returned_circuit
    assert captured["circuit"] is qc
    assert captured["coupling_edges"] == {
        (0, 1),
        (1, 0),
        (1, 2),
        (2, 1),
        (2, 3),
        (3, 2),
    }
    assert set(captured["kwargs"]["basis_gates"]) == (
        target.native_1q_gates | target.native_2q_gates
    )
    assert captured["kwargs"]["optimization_level"] == 3
    assert captured["kwargs"]["seed_transpiler"] == 42
