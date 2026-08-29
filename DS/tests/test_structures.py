import unittest
from core.structures import LinkedList, BST, Graph, Queue, Stack


class TestLinkedList(unittest.TestCase):
    def test_insert_and_order(self):
        ll = LinkedList()
        self.assertTrue(ll.insert(0, 30))
        self.assertTrue(ll.insert(0, 10))
        self.assertTrue(ll.insert(1, 20))
        self.assertTrue(ll.append(40))
        self.assertEqual(ll.values(), [10, 20, 30, 40])
        self.assertEqual(ll.size, 4)

    def test_invalid_index(self):
        ll = LinkedList()
        self.assertFalse(ll.insert(1, 5))
        self.assertTrue(ll.insert(0, 5))
        self.assertFalse(ll.insert(-1, 5))
        self.assertFalse(ll.insert(2, 5))

    def test_delete(self):
        ll = LinkedList()
        for v in [4, 8, 15, 16, 23]:
            ll.append(v)
        self.assertTrue(ll.delete_value(15))
        self.assertEqual(ll.values(), [4, 8, 16, 23])
        self.assertTrue(ll.delete_value(4))
        self.assertEqual(ll.values(), [8, 16, 23])
        self.assertFalse(ll.delete_value(99))
        self.assertEqual(ll.size, 3)

    def test_index_of_and_contains(self):
        ll = LinkedList()
        for v in [7, 13, 21]:
            ll.append(v)
        self.assertEqual(ll.index_of(13), 1)
        self.assertEqual(ll.index_of(99), -1)
        self.assertTrue(ll.contains(21))
        self.assertFalse(ll.contains(22))
        self.assertIs(ll.node_at(0), ll.head)
        self.assertIsNone(ll.node_at(3))


class TestBST(unittest.TestCase):
    def setUp(self):
        self.bst = BST()
        for v in [50, 30, 70, 20, 40, 60, 80]:
            self.bst.insert(v)

    def test_inorder_sorted(self):
        self.assertEqual(self.bst.inorder(), [20, 30, 40, 50, 60, 70, 80])

    def test_duplicates_rejected(self):
        inserted, path = self.bst.insert_path(50)
        self.assertFalse(inserted)
        self.assertEqual([n.value for n in path], [50])
        self.assertEqual(len(self.bst.inorder()), 7)

    def test_find_paths(self):
        found, path = self.bst.find_path(20)
        self.assertTrue(found)
        self.assertEqual([n.value for n in path], [50, 30, 20])
        found, path = self.bst.find_path(55)
        self.assertFalse(found)
        self.assertEqual([n.value for n in path], [50, 70, 60])

    def test_min_max_height(self):
        self.assertEqual(self.bst.min_value(), 20)
        self.assertEqual(self.bst.max_value(), 80)
        self.assertEqual(self.bst.height(), 3)

    def test_delete_leaf(self):
        self.assertTrue(self.bst.delete(20))
        self.assertEqual(self.bst.inorder(), [30, 40, 50, 60, 70, 80])

    def test_delete_one_child(self):
        self.bst.delete(30)
        self.assertTrue(self.bst.delete(20))
        self.assertEqual(self.bst.inorder(), [40, 50, 60, 70, 80])

    def test_delete_two_children(self):
        self.assertTrue(self.bst.delete(30))
        self.assertEqual(self.bst.inorder(), [20, 40, 50, 60, 70, 80])
        found, _ = self.bst.find_path(40)
        self.assertTrue(found)

    def test_delete_root(self):
        self.assertTrue(self.bst.delete(50))
        self.assertEqual(self.bst.inorder(), [20, 30, 40, 60, 70, 80])
        self.assertNotIn(50, self.bst.inorder())
        self.assertTrue(self.bst.connected_property_holds() if hasattr(self.bst, "connected_property_holds") else True)


class TestGraph(unittest.TestCase):
    def make_graph(self):
        g = Graph()
        edges = [("A", "B", 4), ("A", "C", 2), ("B", "C", 1), ("B", "D", 5),
                 ("C", "D", 8), ("C", "E", 10), ("D", "E", 2)]
        for a, b, w in edges:
            g.add_edge(a, b, w)
        return g

    def test_nodes_edges_neighbors(self):
        g = self.make_graph()
        self.assertEqual(g.nodes(), ["A", "B", "C", "D", "E"])
        self.assertEqual(g.neighbors("C"), ["A", "B", "D", "E"])
        self.assertEqual(g.edge_weight("A", "B"), 4)
        self.assertEqual(g.edge_weight("B", "A"), 4)
        self.assertIsNone(g.edge_weight("A", "E"))
        self.assertEqual(len(g.edges()), 7)

    def test_bfs_order(self):
        g = self.make_graph()
        self.assertEqual(g.bfs("A"), ["A", "B", "C", "D", "E"])

    def test_dfs_order(self):
        g = self.make_graph()
        order = g.dfs("A")
        self.assertEqual(order[0], "A")
        self.assertEqual(sorted(order), ["A", "B", "C", "D", "E"])

    def test_dijkstra_weights_matter(self):
        g = self.make_graph()
        dist, path = g.shortest_path("A", "E")
        self.assertEqual(dist, 10)
        self.assertEqual(path, ["A", "C", "B", "D", "E"])

    def test_unreachable(self):
        g = Graph()
        g.add_edge("A", "B")
        g.add_node("Z")
        dist, path = g.shortest_path("A", "Z")
        self.assertEqual(dist, float("inf"))
        self.assertEqual(path, [])
        self.assertEqual(g.reachable_from("Z"), {"Z"})
        self.assertFalse(g.connected())

    def test_directed(self):
        g = Graph(directed=True)
        g.add_edge("A", "B")
        self.assertEqual(g.neighbors("A"), ["B"])
        self.assertEqual(g.neighbors("B"), [])
        self.assertEqual(g.edges(), [("A", "B", 1)])

    def test_connected_true(self):
        g = self.make_graph()
        self.assertTrue(g.connected())


class TestStack(unittest.TestCase):
    def test_push_pop_order(self):
        s = Stack(4)
        self.assertTrue(s.push(1))
        self.assertTrue(s.push(2))
        self.assertEqual(s.pop(), 2)
        self.assertEqual(s.pop(), 1)

    def test_capacity(self):
        s = Stack(2)
        self.assertTrue(s.push("a"))
        self.assertTrue(s.push("b"))
        self.assertFalse(s.push("c"))
        self.assertTrue(s.is_full())

    def test_empty_peek_and_pop(self):
        s = Stack()
        self.assertIsNone(s.peek())
        self.assertIsNone(s.pop())
        self.assertTrue(s.is_empty())
        self.assertFalse(s.is_full())

    def test_contains_and_len(self):
        s = Stack()
        s.push(7)
        s.push(9)
        self.assertTrue(s.contains(9))
        self.assertFalse(s.contains(8))
        self.assertEqual(len(s), 2)


class TestQueue(unittest.TestCase):
    def test_enqueue_dequeue_order(self):
        q = Queue(4)
        self.assertTrue(q.enqueue(1))
        self.assertTrue(q.enqueue(2))
        self.assertEqual(q.dequeue(), 1)
        self.assertEqual(q.dequeue(), 2)

    def test_front_rear(self):
        q = Queue()
        q.enqueue(5)
        q.enqueue(6)
        self.assertEqual(q.front(), 5)
        self.assertEqual(q.rear(), 6)

    def test_capacity(self):
        q = Queue(2)
        q.enqueue(1)
        q.enqueue(2)
        self.assertFalse(q.enqueue(3))
        self.assertTrue(q.is_full())

    def test_empty_behaviour(self):
        q = Queue()
        self.assertIsNone(q.dequeue())
        self.assertIsNone(q.front())
        self.assertTrue(q.is_empty())


if __name__ == "__main__":
    unittest.main()
