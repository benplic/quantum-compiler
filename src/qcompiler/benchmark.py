from dataclasses import dataclass
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import CouplingMap
from .hardware import HardwareTarget

@dataclass
class BenchmarkMetrics:
    compiler: str
    depth: int
    total_gates: int
    two_q_gates: int
    estimated_fidelity: float

def evaluate_circuit(qc: QuantumCircuit, target: HardwareTarget, label: str) -> BenchmarkMetrics:
    """Evaluate the given quantum circuit and return its metrics."""
    ops = qc.count_ops()
    num_1q = sum(ops.get(gate, 0) for gate in target.native_1q_gates)
    num_2q = sum(ops.get(gate, 0) for gate in target.native_2q_gates)
    est_fidelity = ((1.0 - target.error_1q) ** num_1q) * ((1.0 - target.error_2q) ** num_2q)
    return BenchmarkMetrics(
        compiler=label,
        depth=qc.depth(),
        total_gates=num_1q + num_2q,
        two_q_gates=num_2q,
        estimated_fidelity=est_fidelity,
    )

def run_qiskit_transpiler(qc: QuantumCircuit, target: HardwareTarget, opt_level: int) -> QuantumCircuit:
    # Build bidirectional edge list for Qiskit's directed CouplingMap
    directed_edges = [(u, v) for u, v in target.edges] + [(v, u) for u, v in target.edges]
    cmap = CouplingMap(directed_edges)
    basis = list(target.native_1q_gates | target.native_2q_gates)
    return transpile(qc, coupling_map=cmap, basis_gates=basis, optimization_level=opt_level, seed_transpiler=42)