class LLNode:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class LinkedList:
    def __init__(self):
        self.head = None
        self.size = 0

    def nodes(self):
        out = []
        cur = self.head
        while cur is not None:
            out.append(cur)
            cur = cur.next
        return out

    def values(self):
        return [n.value for n in self.nodes()]

    def node_at(self, index):
        if index < 0 or index >= self.size:
            return None
        cur = self.head
        for _ in range(index):
            cur = cur.next
        return cur

    def insert(self, index, value):
        if index < 0 or index > self.size:
            return False
        node = LLNode(value)
        if index == 0:
            node.next = self.head
            self.head = node
        else:
            prev = self.node_at(index - 1)
            node.next = prev.next
            prev.next = node
        self.size += 1
        return True

    def append(self, value):
        return self.insert(self.size, value)

    def delete_value(self, value):
        prev = None
        cur = self.head
        while cur is not None:
            if cur.value == value:
                if prev is None:
                    self.head = cur.next
                else:
                    prev.next = cur.next
                self.size -= 1
                return True
            prev = cur
            cur = cur.next
        return False

    def index_of(self, value):
        for i, node in enumerate(self.nodes()):
            if node.value == value:
                return i
        return -1

    def contains(self, value):
        return self.index_of(value) != -1


class BSTNode:
    __slots__ = ("value", "left", "right", "uid")

    def __init__(self, value, uid=0):
        self.value = value
        self.left = None
        self.right = None
        self.uid = uid


class BST:
    def __init__(self):
        self.root = None
        self._next_uid = 1

    def insert_path(self, value):
        path = []
        if self.root is None:
            self.root = BSTNode(value, self._next_uid)
            self._next_uid += 1
            path.append(self.root)
            return True, path
        cur = self.root
        while True:
            path.append(cur)
            if value == cur.value:
                return False, path
            nxt = cur.left if value < cur.value else cur.right
            if nxt is None:
                node = BSTNode(value, self._next_uid)
                self._next_uid += 1
                if value < cur.value:
                    cur.left = node
                else:
                    cur.right = node
                path.append(node)
                return True, path
            cur = nxt

    def insert(self, value):
        return self.insert_path(value)[0]

    def find_path(self, value):
        path = []
        cur = self.root
        while cur is not None:
            path.append(cur)
            if value == cur.value:
                return True, path
            cur = cur.left if value < cur.value else cur.right
        return False, path

    def find(self, value):
        return self.find_path(value)[0]

    def _height(self, node):
        if node is None:
            return 0
        return 1 + max(self._height(node.left), self._height(node.right))

    def height(self):
        return self._height(self.root)

    def _inorder(self, node, out):
        if node is None:
            return
        self._inorder(node.left, out)
        out.append(node)
        self._inorder(node.right, out)

    def inorder_nodes(self):
        out = []
        self._inorder(self.root, out)
        return out

    def inorder(self):
        return [n.value for n in self.inorder_nodes()]

    def _preorder(self, node, out):
        if node is None:
            return
        out.append(node)
        self._preorder(node.left, out)
        self._preorder(node.right, out)

    def preorder_nodes(self):
        out = []
        self._preorder(self.root, out)
        return out

    def preorder(self):
        return [n.value for n in self.preorder_nodes()]

    def _postorder(self, node, out):
        if node is None:
            return
        self._postorder(node.left, out)
        self._postorder(node.right, out)
        out.append(node)

    def postorder_nodes(self):
        out = []
        self._postorder(self.root, out)
        return out

    def postorder(self):
        return [n.value for n in self.postorder_nodes()]

    def min_value(self):
        if self.root is None:
            return None
        cur = self.root
        while cur.left is not None:
            cur = cur.left
        return cur.value

    def max_value(self):
        if self.root is None:
            return None
        cur = self.root
        while cur.right is not None:
            cur = cur.right
        return cur.value

    def _min_node(self, node):
        while node.left is not None:
            node = node.left
        return node

    def delete(self, value):
        def rec(node, val):
            if node is None:
                return None, False
            if val < node.value:
                node.left, deleted = rec(node.left, val)
                return node, deleted
            if val > node.value:
                node.right, deleted = rec(node.right, val)
                return node, deleted
            if node.left is None:
                return node.right, True
            if node.right is None:
                return node.left, True
            succ = self._min_node(node.right)
            node.value = succ.value
            node.right, _ = rec(node.right, succ.value)
            return node, True

        self.root, deleted = rec(self.root, value)
        return deleted


import heapq


class Graph:
    def __init__(self, directed=False):
        self.adj = {}
        self.directed = directed

    def add_node(self, name):
        self.adj.setdefault(name, [])

    def add_edge(self, a, b, weight=1):
        self.add_node(a)
        self.add_node(b)
        self._link(a, b, weight)
        if not self.directed:
            self._link(b, a, weight)

    def _link(self, a, b, weight):
        for i, (nbr, _) in enumerate(self.adj[a]):
            if nbr == b:
                self.adj[a][i] = (b, weight)
                return
        self.adj[a].append((b, weight))

    def has_node(self, name):
        return name in self.adj

    def nodes(self):
        return sorted(self.adj.keys())

    def edges(self):
        seen = set()
        out = []
        for a in self.nodes():
            for b, w in self.adj[a]:
                key = (a, b) if self.directed else tuple(sorted((a, b)))
                if key not in seen:
                    seen.add(key)
                    out.append((a, b, w))
        return out

    def neighbors(self, name):
        return sorted(b for b, _ in self.adj.get(name, []))

    def edge_weight(self, a, b):
        for nbr, w in self.adj.get(a, []):
            if nbr == b:
                return w
        return None

    def degree(self, name):
        return len(self.adj.get(name, []))

    def bfs(self, start):
        if start not in self.adj:
            return []
        from collections import deque

        order = []
        visited = {start}
        queue = deque([start])
        while queue:
            cur = queue.popleft()
            order.append(cur)
            for nbr in self.neighbors(cur):
                if nbr not in visited:
                    visited.add(nbr)
                    queue.append(nbr)
        return order

    def dfs(self, start):
        if start not in self.adj:
            return []
        order = []
        visited = set()
        stack = [start]
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            order.append(cur)
            for nbr in reversed(self.neighbors(cur)):
                if nbr not in visited:
                    stack.append(nbr)
        return order

    def reachable_from(self, start):
        return set(self.bfs(start))

    def shortest_path(self, a, b):
        if a not in self.adj or b not in self.adj:
            return float("inf"), []
        dist = {a: 0}
        prev = {}
        heap = [(0, a)]
        done = set()
        while heap:
            d, cur = heapq.heappop(heap)
            if cur in done:
                continue
            done.add(cur)
            if cur == b:
                path = [cur]
                while cur in prev:
                    cur = prev[cur]
                    path.append(cur)
                return d, path[::-1]
            for nbr, w in sorted(self.adj[cur]):
                nd = d + w
                if nbr not in dist or nd < dist[nbr]:
                    dist[nbr] = nd
                    prev[nbr] = cur
                    heapq.heappush(heap, (nd, nbr))
        return float("inf"), []

    def connected(self):
        if not self.adj:
            return True
        return len(self.bfs(next(iter(self.adj)))) == len(self.adj)


class Stack:
    def __init__(self, capacity=8):
        self.capacity = capacity
        self.items = []

    def push(self, value):
        if len(self.items) >= self.capacity:
            return False
        self.items.append(value)
        return True

    def pop(self):
        if not self.items:
            return None
        return self.items.pop()

    def peek(self):
        if not self.items:
            return None
        return self.items[-1]

    def __len__(self):
        return len(self.items)

    def is_empty(self):
        return not self.items

    def is_full(self):
        return len(self.items) >= self.capacity

    def contains(self, value):
        return value in self.items

    def to_list(self):
        return list(self.items)


class Queue:
    def __init__(self, capacity=8):
        self.capacity = capacity
        self.items = []

    def enqueue(self, value):
        if len(self.items) >= self.capacity:
            return False
        self.items.append(value)
        return True

    def dequeue(self):
        if not self.items:
            return None
        return self.items.pop(0)

    def front(self):
        if not self.items:
            return None
        return self.items[0]

    def rear(self):
        if not self.items:
            return None
        return self.items[-1]

    def __len__(self):
        return len(self.items)

    def is_empty(self):
        return not self.items

    def is_full(self):
        return len(self.items) >= self.capacity

    def contains(self, value):
        return value in self.items

    def to_list(self):
        return list(self.items)
