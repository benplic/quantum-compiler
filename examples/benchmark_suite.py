from qiskit import QuantumCircuit
from qiskit.circuit.library import QFT, MCMTGate, ZGate

def build_4q_grover_circuit() -> QuantumCircuit:
    """Construct a 4-qubit Grover iteration marking |1111> with all-to-all multi-controlled gates."""
    qc = QuantumCircuit(4)
    qc.h(range(4))

    # Oracle marking |1111>: multi-controlled Z across all 4 qubits
    qc.append(MCMTGate(ZGate(), num_ctrl_qubits=3, num_target_qubits=1), [0, 1, 2, 3])

    # Grover Diffusion Operator: H^4 -> X^4 -> MCZ -> X^4 -> H^4
    qc.h(range(4))
    qc.x(range(4))
    qc.append(MCMTGate(ZGate(), num_ctrl_qubits=3, num_target_qubits=1), [0, 1, 2, 3])
    qc.x(range(4))
    qc.h(range(4))
    return qc

def build_4q_qpe_circuit(phase_theta: float = 0.375) -> QuantumCircuit:
    """Construct a 4-qubit QPE circuit (3 counting qubits + 1 eigenstate qubit)."""
    qc = QuantumCircuit(4)
    qc.x(3)               # Prepare eigenstate |1> on q3
    qc.h([0, 1, 2])       # Superposition on counting register

    # Controlled-U^(2^k) phase kickbacks from eigenstate q3 onto q0, q1, q2
    for idx, ctrl in enumerate([0, 1, 2]):
        qc.cp(2 * 3.141592653589793 * phase_theta * (2 ** idx), ctrl, 3)

    # Inverse QFT on counting register (introduces SWAPs and cross-qubit controlled phases)
    qc.append(QFT(num_qubits=3, inverse=True, do_swaps=True), [0, 1, 2])
    return qc