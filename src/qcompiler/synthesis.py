import numpy as np
from .ir import CircuitIR, GateOp
from .hardware import HardwareTarget

def decompose_2qubit_gate(op: GateOp, target: HardwareTarget) -> list[GateOp]:
    """Decompose a 2-qubit gate into native gates."""
    p0, p1 = op.qubits

    cx_list = [
        GateOp(name="cx", qubits=(p0, p1)),
        GateOp(name="cx", qubits=(p1, p0)),
        GateOp(name="cx", qubits=(p0, p1)),
    ] if op.name == "swap" else [op]

    if 'cx' in target.native_2q_gates:
        return cx_list

    native_ops: list[GateOp] = []
    for cx_op in cx_list:
        c, t = cx_op.qubits
        native_ops.append(GateOp(name="h", qubits=(t)))
        native_ops.append(GateOp(name="cz", qubits=(c,t)))
        native_ops.append(GateOp(name="h", qubits=(t)))
    return native_ops

def synthesize_1q(unitary: np.ndarray, qubit: int, tol: float = 1e-9) -> list[GateOp]:
    """Synthesize a 1-qubit unitary into native gates."""
    # Normalize U into SU(2) so det(U_su2) == 1
    det = np.linalg.det(unitary)
    u_su2 = unitary / np.sqrt(det)

    # Extract Z-X-Z Euler angles: U_su2 = Rz(phi) @ Rx(theta) @ Rz(lam)
    theta = 2.0 * np.arccos(np.clip(np.abs(u_su2[0, 0]), 0.0, 1.0))
    phi_plus_lam = 2.0 * np.angle(u_su2[1, 1])
    phi_minus_lam = 2.0 * np.angle(-1j * u_su2[1, 0]) if np.sin(theta / 2.0) > tol else 0.0
    phi = 0.5 * (phi_plus_lam + phi_minus_lam)
    lam = 0.5 * (phi_plus_lam - phi_minus_lam)

    # Map Rz(phi) · Rx(theta) · Rz(lam) -> Rz(phi - pi/2) · SX · Rz(theta + pi) · SX · Rz(lam - pi/2)
    raw_sequence = [
        ("rz", phi - np.pi / 2.0),
        ("sx", None),
        ("rz", theta + np.pi),
        ("sx", None),
        ("rz", lam - np.pi / 2.0),
    ]

    ops: list[GateOp] = []
    for name, angle in raw_sequence:
        if name == "rz":
            # Wrap angle into (-pi, pi] and skip near-zero rotations
            wrapped = (angle + np.pi) % (2.0 * np.pi) - np.pi
            if abs(wrapped) > tol:
                ops.append(GateOp("rz", (qubit,), params=(float(wrapped),)))
        else:
            ops.append(GateOp("sx", (qubit,)))
    return ops