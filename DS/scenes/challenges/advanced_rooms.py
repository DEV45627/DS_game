import math

import pygame

from core.structures import BST, Graph, LinkedList, Queue, Stack
from core.ui import FONTS, draw_text
from game import theme
from game.config import DIM_TXT, H, INK, UI_BG, W
from scenes.challenges.arena_room import ArenaBase, Hotspot


def _hex(center, radius, phase=math.pi / 6):
    return [(int(center[0] + math.cos(phase + i * math.tau / 6) * radius),
             int(center[1] + math.sin(phase + i * math.tau / 6) * radius))
            for i in range(6)]


def _module(surface, center, label, color, active=False, value=None):
    radius = 36 if active else 31
    points = _hex(center, radius)
    pygame.draw.polygon(surface, (6, 18, 33), points)
    pygame.draw.polygon(surface, color, points, 3 if active else 2)
    pygame.draw.circle(surface, (*theme.CYAN_SOFT, 80), center,
                       max(4, radius - 10), 1)
    if value is not None:
        draw_text(surface, str(value), FONTS.get("mono", 16, True), INK,
                  center, "center")
    draw_text(surface, label, FONTS.get("mono", 10, True),
              color if active else theme.MUTED,
              (center[0], center[1] + radius + 10), "center")


class ListRoom(ArenaBase):
    kind = "list"
    lesson = {
        "title": "LINKED LIST // NEXT POINTERS",
        "rule": "Each node stores a value and one link to the next node.",
        "how": "Follow HEAD to a node, or carry a payload to a LINK SLOT.",
        "why": "Insertion and deletion change links instead of shifting every later value.",
        "example": "To delete B from A -> B -> C, make A.next point directly to C.",
    }

    def __init__(self, app, explore, key):
        self.chain = LinkedList()
        self.model = self.chain
        self.carrying = None
        self.trace = []
        super().__init__(app, explore, key)
        for value in self.mission["init"]:
            self.chain.append(value)
        self.build_hotspots()

    def _positions(self):
        count = max(1, self.chain.size)
        step = min(92, (self.arena.w - 150) / max(1, count))
        start = self.arena.left + 72
        y = self.arena.centery + 46
        return [(int(start + step * i), int(y)) for i in range(count)]

    def _insert_position(self, index):
        positions = self._positions()
        if not positions:
            return self.arena.centerx, self.arena.centery
        count = self.chain.size
        step = positions[1][0] - positions[0][0] if count > 1 else 92
        x = positions[0][0] + step * min(index, count)
        return int(x), positions[0][1] + 94

    def build_hotspots(self):
        hs = []
        st = self.step
        if not st or getattr(self, "reward_panel", None) or self.chain.size == 0:
            self.hotspots = hs
            return
        positions = self._positions()
        if st["op"] == "insert_at":
            if self.carrying is None:
                hs.append(Hotspot("crate", self.arena.left + 100,
                                  self.arena.bottom - 88,
                                  f"GRAB NODE {st['value']}", theme.MAGENTA,
                                  icon=str(st["value"])))
                for index, (x, y) in enumerate(positions):
                    hs.append(Hotspot(
                        f"wrong_node_{index}", x, y, f"TOUCH NODE {self.chain.values()[index]}",
                        theme.VIOLET, icon="?", correct=False,
                        wrong_note="Wrong action: collect the new payload before linking it."))
            else:
                x, y = self._insert_position(st["index"])
                action = "LINK AT HEAD" if st["index"] == 0 else (
                    "LINK AT TAIL" if st["index"] == self.chain.size else
                    f"LINK POSITION {st['index']}" )
                hs.append(Hotspot("insert_slot", x, y, action,
                                  theme.CYAN, icon="+", radius=42))
                for index in range(self.chain.size + 1):
                    if index == st["index"]:
                        continue
                    wrong_x, wrong_y = self._insert_position(index)
                    hs.append(Hotspot(
                        f"wrong_slot_{index}", wrong_x, wrong_y,
                        f"LINK POSITION {index}", theme.VIOLET, icon="+",
                        radius=38, correct=False,
                        wrong_note=f"Wrong link position: this node belongs at position {st['index']}."))
        elif st["op"] in ("delete", "search"):
            index = self.chain.index_of(st["value"])
            if 0 <= index < len(positions):
                label = "UNLINK NODE" if st["op"] == "delete" else "SEARCH NODE"
                hs.append(Hotspot("node", *positions[index],
                                  f"{label} {st['value']}",
                                  theme.MAGENTA if st["op"] == "delete" else theme.CYAN,
                                  icon="x" if st["op"] == "delete" else "?"))
                for other, (x, y) in enumerate(positions):
                    if other == index:
                        continue
                    hs.append(Hotspot(
                        f"wrong_node_{other}", x, y,
                        f"TOUCH NODE {self.chain.values()[other]}", theme.VIOLET,
                        icon="?", correct=False,
                        wrong_note=f"Wrong node: the active protocol targets {st['value']}."))
        elif st["op"] == "traverse":
            hs.append(Hotspot("scanner", self.arena.centerx,
                              self.arena.bottom - 150, "SCAN HEAD TO TAIL",
                              theme.LIME, icon=">>", radius=44))
            for index, (x, y) in enumerate(positions):
                hs.append(Hotspot(
                    f"wrong_node_{index}", x, y,
                    f"TOUCH NODE {self.chain.values()[index]}", theme.VIOLET,
                    icon="?", correct=False,
                    wrong_note="Wrong action: traversal starts at HEAD and scans the whole chain."))
        self.hotspots = hs

    def on_use(self, hs):
        if self.reject_if_wrong(hs):
            return
        st = self.step
        if not st:
            return
        pos = (hs.x, hs.y)
        if st["op"] == "insert_at":
            if hs.id == "crate":
                self.carrying = {"v": st["value"], "index": st["index"]}
                self.show_bubble("PAYLOAD ACQUIRED // FIND THE LINK SLOT", pos)
                self.app.sfx.pop()
                self.refresh()
            elif hs.id == "insert_slot" and self.carrying:
                index = self.carrying["index"]
                value = self.carrying["v"]
                self.chain.insert(index, value)
                self.carrying = None
                self.succeed_op(pos, f"LINKED {value}: only the pointers changed")
                self.refresh()
        elif hs.id == "node" and st["op"] == "delete":
            value = st["value"]
            index = self.chain.index_of(value)
            if self.chain.delete_value(value):
                self.trace = [index]
                note = "HEAD moved to HEAD.next" if index == 0 else \
                    f"previous.next now skips {value}"
                self.succeed_op(pos, f"UNLINKED {value}: {note}")
                self.refresh()
        elif hs.id == "node" and st["op"] == "search":
            value = st["value"]
            index = self.chain.index_of(value)
            self.trace = list(range(index + 1))
            self.show_bubble(f"FOUND {value} after {index} NEXT link(s)", pos)
            self.succeed_op(pos, f"SEARCH follows NEXT one node at a time")
            self.refresh()
        elif hs.id == "scanner" and st["op"] == "traverse":
            values = " -> ".join(str(v) for v in self.chain.values())
            self.show_bubble(f"HEAD -> {values} -> NULL", pos, ms=2200)
            self.succeed_op(pos, "Traversal follows every NEXT pointer")
            self.refresh()

    def draw_chain(self, surface):
        values = self.chain.values()
        positions = self._positions()
        for i in range(len(positions) - 1):
            start = (positions[i][0] + 32, positions[i][1])
            end = (positions[i + 1][0] - 32, positions[i + 1][1])
            pygame.draw.line(surface, theme.CYAN, start, end, 3)
            pygame.draw.polygon(surface, theme.CYAN,
                                [(end[0], end[1]), (end[0] - 10, end[1] - 6),
                                 (end[0] - 10, end[1] + 6)])
            draw_text(surface, "NEXT", FONTS.get("mono", 9), theme.MUTED,
                      ((start[0] + end[0]) // 2, start[1] - 18), "center")
        for i, (value, pos) in enumerate(zip(values, positions)):
            active = i in self.trace
            color = theme.MAGENTA if active else self.meta["accent"]
            points = _hex(pos, 31 if not active else 35)
            pygame.draw.polygon(surface, (8, 23, 40), points)
            pygame.draw.polygon(surface, color, points, 3)
            draw_text(surface, str(value), FONTS.get("mono", 18, True), INK,
                      pos, "center")
            tag = "HEAD" if i == 0 else ("TAIL" if i == len(values) - 1 else f"NODE {i}")
            draw_text(surface, tag, FONTS.get("mono", 9, True),
                      theme.CYAN_SOFT if i == 0 else theme.MUTED,
                      (pos[0], pos[1] + 43), "center")
        if self.carrying:
            x, y = self._insert_position(self.carrying["index"])
            pygame.draw.circle(surface, (*theme.CYAN, 90), (x, y), 37, 2)
            draw_text(surface, "LINK SLOT", FONTS.get("mono", 10, True),
                      theme.CYAN, (x, y + 44), "center")
        elif self.step and self.step["op"] == "insert_at":
            x, y = self.arena.left + 100, self.arena.bottom - 88
            _module(surface, (x, y), "NEW NODE", theme.MAGENTA,
                    active=True, value=self.step["value"])

    def draw(self, surface):
        surface.fill(UI_BG)
        self.draw_base_layer(surface)
        self.draw_chain(surface)
        self.draw_bubble(surface)
        self.draw_lesson_overlay(surface)
        self.draw_restart_overlay(surface)


class BSTRoom(ArenaBase):
    kind = "bst"
    lesson = {
        "title": "BINARY SEARCH TREE // ORDERED BRANCHES",
        "rule": "Every left descendant is smaller; every right descendant is larger.",
        "how": "Compare at each node and walk left or right until you arrive.",
        "why": "The ordering lets a search discard half of the remaining branch at each comparison.",
        "example": "Searching 60 at 50 goes right; at 70 it goes left; then 60 is found.",
    }

    def __init__(self, app, explore, key):
        self.tree = BST()
        self.model = self.tree
        self.carrying = None
        self.trace = []
        self.node_positions = {}
        self.node_offsets = {}
        super().__init__(app, explore, key)
        for value in self.mission["init"]:
            self.tree.insert(value)
        self.build_hotspots()

    def _positions(self):
        positions = {}
        offsets = {}

        def visit(node, x, y, offset):
            if node is None:
                return
            positions[node.uid] = (int(x), int(y))
            offsets[node.uid] = offset
            child_offset = max(48, int(offset * 0.54))
            visit(node.left, x - offset, y + 78, child_offset)
            visit(node.right, x + offset, y + 78, child_offset)

        visit(self.tree.root, self.arena.centerx, self.arena.top + 132, 178)
        self.node_positions = positions
        self.node_offsets = offsets
        return positions

    def _insert_target(self, value):
        positions = self._positions()
        node = self.tree.root
        while node is not None:
            x, y = positions[node.uid]
            offset = self.node_offsets[node.uid]
            if value == node.value:
                return x, y, "DUPLICATE"
            if value < node.value:
                if node.left is None:
                    return x - offset, y + 78, "LEFT"
                node = node.left
            else:
                if node.right is None:
                    return x + offset, y + 78, "RIGHT"
                node = node.right
        return self.arena.centerx, self.arena.top + 132, "ROOT"

    def build_hotspots(self):
        hs = []
        st = self.step
        positions = self._positions()
        if not st or getattr(self, "reward_panel", None):
            self.hotspots = hs
            return
        if st["op"] == "insert":
            if self.carrying is None:
                hs.append(Hotspot("crate", self.arena.left + 100,
                                  self.arena.bottom - 88,
                                  f"GRAB {st['value']}", theme.MAGENTA,
                                  icon=str(st["value"])))
                for node in self.tree.inorder_nodes():
                    x, y = positions[node.uid]
                    hs.append(Hotspot(
                        f"wrong_node_{node.uid}", x, y, f"COMPARE {node.value}",
                        theme.VIOLET, icon="?", correct=False,
                        wrong_note="Wrong action: pick up the new value before comparing branches."))
            else:
                x, y, direction = self._insert_target(self.carrying["v"])
                hs.append(Hotspot("insert_slot", x, y,
                                  f"LINK {direction}", theme.CYAN,
                                  icon="+", radius=42))
                for node in self.tree.inorder_nodes():
                    node_x, node_y = positions[node.uid]
                    hs.append(Hotspot(
                        f"wrong_node_{node.uid}", node_x, node_y,
                        f"LINK AT {node.value}", theme.VIOLET, icon="+",
                        correct=False,
                        wrong_note="Wrong destination: follow comparisons to the empty child slot."))
        elif st["op"] == "search":
            found, path = self.tree.find_path(st["value"])
            if found and path:
                pos = positions[path[-1].uid]
                hs.append(Hotspot("search_node", *pos,
                                  f"SEARCH {st['value']}", theme.MAGENTA,
                                  icon="?"))
                for node in self.tree.inorder_nodes():
                    if node.uid == path[-1].uid:
                        continue
                    node_x, node_y = positions[node.uid]
                    hs.append(Hotspot(
                        f"wrong_node_{node.uid}", node_x, node_y,
                        f"SEARCH {node.value}", theme.VIOLET, icon="?",
                        correct=False,
                        wrong_note=f"Wrong target: the active search is looking for {st['value']}."))
        else:
            hs.append(Hotspot("scanner", self.arena.centerx,
                              self.arena.bottom - 150, "RUN TRAVERSAL",
                              theme.LIME, icon=">>", radius=44))
            for node in self.tree.inorder_nodes():
                node_x, node_y = positions[node.uid]
                hs.append(Hotspot(
                    f"wrong_node_{node.uid}", node_x, node_y,
                    f"TOUCH {node.value}", theme.VIOLET, icon="?",
                    correct=False,
                    wrong_note="Wrong action: traversal visits the full tree from the scanner."))
        self.hotspots = hs

    def on_use(self, hs):
        if self.reject_if_wrong(hs):
            return
        st = self.step
        if not st:
            return
        pos = (hs.x, hs.y)
        if st["op"] == "insert":
            if hs.id == "crate":
                self.carrying = {"v": st["value"]}
                self.show_bubble("VALUE ACQUIRED // COMPARE FROM ROOT", pos)
                self.app.sfx.pop()
                self.refresh()
            elif hs.id == "insert_slot" and self.carrying:
                value = self.carrying["v"]
                ok, path = self.tree.insert_path(value)
                if not ok:
                    self.fail_op(pos, "DUPLICATE VALUES ARE NOT INSERTED")
                    return
                self.trace = [node.uid for node in path]
                self.carrying = None
                self.succeed_op(pos, f"INSERTED {value}: every comparison chose a branch")
                self.refresh()
        elif st["op"] == "search" and hs.id == "search_node":
            found, path = self.tree.find_path(st["value"])
            self.trace = [node.uid for node in path]
            comparisons = " -> ".join(str(node.value) for node in path)
            self.show_bubble(f"COMPARE PATH: {comparisons}", pos, ms=2200)
            self.succeed_op(pos, "Search discarded the wrong branch at each node")
            self.refresh()
        elif hs.id == "scanner":
            kind = st["op"]
            values = st["expect"]
            self.show_bubble(f"{kind.upper()}: " + " -> ".join(map(str, values)),
                             pos, ms=2400)
            self.succeed_op(pos, f"{kind.title()} visits nodes in a different order")
            self.refresh()

    def draw_tree(self, surface):
        positions = self._positions()
        if self.tree.root is None:
            return

        def edges(node):
            if node is None:
                return
            parent = positions[node.uid]
            for child, side in ((node.left, "L"), (node.right, "R")):
                if child is None:
                    continue
                target = positions[child.uid]
                color = theme.MAGENTA if child.uid in self.trace and node.uid in self.trace else theme.CYAN
                pygame.draw.line(surface, color, parent, target, 3)
                mid = ((parent[0] + target[0]) // 2,
                       (parent[1] + target[1]) // 2 - 8)
                draw_text(surface, "<" if side == "L" else ">",
                          FONTS.get("mono", 12, True), color, mid, "center")
                edges(child)

        edges(self.tree.root)
        for node in self.tree.inorder_nodes():
            pos = positions[node.uid]
            active = node.uid in self.trace
            color = theme.MAGENTA if active else self.meta["accent"]
            points = _hex(pos, 32 if not active else 36)
            pygame.draw.polygon(surface, (8, 23, 40), points)
            pygame.draw.polygon(surface, color, points, 3)
            draw_text(surface, str(node.value), FONTS.get("mono", 17, True),
                      INK, pos, "center")
        if self.carrying:
            x, y, direction = self._insert_target(self.carrying["v"])
            pygame.draw.circle(surface, (*theme.CYAN, 95), (x, y), 36, 2)
            draw_text(surface, f"{direction} CHILD", FONTS.get("mono", 10, True),
                      theme.CYAN, (x, y + 44), "center")
        elif self.step and self.step["op"] == "insert":
            _module(surface, (self.arena.left + 100, self.arena.bottom - 88),
                    "NEW VALUE", theme.MAGENTA, active=True,
                    value=self.step["value"])

    def draw(self, surface):
        surface.fill(UI_BG)
        self.draw_base_layer(surface)
        self.draw_tree(surface)
        self.draw_bubble(surface)
        self.draw_lesson_overlay(surface)
        self.draw_restart_overlay(surface)


class GraphRoom(ArenaBase):
    kind = "graph"
    lesson = {
        "title": "GRAPH // NODES, EDGES, AND ROUTES",
        "rule": "A graph connects vertices with edges; there is no single natural order.",
        "how": "Choose a start node for BFS/DFS, or walk from source to destination for a path.",
        "why": "BFS explores level by level; DFS follows one branch deeply before backtracking.",
        "example": "BFS uses a queue. DFS uses a stack-like frontier. Weighted paths use lowest cost.",
    }

    def __init__(self, app, explore, key):
        self.graph = None
        self.node_positions = {}
        self.trace_nodes = []
        self.trace_path = []
        self.path_start = None
        super().__init__(app, explore, key)
        self.graph = self.mission["graph"]
        self._positions()
        self.build_hotspots()

    def _positions(self):
        if self.graph is None:
            return {}
        names = self.graph.nodes()
        center = (self.arena.centerx, self.arena.centery - 5)
        rx, ry = 250, 132
        self.node_positions = {
            name: (int(center[0] + math.cos(-math.pi / 2 + i * math.tau / len(names)) * rx),
                   int(center[1] + math.sin(-math.pi / 2 + i * math.tau / len(names)) * ry))
            for i, name in enumerate(names)
        }
        return self.node_positions

    def build_hotspots(self):
        hs = []
        st = self.step
        if self.graph is None or not st or getattr(self, "reward_panel", None):
            self.hotspots = hs
            return
        if st["op"] == "path":
            if self.path_start is None:
                node, label = st["src"], f"SOURCE {st['src']}"
                icon = st["src"]
            else:
                node, label = st["dst"], f"DESTINATION {st['dst']}"
                icon = st["dst"]
            x, y = self.node_positions[node]
            hs.append(Hotspot("path_node", x, y, label, theme.MAGENTA, icon=icon,
                              radius=40))
            for other, (other_x, other_y) in self.node_positions.items():
                if other == node:
                    continue
                hs.append(Hotspot(
                    f"wrong_node_{other}", other_x, other_y,
                    f"SELECT {other}", theme.VIOLET, icon=other,
                    radius=38, correct=False,
                    wrong_note=f"Wrong graph node: the protocol requires {label.lower()}."))
        else:
            node = st["start"]
            x, y = self.node_positions[node]
            hs.append(Hotspot("start_node", x, y, f"START {st['start']}",
                              theme.CYAN, icon=node, radius=40))
            for other, (other_x, other_y) in self.node_positions.items():
                if other == node:
                    continue
                hs.append(Hotspot(
                    f"wrong_node_{other}", other_x, other_y,
                    f"START {other}", theme.VIOLET, icon=other,
                    radius=38, correct=False,
                    wrong_note=f"Wrong start: this protocol begins at {node}."))
        self.hotspots = hs

    def on_use(self, hs):
        if self.reject_if_wrong(hs):
            return
        st = self.step
        if not st:
            return
        pos = (hs.x, hs.y)
        if st["op"] == "path":
            if self.path_start is None:
                self.path_start = st["src"]
                self.show_bubble(f"SOURCE LOCKED: {self.path_start} // FIND {st['dst']}", pos)
                self.refresh()
                return
            distance, path = self.graph.shortest_path(self.path_start, st["dst"])
            self.trace_path = path
            self.path_start = None
            self.succeed_op(pos, f"SHORTEST ROUTE COST {distance}: follow the connected edges")
            self.refresh()
        elif st["op"] in ("bfs", "dfs"):
            order = self.graph.bfs(st["start"]) if st["op"] == "bfs" else self.graph.dfs(st["start"])
            self.trace_nodes = order
            self.show_bubble(f"{st['op'].upper()} ORDER: " + " -> ".join(order),
                             pos, ms=2400)
            rule = "queue expands the next level" if st["op"] == "bfs" else \
                "stack follows one branch deeply"
            self.succeed_op(pos, f"{st['op'].upper()} works because its {rule}")
            self.refresh()

    def draw_graph(self, surface):
        if self.graph is None:
            return
        path_edges = {tuple(sorted((a, b))) for a, b in zip(self.trace_path,
                                                             self.trace_path[1:])}
        for a, b, weight in self.graph.edges():
            start, end = self.node_positions[a], self.node_positions[b]
            edge_key = tuple(sorted((a, b)))
            color = theme.MAGENTA if edge_key in path_edges else (45, 107, 139)
            pygame.draw.line(surface, color, start, end, 4 if edge_key in path_edges else 2)
            mid = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2)
            draw_text(surface, str(weight), FONTS.get("mono", 10), theme.MUTED,
                      mid, "center")
        order_index = {name: i + 1 for i, name in enumerate(self.trace_nodes)}
        for name, pos in self.node_positions.items():
            active = name in order_index or name in self.trace_path
            color = theme.MAGENTA if name in self.trace_path else (
                theme.LIME if active else theme.CYAN)
            points = _hex(pos, 34 if active else 30)
            pygame.draw.polygon(surface, (7, 23, 40), points)
            pygame.draw.polygon(surface, color, points, 3)
            draw_text(surface, name, FONTS.get("sans", 21, True), INK,
                      pos, "center")
            if name in order_index:
                draw_text(surface, f"#{order_index[name]}",
                          FONTS.get("mono", 10, True), theme.LIME,
                          (pos[0], pos[1] + 43), "center")
        if self.path_start is not None:
            draw_text(surface, f"SOURCE {self.path_start} LOCKED // WALK TO DESTINATION",
                      FONTS.get("mono", 11, True), theme.MAGENTA,
                      (self.arena.centerx, self.arena.bottom - 48), "center")

    def draw(self, surface):
        surface.fill(UI_BG)
        self.draw_base_layer(surface)
        self.draw_graph(surface)
        self.draw_bubble(surface)
        self.draw_lesson_overlay(surface)
        self.draw_restart_overlay(surface)


class BossRoom(ArenaBase):
    kind = "boss"
    lesson = {
        "title": "NULL CORE // CONNECT THE IDEAS",
        "rule": "Choose the structure whose invariant matches the problem in front of you.",
        "how": "Walk to each live system module and execute its real operation.",
        "why": "Data structures are tools: the right one makes the required access pattern natural.",
        "example": "Newest-first uses a stack; oldest-first uses a queue; ordered lookup uses a BST.",
    }

    def __init__(self, app, explore, key):
        self.stack = Stack(5)
        self.queue = Queue(5)
        self.tree = BST()
        self.graph = Graph()
        self.stack.items[:] = [11, 22, 33]
        self.queue.items[:] = [44, 55, 66]
        for value in (50, 30, 70):
            self.tree.insert(value)
        self.graph.add_edge("A", "B")
        self.graph.add_edge("A", "C")
        self.graph.add_edge("B", "D")
        self.graph.add_edge("C", "D")
        self.model = self.stack
        self.stations = {
            "stack_check": ((180, 330), "STACK", theme.VIOLET),
            "queue_check": ((350, 300), "QUEUE", theme.CYAN),
            "tree_check": ((530, 300), "BST", theme.LIME),
            "graph_check": ((680, 405), "GRAPH", theme.MAGENTA),
            "stabilize": ((420, 555), "CORE", theme.AMBER),
        }
        super().__init__(app, explore, key)
        self.build_hotspots()

    def build_hotspots(self):
        st = self.step
        if not st or getattr(self, "reward_panel", None):
            self.hotspots = []
            return
        active_op = st["op"]
        active_label = self.stations[active_op][1]
        self.hotspots = []
        for op, (x_y, label, color) in self.stations.items():
            correct = op == active_op
            self.hotspots.append(Hotspot(
                "station" if correct else f"wrong_{op}", x_y[0], x_y[1],
                label + (" // EXECUTE" if correct else " // STANDBY"), color,
                icon=label[:1], radius=46, correct=correct,
                wrong_note=f"Wrong module: the active protocol is {active_label}."))

    def on_use(self, hs):
        if self.reject_if_wrong(hs):
            return
        st = self.step
        if not st or hs.id != "station":
            return
        pos = (hs.x, hs.y)
        op = st["op"]
        if op == "stack_check":
            value = self.stack.pop()
            note = f"POP returned {value}: newest item leaves first"
        elif op == "queue_check":
            value = self.queue.dequeue()
            note = f"DEQUEUE returned {value}: oldest item leaves first"
        elif op == "tree_check":
            found, path = self.tree.find_path(st["value"])
            value = " -> ".join(str(node.value) for node in path)
            note = f"BST path {value}: compare, then choose left/right"
        elif op == "graph_check":
            value = " -> ".join(self.graph.bfs(st["value"]))
            note = f"BFS {value}: a queue expands level by level"
        else:
            note = "All invariants linked: the Null Core is stable"
        self.show_bubble(note, pos, ms=2400)
        self.succeed_op(pos, note)
        self.refresh()

    def draw_boss(self, surface):
        t = pygame.time.get_ticks() * 0.001
        active_op = self.step["op"] if self.step else None
        for op, (pos, label, color) in self.stations.items():
            active = op == active_op
            _module(surface, pos, label, color, active=active)
            if op == active_op:
                pygame.draw.line(surface, color, (pos[0], pos[1] + 42),
                                 (self.arena.centerx, self.arena.centery + 24), 1)
        theme.command_core(surface, (self.arena.centerx, self.arena.centery + 24),
                           58, t, [theme.CYAN, theme.MAGENTA, theme.LIME])
        draw_text(surface, "NULL CORE // MULTI-STRUCTURE REVIEW",
                  FONTS.get("mono", 11, True), theme.CYAN_SOFT,
                  (self.arena.centerx, self.arena.top + 58), "center")

    def draw(self, surface):
        surface.fill(UI_BG)
        self.draw_base_layer(surface)
        self.draw_boss(surface)
        self.draw_bubble(surface)
        self.draw_lesson_overlay(surface)
        self.draw_restart_overlay(surface)
