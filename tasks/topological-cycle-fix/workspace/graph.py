"""Topological sort helper."""


def topo_sort(nodes, edges):
    """Return a topological ordering of `nodes` respecting `(before, after)` edges."""
    order = []
    visited = set()
    adj = {n: [] for n in nodes}
    for u, v in edges:
        adj.setdefault(u, []).append(v)

    def dfs(u):
        if u in visited:
            return
        visited.add(u)
        for v in adj.get(u, []):
            dfs(v)
        order.append(u)

    for n in nodes:
        dfs(n)
    order.reverse()
    return order
