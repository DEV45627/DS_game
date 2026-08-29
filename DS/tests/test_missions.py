import unittest

from core.structures import BST, LinkedList, Queue, Stack
from game.missions import gen_mission


def replay_stack(steps):
    s = Stack(6)
    for st in steps:
        if st["op"] == "push":
            assert s.push(st["value"]), "push onto full stack"
            assert s.peek() == st["value"]
        elif st["op"] == "pop":
            v = s.pop()
            assert v is not None, "pop from empty stack"
        else:
            assert st["op"] == "peek"
            assert s.peek() is not None, "peek empty stack"


def replay_queue(steps):
    q = Queue(6)
    for st in steps:
        if st["op"] == "enqueue":
            assert q.enqueue(st["value"]), "enqueue into full queue"
            assert q.rear() == st["value"]
        elif st["op"] == "dequeue":
            assert q.dequeue() is not None, "dequeue from empty queue"
        else:
            assert st["op"] == "front"
            assert q.front() is not None, "front of empty queue"


def replay_list(mission):
    ll = LinkedList()
    for v in mission["init"]:
        ll.append(v)
    for st in mission["steps"]:
        if st["op"] == "insert_at":
            pos = 0 if st["label"].endswith("HEAD") else (
                ll.size if st["label"].endswith("TAIL") else st["index"])
            assert ll.insert(pos, st["value"]), f"bad insert at {pos}"
        elif st["op"] == "delete":
            assert ll.delete_value(st["value"]), f"delete missing {st['value']}"
        elif st["op"] == "search":
            assert ll.index_of(st["value"]) != -1
        elif st["op"] == "traverse":
            ll.values()
        else:
            raise AssertionError(f"unknown op {st['op']}")


def replay_bst(mission):
    tree = BST()
    vals = []
    for v in mission["init"]:
        assert tree.insert(v)
        vals.append(v)
    for st in mission["steps"]:
        if st["op"] == "insert":
            assert tree.insert(st["value"]), f"duplicate insert {st['value']}"
            vals.append(st["value"])
        elif st["op"] == "search":
            found, _ = tree.find_path(st["value"])
            assert found, f"search target never inserted: {st['value']}"
        elif st["op"] in ("inorder", "preorder", "postorder"):
            actual = {"inorder": tree.inorder,
                      "preorder": tree.preorder,
                      "postorder": tree.postorder}[st["op"]]()
            assert actual == st["expect"], f"{st['op']} mismatch {actual} vs {st['expect']}"


def replay_graph(mission):
    g = mission["graph"]
    for st in mission["steps"]:
        if st["op"] == "bfs":
            assert g.bfs(st["start"]) == st["expect"], f"bfs mismatch on {st['start']}"
        elif st["op"] == "dfs":
            assert g.dfs(st["start"]) == st["expect"], f"dfs mismatch on {st['start']}"
        else:
            _, path = g.shortest_path(st["src"], st["dst"])
            assert path == st["expect"], f"path mismatch {path} vs {st['expect']}"


class TestMissionValidity(unittest.TestCase):
    def test_all_kinds_valid_across_seeds_and_tiers(self):
        for seed in range(40):
            for tier in (1, 2, 3):
                m = gen_mission("stack", seed=seed, tier=tier)
                self.assertGreaterEqual(len(m["steps"]), 5)
                replay_stack(m["steps"])

                m = gen_mission("queue", seed=seed + 1000, tier=tier)
                replay_queue(m["steps"])

                m = gen_mission("list", seed=seed + 2000, tier=tier)
                self.assertGreaterEqual(len(m["steps"]), 5)
                replay_list(m)

                m = gen_mission("bst", seed=seed + 3000, tier=tier)
                replay_bst(m)

                m = gen_mission("graph", seed=seed + 4000, tier=tier)
                self.assertIsNotNone(m["graph"])
                replay_graph(m)

    def test_steps_have_labels(self):
        for kind in ("stack", "queue", "list", "bst", "graph"):
            m = gen_mission(kind, seed=7)
            for st in m["steps"]:
                self.assertTrue(st["label"])
                self.assertIn("op", st)

    def test_deterministic_for_same_seed(self):
        a = gen_mission("bst", seed=99, tier=2)
        b = gen_mission("bst", seed=99, tier=2)
        self.assertEqual(a["steps"], b["steps"])
        ga = gen_mission("graph", seed=55)
        gb = gen_mission("graph", seed=55)
        self.assertEqual(ga["steps"], gb["steps"])

    def test_unknown_kind_raises(self):
        with self.assertRaises(ValueError):
            gen_mission("heap")


if __name__ == "__main__":
    unittest.main()
