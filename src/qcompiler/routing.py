from .ir import CircuitIR, GateOp, LayoutMap
from .hardware import HardwareTarget

def route_circuit(ir: CircuitIR, target: HardwareTarget) -> CircuitIR:
    """
    Route a hardware-agnostic circuit IR to a specific hardware target, inserting SWAPs as needed.
    """

    layout = ir.initial_layout if ir.initial_layout else LayoutMap.trivial(ir.num_qubits)
    routed_ops = list[GateOp] = []

    for op in ir.ops:
        if not op.is_two_qubit:
            if op.name not in target.native_1q_gates:
                raise ValueError(f"1-qubit gate '{op.name}' is not native to the target hardware.")
            p = layout.to_physical(op.qubits[0])
            routed_ops.append(GateOp(name=op.name, qubits=(p,), params=op.params, matrix=op.matrix))
            continue
    
        v0, v1 = op.qubits
        p0, p1 = layout.to_physical(v0), layout.to_physical(v1)

        if not target.are_connected(p0, p1):
            path = target.shortest_path(p0, p1)
            for idx in range(len(path) - 2):
                u, v = path[idx], path[idx + 1]
                routed_ops.append(GateOp(name="swap", qubits=(u, v)))
                layout.swap_physical(u, v)

        adj_p0, adj_p1 = layout.to_physical(v0), layout.to_physical(v1)
        routed_ops.append(
            GateOp(name=op.name, qubits=(adj_p0, adj_p1), params=op.params, matrix=op.matrix)
        )

    return CircuitIR(
        num_qubits=ir.num_qubits, 
        ops=routed_ops, 
        initial_layout=ir.initial_layout.copy() if ir.initial_layout else LayoutMap.trivial(ir.num_qubits),
        final_layout=layout
        )