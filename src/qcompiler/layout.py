import networkx as nx
from .ir import CircuitIR, LayoutMap
from .hardware import HardwareTarget

def compute_trivial_layout(ir: CircuitIR) -> LayoutMap:
    return LayoutMap({i: i for i in range(ir.num_qubits)})

def compute_layout(ir: CircuitIR, hardware: HardwareTarget) -> LayoutMap:
    two_q_ops = ir.two_qubit_ops
    if not two_q_ops:
        return compute_trivial_layout(ir)

    # Create a graph of the virtual interactivity
    interaction_graph = nx.Graph()
    interaction_graph.add_nodes_from(range(ir.num_qubits))

    for op in two_q_ops:
        q1, q2 = op.qubits
        weight = interaction_graph[q1][q2]["weight"] + 1 if interaction_graph.has_edge(q1, q2) else 1
        interaction_graph.add_edge(q1, q2, weight=weight)

    # Rank virtual qubits by usage and physical nodes by connectivity
    virtual_order = sorted(
        interaction_graph.nodes(),
        key=lambda q: interaction_graph.degree(q, weight="weight"),
        reverse=True
    )

    physical_order = sorted(
        hardware.coupling_graph.nodes(),
        key=lambda p: hardware.coupling_graph.degree(p),
        reverse=True,
    )

    # Assign virtual qubits to physical qubits based on the sorted order
    v2p = dict[int, int] = {} # virtual to physical mapping
    used_physical = set[int] = set() # track used physical qubits

    for v in virtual_order:
        if v in v2p:
            continue  # Skip if already assigned

        # Pick the highest-degree free physical qubit for this unplaced anchor
        anchor_p = next(p for p in physical_order if p not in used_physical)
        v2p[v] = anchor_p
        used_physical.add(anchor_p)

        


