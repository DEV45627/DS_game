import random

from core.structures import BST, Graph, LinkedList, Queue, Stack


def _unique(rng, taken):
    v = rng.randint(10, 99)
    while v in taken:
        v = rng.randint(10, 99)
    return v


def gen_stack(rng, tier=1):
    cap = 6
    s = Stack(cap)
    steps = []
    n = 4 + tier
    for i in range(n):
        if s.is_empty():
            op = "push"
        elif i == n - 2 and all(x["op"] == "push" for x in steps):
            op = rng.choice(("pop", "peek"))
        elif s.is_full() or len(s) >= cap - 1:
            op = "pop" if rng.random() < 0.6 else "peek"
        else:
            r = rng.random()
            op = "push" if r < 0.45 else ("pop" if r < 0.8 else "peek")
        if op == "push":
            v = rng.randint(10, 99)
            assert s.push(v)
            steps.append({"op": "push", "value": v, "label": f"PUSH {v}"})
        elif op == "pop":
            s.pop()
            steps.append({"op": "pop", "value": None, "label": "POP"})
        else:
            steps.append({"op": "peek", "value": None, "label": "PEEK"})
    return steps


def gen_queue(rng, tier=1):
    cap = 6
    q = Queue(cap)
    steps = []
    n = 4 + tier
    for i in range(n):
        if q.is_empty():
            op = "enqueue"
        elif i == n - 2 and all(x["op"] == "enqueue" for x in steps):
            op = rng.choice(("dequeue", "front"))
        elif q.is_full() or len(q) >= cap - 1:
            op = "dequeue" if rng.random() < 0.6 else "front"
        else:
            r = rng.random()
            op = "enqueue" if r < 0.45 else ("dequeue" if r < 0.8 else "front")
        if op == "enqueue":
            v = rng.randint(10, 99)
            assert q.enqueue(v)
            steps.append({"op": "enqueue", "value": v, "label": f"ENQUEUE {v}"})
        elif op == "dequeue":
            q.dequeue()
            steps.append({"op": "dequeue", "value": None, "label": "DEQUEUE"})
        else:
            steps.append({"op": "front", "value": None, "label": "FRONT"})
    return steps


def gen_list(rng, tier=1):
    ll = LinkedList()
    init = rng.sample(range(10, 100), 3 + min(tier, 3))
    for v in init:
        ll.append(v)
    steps = []
    n = 4 + tier
    for _ in range(n):
        size = ll.size
        roll = rng.random()
        if size >= 7 or roll < 0.25:
            v = rng.choice(ll.values())
            ll.delete_value(v)
            steps.append({"op": "delete", "value": v, "label": f"DELETE {v}"})
        elif roll < 0.5:
            v = _unique(rng, set(ll.values()))
            pos = rng.randint(0, size)
            ll.insert(pos, v)
            label = f"INSERT {v} AT HEAD" if pos == 0 else (
                f"INSERT {v} AT TAIL" if pos == size else f"INSERT {v} AT POSITION {pos}")
            steps.append({"op": "insert_at", "value": v, "index": pos, "label": label})
        elif roll < 0.78:
            v = rng.choice(ll.values())
            steps.append({"op": "search", "value": v, "label": f"SEARCH {v}"})
        else:
            steps.append({"op": "traverse", "value": None, "label": "TRAVERSE THE CHAIN"})
    return {"steps": steps, "init": init}


def _preorder_values(tree):
    return tree.preorder()


def _postorder_values(tree):
    return tree.postorder()


TRAVERSALS = ("inorder", "preorder", "postorder")


def gen_bst(rng, tier=1):
    tree = BST()
    vals = []
    while len(vals) < 3:
        v = _unique(rng, vals)
        tree.insert(v)
        vals.append(v)
    init = list(vals)
    steps = []
    n = 4 + tier
    t_i = rng.randrange(3)
    for _ in range(n):
        roll = rng.random()
        if roll < 0.52:
            v = _unique(rng, set(vals))
            assert tree.insert(v)
            vals.append(v)
            steps.append({"op": "insert", "value": v, "label": f"INSERT {v}"})
        elif roll < 0.8:
            v = rng.choice(vals)
            steps.append({"op": "search", "value": v, "label": f"SEARCH {v}"})
        else:
            kind = TRAVERSALS[t_i % 3]
            t_i += 1
            if kind == "inorder":
                expect = tree.inorder()
            elif kind == "preorder":
                expect = _preorder_values(tree)
            else:
                expect = _postorder_values(tree)
            steps.append({"op": kind, "value": None,
                          "label": f"{kind.upper()} TRAVERSAL", "expect": expect})
    return {"steps": steps, "init": init}


def build_graph(rng, tier=1):
    count = 5 + min(tier, 2)
    names = [chr(65 + i) for i in range(count)]
    g = Graph()
    for i in range(count):
        g.add_edge(names[i], names[(i + 1) % count])
    chords = max(1, count // 2 - 1)
    tries = 0
    while chords > 0 and tries < 40:
        a, b = rng.sample(names, 2)
        if g.edge_weight(a, b) is None:
            g.add_edge(a, b)
            chords -= 1
        tries += 1
    return g


def gen_graph(rng, tier=1):
    g = build_graph(rng, tier)
    names = g.nodes()
    steps = []
    n = 3 + tier
    kinds = ["bfs", "dfs", "path"]
    for i in range(n):
        kind = kinds[i % len(kinds)] if i < 3 else rng.choice(kinds)
        start = rng.choice(names)
        if kind == "path":
            a, b = rng.sample(names, 2)
            _, path = g.shortest_path(a, b)
            steps.append({"op": "path", "value": None, "src": a, "dst": b,
                          "label": f"FIND PATH {a} -> {b}", "expect": path})
        else:
            order = g.bfs(start) if kind == "bfs" else g.dfs(start)
            steps.append({"op": kind, "value": None, "start": start,
                          "label": f"{kind.upper()} FROM {start}", "expect": order})
    return {"graph": g, "steps": steps}


def gen_boss(rng, tier=1):
    return [
        {"op": "stack_check", "value": 33,
         "label": "STACK // POP THE TOP NODE"},
        {"op": "queue_check", "value": 44,
         "label": "QUEUE // DEQUEUE THE FRONT"},
        {"op": "tree_check", "value": 30,
         "label": "BST // FOLLOW THE ORDERED PATH"},
        {"op": "graph_check", "value": "A",
         "label": "GRAPH // TRACE BFS FROM A"},
        {"op": "stabilize", "value": None,
         "label": "NULL CORE // STABILIZE THE SYSTEM"},
    ]


def gen_mission(kind, seed=None, tier=1):
    rng = random.Random(seed)
    if kind == "stack":
        return {"kind": kind, "steps": gen_stack(rng, tier), "init": []}
    if kind == "queue":
        return {"kind": kind, "steps": gen_queue(rng, tier), "init": []}
    if kind == "list":
        out = gen_list(rng, tier)
        return {"kind": kind, "steps": out["steps"], "init": out["init"]}
    if kind == "bst":
        out = gen_bst(rng, tier)
        return {"kind": kind, "steps": out["steps"], "init": out["init"]}
    if kind == "graph":
        out = gen_graph(rng, tier)
        return {"kind": kind, "steps": out["steps"], "graph": out["graph"], "init": []}
    if kind == "boss":
        return {"kind": kind, "steps": gen_boss(rng, tier), "init": []}
    raise ValueError(f"unknown mission kind: {kind}")
