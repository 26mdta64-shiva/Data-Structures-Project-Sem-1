# data_structures.py
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional, List, Dict, Tuple


# ---------- Phase 1: Stack ----------

class Stack:
    """Simple LIFO stack implemented on top of a Python list."""

    def __init__(self) -> None:
        self._items: List[Any] = []

    def push(self, item: Any) -> None:
        self._items.append(item)

    def pop(self) -> Any:
        if self.is_empty():
            raise IndexError("Pop from empty stack")
        return self._items.pop()

    def peek(self) -> Any:
        if self.is_empty():
            return None
        return self._items[-1]

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"Stack({self._items})"


# ---------- Phase 1: Queue ----------

class Queue:
    """Simple FIFO queue implemented on top of a Python list."""

    def __init__(self) -> None:
        self._items: List[Any] = []

    def enqueue(self, item: Any) -> None:
        self._items.append(item)

    def dequeue(self) -> Any:
        if self.is_empty():
            raise IndexError("Dequeue from empty queue")
        return self._items.pop(0)

    def peek(self) -> Any:
        if self.is_empty():
            return None
        return self._items[0]

    @property
    def front(self) -> Any:
        return self.peek()

    @property
    def rear(self) -> Any:
        return None if self.is_empty() else self._items[-1]

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def to_list(self) -> List[Any]:
        return self._items[:]

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"Queue({self._items})"


# ---------- Phase 1: Linked List ----------

@dataclass
class DonationRecord:
    """A single donation event for a donor."""
    date: str   # ISO date string, e.g. "2026-08-24"
    units: int  # number of units donated


class DonationNode:
    """Node for a singly linked list of donations."""

    def __init__(
        self,
        record: DonationRecord,
        next_node: Optional["DonationNode"] = None,
    ) -> None:
        self.record = record
        self.next: Optional[DonationNode] = next_node


class LinkedList:
    """Singly linked list to represent a donor's donation history."""

    def __init__(self) -> None:
        self.head: Optional[DonationNode] = None
        self.tail: Optional[DonationNode] = None

    def append(self, record: DonationRecord) -> None:
        """Append a donation record at the end of the list."""
        new_node = DonationNode(record)
        if self.head is None:
            self.head = self.tail = new_node
            return

        if self.tail is None:
            raise RuntimeError("Linked-list tail invariant is broken.")
        self.tail.next = new_node
        self.tail = new_node

    def delete_at(self, index: int) -> DonationRecord:
        """Delete and return the donation record at a zero-based index."""
        if index < 0 or self.head is None:
            raise IndexError("Linked-list index out of range")

        if index == 0:
            deleted_node = self.head
            self.head = deleted_node.next
            if self.head is None:
                self.tail = None
            return deleted_node.record

        previous = self.head
        for _ in range(index - 1):
            if previous.next is None:
                raise IndexError("Linked-list index out of range")
            previous = previous.next

        if previous.next is None:
            raise IndexError("Linked-list index out of range")

        deleted_node = previous.next
        previous.next = deleted_node.next
        if deleted_node is self.tail:
            self.tail = previous
        return deleted_node.record

    def to_list(self) -> List[DonationRecord]:
        """Convert the linked list into a Python list for easy display."""
        records: List[DonationRecord] = []
        current = self.head
        while current is not None:
            records.append(current.record)
            current = current.next
        return records

    def count_iterative(self) -> int:
        """Demonstrate iterative traversal over the list."""
        count = 0
        current = self.head
        while current is not None:
            count += 1
            current = current.next
        return count

    def _count_recursive(self, node: Optional[DonationNode]) -> int:
        """Internal helper for recursive count."""
        if node is None:
            return 0
        return 1 + self._count_recursive(node.next)

    def count_recursive(self) -> int:
        """Public method to count nodes using recursion."""
        return self._count_recursive(self.head)

    def __repr__(self) -> str:
        return f"LinkedList({self.to_list()})"


# ---------- Phase 2: Binary Search Tree (BST) ----------

class BSTNode:
    """Node in a Binary Search Tree."""

    def __init__(self, key: str, value: Any) -> None:
        self.key = key
        self.value = value
        self.left: Optional[BSTNode] = None
        self.right: Optional[BSTNode] = None

    def __repr__(self) -> str:
        return f"BSTNode(key={self.key})"


class BST:
    """
    Simple Binary Search Tree keyed by strings (e.g., Donor ID).
    Supports insert, search, delete, and inorder traversal.
    """

    def __init__(self) -> None:
        self.root: Optional[BSTNode] = None

    # ---- Insert ----
    def insert(self, key: str, value: Any) -> None:
        """Insert or update a node with the given key."""
        self.root = self._insert_recursive(self.root, key, value)

    def _insert_recursive(
        self,
        node: Optional[BSTNode],
        key: str,
        value: Any,
    ) -> BSTNode:
        if node is None:
            return BSTNode(key, value)

        if key < node.key:
            node.left = self._insert_recursive(node.left, key, value)
        elif key > node.key:
            node.right = self._insert_recursive(node.right, key, value)
        else:
            # Key already exists → update value
            node.value = value
        return node

    # ---- Search ----
    def search(self, key: str) -> Optional[Any]:
        """Search for a key and return its value or None."""
        node = self._search_recursive(self.root, key)
        return node.value if node is not None else None

    def _search_recursive(
        self,
        node: Optional[BSTNode],
        key: str,
    ) -> Optional[BSTNode]:
        if node is None:
            return None
        if key == node.key:
            return node
        if key < node.key:
            return self._search_recursive(node.left, key)
        return self._search_recursive(node.right, key)

    # ---- Delete ----
    def delete(self, key: str) -> None:
        """Delete a node by key if it exists."""
        self.root = self._delete_recursive(self.root, key)

    def _delete_recursive(
        self,
        node: Optional[BSTNode],
        key: str,
    ) -> Optional[BSTNode]:
        if node is None:
            return None

        if key < node.key:
            node.left = self._delete_recursive(node.left, key)
        elif key > node.key:
            node.right = self._delete_recursive(node.right, key)
        else:
            # Found node to delete
            if node.left is None and node.right is None:
                return None
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left

            # Two children: replace with inorder successor
            successor = self._min_value_node(node.right)
            node.key = successor.key
            node.value = successor.value
            node.right = self._delete_recursive(node.right, successor.key)

        return node

    def _min_value_node(self, node: BSTNode) -> BSTNode:
        current = node
        while current.left is not None:
            current = current.left
        return current

    # ---- Traversal ----
    def inorder(self) -> List[Tuple[str, Any]]:
        """Return list of (key, value) tuples in sorted key order."""
        result: List[Tuple[str, Any]] = []
        self._inorder_recursive(self.root, result)
        return result

    def _inorder_recursive(
        self,
        node: Optional[BSTNode],
        acc: List[Tuple[str, Any]],
    ) -> None:
        if node is None:
            return
        self._inorder_recursive(node.left, acc)
        acc.append((node.key, node.value))
        self._inorder_recursive(node.right, acc)

    def preorder(self) -> List[Tuple[str, Any]]:
        result: List[Tuple[str, Any]] = []

        def visit(node: Optional[BSTNode]) -> None:
            if node is None:
                return
            result.append((node.key, node.value))
            visit(node.left)
            visit(node.right)

        visit(self.root)
        return result

    def postorder(self) -> List[Tuple[str, Any]]:
        result: List[Tuple[str, Any]] = []

        def visit(node: Optional[BSTNode]) -> None:
            if node is None:
                return
            visit(node.left)
            visit(node.right)
            result.append((node.key, node.value))

        visit(self.root)
        return result

    def traversal_trace(self, order: str) -> List[Dict[str, Any]]:
        normalized_order = order.strip().casefold()
        if normalized_order not in {"inorder", "preorder", "postorder"}:
            raise ValueError(f"Unsupported BST traversal order: {order!r}.")

        trace: List[Dict[str, Any]] = []
        visited: List[str] = []

        def record(node: BSTNode, action: str) -> None:
            trace.append(
                {
                    "order": normalized_order,
                    "current": node.key,
                    "visited": visited.copy(),
                    "action": action,
                    "detail": f"{action}: {node.key}",
                }
            )

        def visit(node: Optional[BSTNode]) -> None:
            if node is None:
                return
            if normalized_order == "preorder":
                visited.append(node.key)
                record(node, "Visit")
                visit(node.left)
                visit(node.right)
            elif normalized_order == "inorder":
                visit(node.left)
                visited.append(node.key)
                record(node, "Visit")
                visit(node.right)
            else:
                visit(node.left)
                visit(node.right)
                visited.append(node.key)
                record(node, "Visit")

        visit(self.root)
        if not trace:
            trace.append(
                {
                    "order": normalized_order,
                    "current": None,
                    "visited": [],
                    "action": "Empty",
                    "detail": "The donor BST is empty.",
                }
            )
        return trace


# ---------- Phase 2: Graph (Adjacency List) + BFS/DFS ----------

class GraphAdjList:
    """
    Simple adjacency list graph for blood type compatibility.
    Vertices are strings (e.g., "A+", "O-").
    """

    def __init__(self) -> None:
        self.adj: Dict[str, List[str]] = {}

    def add_vertex(self, v: str) -> None:
        if v not in self.adj:
            self.adj[v] = []

    def add_edge(self, u: str, v: str) -> None:
        """Add directed edge u -> v."""
        self.add_vertex(u)
        self.add_vertex(v)
        if v not in self.adj[u]:
            self.adj[u].append(v)

    def vertices(self) -> List[str]:
        return list(self.adj.keys())

    def neighbors(self, v: str) -> List[str]:
        return self.adj.get(v, [])

    def reversed(self) -> "GraphAdjList":
        """Return a graph with every directed edge reversed."""
        reverse_graph = GraphAdjList()
        for vertex in self.adj:
            reverse_graph.add_vertex(vertex)
        for source, destinations in self.adj.items():
            for destination in destinations:
                reverse_graph.add_edge(destination, source)
        return reverse_graph

    # ---- BFS ----
    def bfs(self, start: str, trace=None) -> List[str]:
        """Breadth-First Search traversal from start vertex."""
        if start not in self.adj:
            return []

        visited: List[str] = []
        queue: List[str] = [start]
        traversal_edges = []

        def record(current, action, current_edges=()):
            if trace is None:
                return
            trace.append(
                {
                    "algorithm": "BFS",
                    "action": action,
                    "current": current,
                    "frontier": queue.copy(),
                    "visited_order": visited.copy(),
                    "visit_no": {
                        vertex: index + 1
                        for index, vertex in enumerate(visited)
                    },
                    "current_edges": list(current_edges),
                    "frontier_edges": [
                        edge
                        for edge in traversal_edges
                        if edge[1] in queue
                    ],
                    "traversal_edges": traversal_edges.copy(),
                    "detail": f"{action}: {current}.",
                }
            )

        while queue:
            current = queue.pop(0)
            record(current, "Dequeue")
            if current not in visited:
                visited.append(current)
                record(current, "Visit")
                for neighbor in self.adj.get(current, []):
                    if neighbor not in visited:
                        queue.append(neighbor)
                        edge = (current, neighbor)
                        traversal_edges.append(edge)
                        record(neighbor, "Enqueue", (edge,))
        return visited

    # ---- DFS ----
    def dfs(self, start: str, trace=None) -> List[str]:
        """Depth-First Search traversal from start vertex."""
        visited: List[str] = []
        traversal_edges = []
        path: List[str] = []

        def _dfs(v: str, incoming_edge=None) -> None:
            if v in visited:
                if trace is not None:
                    trace.append(
                        {
                            "algorithm": "DFS",
                            "action": "Skip visited",
                            "current": v,
                            "frontier": path.copy(),
                            "visited_order": visited.copy(),
                            "visit_no": {
                                vertex: index + 1
                                for index, vertex in enumerate(visited)
                            },
                            "current_edges": [],
                            "frontier_edges": [],
                            "traversal_edges": traversal_edges.copy(),
                            "detail": f"Skip {v}; it was already visited.",
                        }
                    )
                return
            visited.append(v)
            path.append(v)
            if incoming_edge is not None:
                traversal_edges.append(incoming_edge)
            if trace is not None:
                trace.append(
                    {
                        "algorithm": "DFS",
                        "action": "Visit",
                        "current": v,
                        "frontier": path.copy(),
                        "visited_order": visited.copy(),
                        "visit_no": {
                            vertex: index + 1
                            for index, vertex in enumerate(visited)
                        },
                        "current_edges": [incoming_edge] if incoming_edge else [],
                        "frontier_edges": [],
                        "traversal_edges": traversal_edges.copy(),
                        "detail": f"Visit {v} and explore its neighbors.",
                    }
                )
            for neighbor in self.adj.get(v, []):
                _dfs(neighbor, (v, neighbor))
            path.pop()

        if start in self.adj:
            _dfs(start)
        return visited

    def __repr__(self) -> str:
        return f"GraphAdjList({self.adj})"


# ---------- Phase 3: Request priority max-heap ----------

class MaxHeap:
    """Binary max-heap for hospital requests ordered by urgency and tie-breaks."""

    def __init__(self) -> None:
        self.data: List[Any] = []

    @staticmethod
    def _priority(request: Any) -> Tuple[int, int, float]:
        urgency = request.urgency_score()
        units = request.units_required
        try:
            requested_at = datetime.fromisoformat(request.requested_at).timestamp()
        except (TypeError, ValueError, OverflowError):
            requested_at = float("inf")
        return urgency, units, -requested_at

    @staticmethod
    def _trace_snapshot(items: List[Any]) -> List[Tuple[Any, ...]]:
        return [
            (
                request.request_id,
                request.hospital_name,
                request.blood_type,
                request.units_required,
                request.urgency_label,
                request.urgency_score(),
                MaxHeap._priority(request),
            )
            for request in items
        ]

    @staticmethod
    def _record_trace(trace, operation, detail, items, indices=()):
        if trace is not None:
            trace.append(
                {
                    "operation": operation,
                    "detail": detail,
                    "indices": tuple(indices),
                    "heap": MaxHeap._trace_snapshot(items),
                }
            )

    def insert(self, request: Any, trace=None) -> None:
        self.data.append(request)
        index = len(self.data) - 1
        self._record_trace(
            trace,
            "insert",
            f"Insert request {request.request_id} at index {index}.",
            self.data,
            (index,),
        )
        while index > 0:
            parent = (index - 1) // 2
            if self._priority(self.data[index]) <= self._priority(
                self.data[parent]
            ):
                break
            self.data[index], self.data[parent] = (
                self.data[parent],
                self.data[index],
            )
            self._record_trace(
                trace,
                "swap",
                f"Swap child index {index} with parent index {parent}.",
                self.data,
                (index, parent),
            )
            index = parent

    def peek(self) -> Any:
        return self.data[0] if self.data else None

    def extract_max(self, trace=None) -> Any:
        if not self.data:
            raise IndexError("Extract from empty heap")
        maximum = self.data[0]
        self._record_trace(
            trace,
            "extract_root",
            f"Extract highest-priority request {maximum.request_id}.",
            self.data,
            (0,),
        )
        last = self.data.pop()
        if not self.data:
            self._record_trace(
                trace,
                "extracted",
                f"Remove {maximum.request_id}; the heap is now empty.",
                self.data,
            )
            return maximum
        self.data[0] = last
        self._record_trace(
            trace,
            "move_last_to_root",
            f"Move the last request {last.request_id} to the root.",
            self.data,
            (0,),
        )

        index = 0
        while True:
            left = 2 * index + 1
            right = left + 1
            largest = index
            if (
                left < len(self.data)
                and self._priority(self.data[left])
                > self._priority(self.data[largest])
            ):
                largest = left
            if (
                right < len(self.data)
                and self._priority(self.data[right])
                > self._priority(self.data[largest])
            ):
                largest = right
            if largest == index:
                break
            self.data[index], self.data[largest] = (
                self.data[largest],
                self.data[index],
            )
            self._record_trace(
                trace,
                "swap",
                f"Swap index {index} with child index {largest}.",
                self.data,
                (index, largest),
            )
            index = largest
        self._record_trace(
            trace,
            "extracted",
            f"Remove {maximum.request_id}; restore the max-heap property.",
            self.data,
        )
        return maximum

    def is_empty(self) -> bool:
        return not self.data

    def to_list(self) -> List[Any]:
        return self.data[:]

    def __len__(self) -> int:
        return len(self.data)