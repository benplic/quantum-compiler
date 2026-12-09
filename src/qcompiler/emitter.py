from qiskit import QuantumCircuit
from .ir import CircuitIR

def emit_qiskit_circuit(ir: CircuitIR) -> QuantumCircuit:
    qc = QuantumCircuit(ir.num_qubits)
    for op in ir.ops:
        if op.name == "rz":
            qc.rz(op.params[0], op.qubits[0])
        elif op.name == "sx":
            qc.sx(op.qubits[0])
        elif op.name == "x":
            qc.x(op.qubits[0])
        elif op.name == "cz":
            qc.cz(op.qubits[0], op.qubits[1])
        elif op.name == "cx":
            qc.cx(op.qubits[0], op.qubits[1])
        else: 
            raise ValueError(f"Non-native gate '{op.name}' found. Please decompose the circuit into native gates first.")
    return qc
    