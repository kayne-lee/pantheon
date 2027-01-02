"""Deterministic Kahn's topological sort with cycle detection."""
import heapq


def topo_sort(nodes, edges):
    """Return lexicographically smallest topological ordering, raising ValueError on cycles."""
    node_set = set(nodes)
    adj = {n: set() for n in node_set}
    indeg = {n: 0 for n in node_set}
    for u, v in edges:
        if u not in adj:
            adj[u] = set()
            indeg[u] = 0
        if v not in adj:
            adj[v] = set()
            indeg[v] = 0
        if v not in adj[u]:
            adj[u].add(v)
            indeg[v] += 1

    heap = [n for n, d in indeg.items() if d == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        u = heapq.heappop(heap)
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(heap, v)

    if len(order) != len(adj):
        raise ValueError("Graph contains a cycle")
    return order
