"""Semantic networks: typed nodes, labelled edges, marker propagation,
property inheritance with exceptions, and saturation.

Ported from the original ``reseau_semantique_medical.py`` TP file.
"""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Optional


class Node:
    """A node in the semantic network."""

    def __init__(self, name: str, node_type: str = "concept"):
        self.name = name
        self.node_type = node_type
        self.properties: dict = {}
        self.exceptions: set = set()

    def add_property(self, prop: str, value):
        self.properties[prop] = value

    def add_exception(self, prop: str):
        self.exceptions.add(prop)

    def __repr__(self):
        return f"Node({self.name!r}, type={self.node_type!r})"


class SemanticNetwork:
    """Semantic network with marker propagation, inheritance, exceptions."""

    LINK_ISA = "is-a"
    LINK_AKO = "a-kind-of"
    LINK_HAS = "has"
    LINK_CAUSES = "causes"
    LINK_TREATS = "treats"
    LINK_TRANSMITS = "transmitted-by"
    LINK_PRODUCED_BY = "produced-by"
    LINK_PART_OF = "part-of"
    LINK_DISTINCT = "distinct-from"
    LINK_BELIEVES = "believes"
    LINK_WANTS = "wants"
    LINK_KNOWS = "knows"
    LINK_EXCEPTION = "exception"
    LINK_TYPICALLY = "typically"

    HIERARCHY_LINKS = frozenset({LINK_ISA, LINK_AKO})

    def __init__(self, name: str = "Semantic Network"):
        self.name = name
        self.nodes: dict[str, Node] = {}
        self.edges: dict[str, list] = defaultdict(list)
        self.reverse_edges: dict[str, list] = defaultdict(list)

    # -- construction ---------------------------------------------------
    def add_node(self, name: str, node_type: str = "concept", **props) -> Node:
        if name not in self.nodes:
            self.nodes[name] = Node(name, node_type)
        node = self.nodes[name]
        for k, v in props.items():
            node.add_property(k, v)
        return node

    def add_edge(self, source: str, target: str, link_type: str,
                 is_default: bool = False, is_exception: bool = False):
        for n in (source, target):
            if n not in self.nodes:
                self.add_node(n)
        entry = (target, link_type, is_default, is_exception)
        if entry not in self.edges[source]:
            self.edges[source].append(entry)
            self.reverse_edges[target].append(
                (source, link_type, is_default, is_exception))
        if is_exception:
            self.nodes[source].add_exception(link_type)

    # -- marker propagation ----------------------------------------------
    def marker_propagation(self, start_nodes: list[str], target_relation: str,
                           direction: str = "forward",
                           verbose: bool = False) -> list[str]:
        if direction not in ("forward", "backward"):
            raise ValueError("direction must be 'forward' or 'backward'")
        visited: set[str] = set()
        queue: deque[tuple[str, int]] = deque()
        results: list[str] = []

        for s in start_nodes:
            if s in self.nodes:
                queue.append((s, 0))
                visited.add(s)

        graph = self.edges if direction == "forward" else self.reverse_edges

        while queue:
            current, _depth = queue.popleft()
            for neighbour, ltype, _is_def, is_exc in graph.get(current, []):
                if ltype != target_relation or is_exc:
                    continue
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append((neighbour, 0))
                    if neighbour not in start_nodes:
                        results.append(neighbour)
        return results

    # -- inheritance ------------------------------------------------------
    def ancestors(self, node_name: str) -> list[str]:
        """All ancestors via is-a / a-kind-of, BFS order (nearest first)."""
        ancestors: list[str] = []
        visited = {node_name}
        queue = deque([node_name])
        while queue:
            current = queue.popleft()
            for tgt, ltype, _, _ in self.edges.get(current, []):
                if ltype in self.HIERARCHY_LINKS and tgt not in visited:
                    visited.add(tgt)
                    ancestors.append(tgt)
                    queue.append(tgt)
        return ancestors

    def inherit_properties(self, node_name: str,
                           respect_exceptions: bool = True,
                           verbose: bool = False) -> dict:
        """All properties of a node: own + inherited.
        Returns {prop: (value, source, is_default)}."""
        if node_name not in self.nodes:
            return {}
        node = self.nodes[node_name]
        inherited: dict[str, tuple] = {}

        for prop, val in node.properties.items():
            inherited[prop] = (val, node_name, False)

        blocked = set(node.exceptions) if respect_exceptions else set()

        for ancestor in self.ancestors(node_name):
            anc_node = self.nodes[ancestor]
            for prop, val in anc_node.properties.items():
                if prop in blocked or prop in inherited:
                    continue
                is_def = prop in getattr(anc_node, "_default_props", set())
                inherited[prop] = (val, ancestor, is_def)
        return inherited

    def saturate(self, verbose: bool = False) -> int:
        """Infer missing properties for every node. Returns #new facts."""
        new_facts = 0
        for node_name in list(self.nodes.keys()):
            inherited = self.inherit_properties(node_name,
                                                respect_exceptions=True,
                                                verbose=False)
            node = self.nodes[node_name]
            for prop, (val, _src, _d) in inherited.items():
                if prop not in node.properties:
                    node.properties[prop] = val
                    new_facts += 1
        return new_facts

    def propagate_with_exception_inhibition(self, start_node: str,
                                            relation: str,
                                            verbose: bool = False) -> list[str]:
        """Marker propagation stopping at nodes/edges with exceptions."""
        visited = {start_node}
        queue = deque([(start_node, 0)])
        results: list[str] = []
        while queue:
            current, _ = queue.popleft()
            for tgt, ltype, is_def, is_exc in self.edges.get(current, []):
                if ltype != relation:
                    continue
                tgt_node = self.nodes.get(tgt)
                if (tgt_node and relation in tgt_node.exceptions) or is_exc:
                    continue
                if tgt not in visited:
                    visited.add(tgt)
                    queue.append((tgt, 0))
                    if tgt != start_node:
                        results.append(tgt)
        return results

    # -- queries -----------------------------------------------------------
    def subclasses_and_instances(self, concept: str) -> list[str]:
        return (self.marker_propagation([concept], self.LINK_ISA, "backward")
                + self.marker_propagation([concept], self.LINK_AKO, "backward"))

    def instances_of(self, concept: str) -> list[str]:
        """Nodes reachable backwards from concept via is-a."""
        return self.marker_propagation([concept], self.LINK_ISA, "backward")

    def describe(self) -> str:
        n_edges = sum(len(v) for v in self.edges.values())
        return (f"{self.name}: {len(self.nodes)} nodes, {n_edges} edges")


# ----------------------------------------------------------------------
#  Domain-specific QA helper (generic version of the original MedicalQA)
# ----------------------------------------------------------------------

class NetworkQA:
    """Convenience query interface over a SemanticNetwork."""

    def __init__(self, network: SemanticNetwork):
        self.rs = network

    def types_of(self, node: str) -> list[str]:
        return self.rs.ancestors(node)

    def property_of(self, node: str, prop: str):
        props = self.rs.inherit_properties(node, verbose=False)
        return props.get(prop, (None, None, False))[0]

    def all_properties(self, node: str) -> dict:
        return {p: v[0] for p, v in
                self.rs.inherit_properties(node, verbose=False).items()}

    def related_by(self, node: str, relation: str,
                   direction: str = "forward") -> list[str]:
        return self.rs.marker_propagation([node], relation, direction)

    def treatments_for(self, node: str) -> list[str]:
        """Treatments applicable to a node, via its type ancestors."""
        starts = [node] + self.rs.ancestors(node)
        return self.rs.marker_propagation(
            starts, self.rs.LINK_TREATS, "backward")

    def diseases_treated_by(self, treatment: str) -> list[str]:
        return self.rs.marker_propagation(
            [treatment], self.rs.LINK_TREATS, "forward")

    def report(self, entity: str) -> dict:
        if entity not in self.rs.nodes:
            return {"error": f"'{entity}' not found"}
        node = self.rs.nodes[entity]
        return {
            "name": entity,
            "node_type": node.node_type,
            "direct_properties": dict(node.properties),
            "exceptions": sorted(node.exceptions),
            "ancestors": self.rs.ancestors(entity),
            "inherited_properties": self.all_properties(entity),
        }
