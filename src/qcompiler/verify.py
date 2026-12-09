import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
from .ir import LayoutMap

def build_permutation_matrix(final_layout: LayoutMap, num_qubits: int) -> np.ndarray:
    dim = 2 ** num_qubits
    perm = np.zeros((dim, dim), dtype=complex)
    for k_virt in range(dim):
        k_phys = 0
        for v in range(num_qubits):
            bit = (k_virt >> v) & 1
            p = final_layout.to_physical(v)
            k_phys |= (bit << p)
        perm[k_phys, k_virt] = 1.0
    return perm

def verify_equivalence(
    original_qc: QuantumCircuit,
    compiled_qc: QuantumCircuit,
    final_layout: LayoutMap,
    atol = 1e-7,
) -> bool:
    """Verify that the original and compiled circuits are equivalent up to a global phase."""
    u_orig = Operator(original_qc).data
    u_comp = Operator(compiled_qc).data
    perm = build_permutation_matrix(final_layout, original_qc.num_qubits)

    u_expected = perm @ u_orig
    dim = 2 ** original_qc.num_qubits
    # Hilbert-Schmidt fidelity is 1.0 iff U_comp == exp(i * phi) * U_expected
    fidelity = np.abs(np.trace(u_expected.conj().T @ u_comp)) / dim

    return bool(np.isclose(fidelity, 1.0, atol=atol))