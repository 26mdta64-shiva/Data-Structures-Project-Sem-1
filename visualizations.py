import graphviz
import html


def render_linked_list(history_records):
    dot = graphviz.Digraph()
    dot.attr(rankdir="LR")

    if not history_records:
        dot.node("empty", "Empty History")
        return dot

    for index, record in enumerate(history_records):
        dot.node(
            f"n{index}",
            f"{record.date}\n{record.units} unit(s)",
            shape="box",
            style="rounded,filled",
            fillcolor="#eef4ff",
        )
        if index:
            dot.edge(f"n{index - 1}", f"n{index}")
    return dot


def render_linked_list_step(records, current_index=None, visited_indices=()):
    dot = graphviz.Digraph()
    dot.attr(rankdir="LR", bgcolor="transparent", nodesep="0.25")
    dot.attr("edge", color="#64748b", arrowsize="0.7")
    dot.node("head", "HEAD", shape="plaintext", fontname="Arial")
    if not records:
        dot.node(
            "null",
            "NULL\nEmpty list",
            shape="box",
            style="rounded,filled",
            fillcolor="#f1f5f9",
        )
        dot.edge("head", "null")
        return dot

    visited = set(visited_indices)
    for index, record in enumerate(records):
        if index == current_index:
            fill, border = "#FEF3C7", "#F59E0B"
        elif index in visited:
            fill, border = "#DCFCE7", "#16A34A"
        else:
            fill, border = "#EFF6FF", "#64748B"
        dot.node(
            f"node_{index}",
            (
                f"{record.date}\n{record.units} unit(s)\n"
                f"{'TAIL · ' if index == len(records) - 1 else ''}next →"
            ),
            shape="box",
            style="rounded,filled",
            fillcolor=fill,
            color=border,
        )
        if index == 0:
            dot.edge("head", "node_0", label="head")
        else:
            dot.edge(f"node_{index - 1}", f"node_{index}", label="next")
    dot.node("null", "NULL", shape="plaintext", fontname="Arial")
    dot.edge(f"node_{len(records) - 1}", "null", label="next")
    return dot


def render_request_queue_step(queue_items, request_by_id, current_front=None):
    dot = graphviz.Digraph()
    dot.attr(rankdir="LR", bgcolor="transparent", nodesep="0.3")
    dot.attr("edge", color="#64748b", arrowsize="0.7")
    if not queue_items:
        dot.node("front", "FRONT = REAR", shape="plaintext")
        dot.node(
            "empty",
            "Empty Queue",
            shape="box",
            style="rounded,filled",
            fillcolor="#f1f5f9",
        )
        dot.edge("front", "empty")
        return dot

    dot.node("front", "FRONT", shape="plaintext")
    dot.node("rear", "REAR", shape="plaintext")
    for index, item in enumerate(queue_items):
        request_id = item.split(" | ", 1)[0].strip().casefold()
        request = request_by_id.get(request_id)
        if request is None:
            label = html.escape(item)
            color = "#fee2e2"
        else:
            if isinstance(request, dict):
                display_id = request["request_id"]
                hospital = request["hospital_name"]
                blood_type = request["blood_type"]
                units = request["units_required"]
                urgency = request["urgency_label"]
            else:
                display_id = request.request_id
                hospital = request.hospital_name
                blood_type = request.blood_type
                units = request.units_required
                urgency = request.urgency_label
            label = (
                f"{html.escape(display_id)} | {html.escape(hospital)}\n"
                f"{html.escape(blood_type)} · {units} unit(s) · "
                f"{html.escape(urgency)}\nnext →"
            )
            color = "#FEF3C7" if request_id == current_front else "#EFF6FF"
        dot.node(
            f"queue_{index}",
            label,
            shape="box",
            style="rounded,filled",
            fillcolor=color,
            color="#F59E0B" if request_id == current_front else "#64748B",
        )
        if index == 0:
            dot.edge("front", f"queue_{index}")
        if index:
            dot.edge(f"queue_{index - 1}", f"queue_{index}")
        if index == len(queue_items) - 1:
            dot.edge(f"queue_{index}", "rear")
    return dot


def render_compatibility_graph(graph, state=None):
    dot = graphviz.Digraph()
    dot.attr(rankdir="LR", bgcolor="transparent", overlap="false", splines="true")
    dot.attr("node", shape="ellipse", style="filled", fontname="Arial")
    dot.attr("edge", color="#94a3b8", arrowsize="0.7")
    state = state or {}
    current = state.get("current")
    visited = set(state.get("visited", ()))
    discovered = set(state.get("discovered", ()))
    newly_discovered = set(state.get("newly_discovered", ()))
    for vertex in graph.vertices():
        if vertex == current:
            fill = "#FEF3C7"
        elif vertex in newly_discovered:
            fill = "#c4b5fd"
        elif vertex in visited:
            fill = "#DCFCE7"
        elif vertex in discovered:
            fill = "#bfdbfe"
        else:
            fill = "#f1f5f9"
        dot.node(vertex, vertex, fillcolor=fill)
    for source, destinations in graph.adj.items():
        for destination in destinations:
            dot.edge(source, destination)
    return dot


def render_heap_snapshot(heap_snapshot, highlighted_index=None):
    dot = graphviz.Digraph()
    dot.attr(rankdir="TB", bgcolor="transparent", nodesep="0.3", ranksep="0.45")
    dot.attr("edge", color="#94a3b8", arrowsize="0.65")
    if not heap_snapshot:
        dot.node(
            "empty",
            "Empty heap",
            shape="box",
            style="rounded,filled",
            fillcolor="#f1f5f9",
        )
        return dot

    fills = {"Critical": "#fde2e5", "Urgent": "#fff0d9", "Routine": "#def4e8"}
    for index, entry in enumerate(heap_snapshot):
        request_id, hospital, blood_type, units, urgency, score, _ = entry
        dot.node(
            f"heap_{index}",
            (
                f"[{index}] {request_id}\n{hospital}\n"
                f"{blood_type} · {units} unit(s)\n{urgency} | score {score}"
            ),
            shape="box",
            style="rounded,filled",
            fillcolor=(
                "#FEF3C7"
                if index == highlighted_index
                else fills.get(urgency, "#f1f5f9")
            ),
            color="#D6284F" if index == highlighted_index else "#E2E8F0",
        )
        if index:
            dot.edge(f"heap_{(index - 1) // 2}", f"heap_{index}")
    return dot


def render_queue(queue_items):
    dot = graphviz.Digraph()
    dot.attr(rankdir="LR", bgcolor="transparent", nodesep="0.3")
    dot.attr("edge", color="#64748B", arrowsize="0.7")

    if not queue_items:
        dot.node("front", "FRONT = REAR", shape="plaintext", fontname="Arial")
        dot.node(
            "empty",
            "Empty Queue",
            shape="box",
            style="rounded,filled",
            fillcolor="#F1F5F9",
        )
        dot.edge("front", "empty")
        return dot

    dot.node("front", "FRONT", shape="plaintext", fontname="Arial")
    dot.node("rear", "REAR", shape="plaintext", fontname="Arial")
    for i, item in enumerate(queue_items):
        label = str(item)
        color = "#FEE2E2" if i == 0 else "#EFF6FF"
        dot.node(
            f"q{i}",
            label,
            shape="box",
            style="filled,rounded",
            fillcolor=color,
            color="#D6284F" if i == 0 else "#64748B",
        )
        if i == 0:
            dot.edge("front", f"q{i}", label="dequeue")
        else:
            dot.edge(f"q{i-1}", f"q{i}")
        if i == len(queue_items) - 1:
            dot.edge(f"q{i}", "rear", label="enqueue")

    return dot


def render_stack(stack_items):
    dot = graphviz.Digraph()
    dot.attr(rankdir="TB", bgcolor="transparent", nodesep="0.18", ranksep="0.25")
    dot.attr("edge", color="#64748B", arrowsize="0.65")

    if not stack_items:
        dot.node("top", "TOP", shape="plaintext", fontname="Arial")
        dot.node(
            "empty",
            "NULL\nEmpty Stack",
            shape="box",
            style="rounded,filled",
            fillcolor="#F1F5F9",
            color="#E2E8F0",
        )
        dot.edge("top", "empty")
        return dot

    dot.node("top", "TOP", shape="plaintext", fontname="Arial")
    for index, item in enumerate(reversed(stack_items)):
        is_top = index == 0
        dot.node(
            f"s{index}",
            str(item),
            shape="box",
            style="rounded,filled",
            fillcolor="#FEF3C7" if is_top else "#EFF6FF",
            color="#F59E0B" if is_top else "#BFDBFE",
        )
        if index:
            dot.edge(f"s{index - 1}", f"s{index}")
    dot.edge("top", "s0")
    dot.node("bottom", "BOTTOM", shape="plaintext", fontname="Arial")
    dot.edge(f"s{len(stack_items) - 1}", "bottom")

    return dot


def render_bst(root, highlighted_keys=None, target_key=None):
    dot = graphviz.Digraph()
    dot.attr(rankdir="TB")
    dot.attr("node", fontname="Helvetica")
    highlighted_keys = set(highlighted_keys or [])

    if root is None:
        dot.node("empty", "BST Empty")
        return dot

    def add_nodes(node):
        if not node:
            return

        donor = getattr(node, "donor", None)
        if donor is None:
            donor = getattr(node, "value", None)
        if donor is not None and hasattr(donor, "donor_id"):
            donor_label = f"{donor.donor_id} - {donor.name}"
            if isinstance(node.key, tuple) and len(node.key) == 3:
                key_label = (
                    f"({node.key[0]:.1f}, {node.key[1]}, {node.key[2]})"
                )
            else:
                key_label = str(node.key)
            label = f"Key: {key_label}\n{donor_label}"
        else:
            label = str(node.key)
        if node.key == target_key:
            fill = "#DCFCE7"
        elif node.key in highlighted_keys:
            fill = "#FEF3C7"
        else:
            fill = "#EFF6FF"
        dot.node(
            str(id(node)),
            label,
            shape="ellipse",
            style="filled",
            fillcolor=fill,
        )

        if node.left:
            add_nodes(node.left)
            dot.edge(str(id(node)), str(id(node.left)), label="L")

        if node.right:
            add_nodes(node.right)
            dot.edge(str(id(node)), str(id(node.right)), label="R")

    add_nodes(root)
    return dot


def render_linear_search_step(donors, target_name, checked_index):
    dot = graphviz.Digraph()
    dot.attr(rankdir="LR")
    normalized_target = target_name.strip().casefold()

    if not donors:
        dot.node("empty", "No donors")
        return dot

    for index, donor in enumerate(donors):
        donor_name = donor["name"] if isinstance(donor, dict) else donor.name
        donor_id = donor["donor_id"] if isinstance(donor, dict) else donor.donor_id
        if index < checked_index:
            color = (
                "#DCFCE7"
                if donor_name.strip().casefold() == normalized_target
                else "#E2E8F0"
            )
        elif index == checked_index:
            color = (
                "#DCFCE7"
                if donor_name.strip().casefold() == normalized_target
                else "#FEF3C7"
            )
        else:
            color = "#EFF6FF"
        dot.node(
            f"donor_{index}",
            f"Index {index}\n{donor_name}\n{donor_id}",
            shape="box",
            style="filled,rounded",
            fillcolor=color,
        )
        if index:
            dot.edge(f"donor_{index - 1}", f"donor_{index}")

    return dot


def render_binary_search_step(sorted_items, target_key, step_data):
    dot = graphviz.Digraph()
    dot.attr(rankdir="LR")

    if not sorted_items:
        dot.node("empty", "No donors in BST")
        return dot

    left = step_data["left"]
    right = step_data["right"]
    mid = step_data["mid"]

    for index, (key, _) in enumerate(sorted_items):
        if index == mid:
            color = "#DCFCE7" if key == target_key else "#FEF3C7"
        elif left <= index <= right:
            color = "#EFF6FF"
        else:
            color = "#E2E8F0"
        dot.node(
            f"item_{index}",
            f"{index}: {key}",
            shape="box",
            style="filled,rounded",
            fillcolor=color,
        )
        if index:
            dot.edge(f"item_{index - 1}", f"item_{index}")

    return dot


def render_merge_sort_step(step_data):
    dot = graphviz.Digraph()
    dot.attr(rankdir="TB")
    if step_data.get("operation") == "split":
        dot.node(
            "input",
            "Current input\n" + " | ".join(
                f"{donor.name} ({donor.donor_id})"
                for donor in step_data.get("input", ())
            ),
            shape="box",
            style="rounded,filled",
            fillcolor="#fef3c7",
        )
    split_label = (
        "half"
        if step_data.get("operation") == "split"
        else "sorted half"
    )
    groups = [
        ("left", f"Left {split_label}", step_data["left"], "#EFF6FF"),
        ("right", f"Right {split_label}", step_data["right"], "#EFF6FF"),
        ("merged", "Merged result", step_data["merged"], "#DCFCE7"),
    ]
    for group_id, title, donors, color in groups:
        with dot.subgraph(name=f"cluster_{group_id}") as cluster:
            cluster.attr(label=title)
            if not donors:
                cluster.node(f"{group_id}_empty", "Empty")
            for index, donor in enumerate(donors):
                cluster.node(
                    f"{group_id}_{index}",
                    f"{donor.name}\n{donor.hemoglobin:.1f} g/dL | "
                    f"{donor.history.count_iterative()} donations",
                    shape="box",
                    style="filled,rounded",
                    fillcolor=color,
                )
                if index:
                    cluster.edge(f"{group_id}_{index - 1}", f"{group_id}_{index}")
    if step_data.get("detail"):
        dot.node(
            "detail",
            f"Step {step_data['step']}: {step_data['detail']}",
            shape="note",
            fillcolor="#f8fafc",
        )
    return dot


def render_quick_sort_step(step_data):
    dot = graphviz.Digraph()
    dot.attr(rankdir="TB")
    groups = [
        ("less", "Less than pivot", step_data["less"], "#EFF6FF"),
        ("equal", "Equal to pivot", step_data["equal"], "#FEF3C7"),
        ("greater", "Greater than pivot", step_data["greater"], "#EFF6FF"),
        ("merged", "Combined result", step_data["merged"], "#DCFCE7"),
    ]
    for group_id, title, requests, color in groups:
        with dot.subgraph(name=f"cluster_{group_id}") as cluster:
            cluster.attr(label=title)
            if not requests:
                cluster.node(f"{group_id}_empty", "Empty")
            for index, request in enumerate(requests):
                cluster.node(
                    f"{group_id}_{index}",
                    f"{request.request_id}\n{request.urgency_label} | "
                    f"{request.units_required} unit(s)",
                    shape="box",
                    style="filled,rounded",
                    fillcolor=color,
                )
                if index:
                    cluster.edge(f"{group_id}_{index - 1}", f"{group_id}_{index}")
    if step_data.get("current"):
        with dot.subgraph(name="cluster_current") as current_group:
            current_group.attr(label="Current subarray")
            for index, request in enumerate(step_data["current"]):
                fill = (
                    "#FEF3C7"
                    if request is step_data.get("current_item")
                    or request is step_data.get("pivot")
                    else "#e2e8f0"
                )
                current_group.node(
                    f"current_{index}",
                    f"{request.request_id}\n{request.urgency_label} | "
                    f"{request.units_required} unit(s)",
                    shape="box",
                    style="filled,rounded",
                    fillcolor=fill,
                )
                if index:
                    current_group.edge(f"current_{index - 1}", f"current_{index}")
    if step_data.get("detail"):
        dot.node(
            "detail",
            f"Step {step_data['step']}: {step_data['detail']}",
            shape="note",
            fillcolor="#f8fafc",
        )
    return dot


def render_graph_with_step(graph, step_data, start_node):
    dot = graphviz.Digraph()
    dot.attr(rankdir="LR")
    dot.attr("edge", arrowsize="0.8")

    visited_order = step_data["visited_order"]
    current = step_data["current"]
    visit_no = step_data["visit_no"]
    current_edges = {tuple(edge) for edge in step_data.get("current_edges", [])}
    frontier_edges = {tuple(edge) for edge in step_data.get("frontier_edges", [])}
    traversal_edges = {tuple(edge) for edge in step_data.get("traversal_edges", [])}

    for node in graph.vertices():
        if node == current:
            fill = "#FEF3C7"
        elif node in step_data["frontier"]:
            fill = "#EFF6FF"
        elif node in visited_order:
            fill = "#DCFCE7"
        else:
            fill = "#E2E8F0"

        if node in visit_no:
            label = f"{node}\nVisit {visit_no[node]}"
        elif node == start_node:
            label = f"{node}\nStart"
        else:
            label = f"{node}"

        dot.node(node, label, shape="circle", style="filled", fillcolor=fill)

    for src in graph.vertices():
        for dest in graph.neighbors(src):
            color = "#aab4c8"
            penwidth = "1"

            edge = (src, dest)
            if edge in current_edges:
                color = "#ff7a00"
                penwidth = "3"
            elif edge in frontier_edges:
                color = "#2583eb"
                penwidth = "2"
            elif edge in traversal_edges:
                color = "#65a30d"
                penwidth = "2"

            dot.edge(src, dest, color=color, penwidth=penwidth)

    return dot


def build_bst_dot(node, highlight_key=None):
    lines = ['digraph BST {', 'rankdir=TB;', 'node [shape=record, style="filled,rounded"];']

    def walk(current):
        if current is None:
            return

        donor = current.donor
        label = f"{current.key[0]} g/dL|{current.key[1]} donations|{donor.donor_id} - {donor.name}"
        color = "#FEF3C7" if current.key == highlight_key else "#EFF6FF"
        lines.append(f'"{id(current)}" [label="{label}", fillcolor="{color}"];')

        if current.left:
            walk(current.left)
            lines.append(f'"{id(current)}" -> "{id(current.left)}" [label="L"];')
        if current.right:
            walk(current.right)
            lines.append(f'"{id(current)}" -> "{id(current.right)}" [label="R"];')

    walk(node)
    lines.append("}")
    return "\n".join(lines)


def build_graph_dot(graph, visit_map=None, current_node=None):
    visit_map = visit_map or {}
    lines = ['digraph G {', 'rankdir=LR;', 'node [shape=circle, style="filled", fontname="Helvetica"];']

    for vertex in graph.vertices():
        if vertex == current_node:
            color = "#FEF3C7"
        elif vertex in visit_map:
            color = "#DCFCE7"
        else:
            color = "#cbd5e1"

        label = vertex
        if vertex in visit_map:
            label = f"{vertex}\\nVisit {visit_map[vertex]}"

        lines.append(f'"{vertex}" [label="{label}", fillcolor="{color}"];')

    for src in graph.vertices():
        for dest in graph.neighbors(src):
            lines.append(f'"{src}" -> "{dest}";')

    lines.append("}")
    return "\n".join(lines)