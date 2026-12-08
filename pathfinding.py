from collections import deque


class PathFinding:
    def __init__(self, game):
        self.game = game
        self.map = game.map.mini_map
        # The first four moves are straight; the last four are diagonals.
        self.ways = [
            [-1, 0], [0, -1], [1, 0], [0, 1],
            [-1, -1], [1, -1], [-1, 1], [1, 1],
        ]
        self.graph = {}
        self.get_graph()

    def get_path(self, start, goal):
        self.visited = self.bfs(start, goal, self.graph)
        if goal not in self.visited:
            return start

        # Work backward through the path found by BFS.
        path = [goal]
        step = self.visited.get(goal, start)

        while step and step != start:
            path.append(step)
            step = self.visited[step]
        return path[-1]

    def bfs(self, start, goal, graph):
        queue = deque([start])
        # This keeps track of where each tile was reached from.
        visited = {start: None}

        while queue:
            cur_node = queue.popleft()
            if cur_node == goal:
                break
            next_nodes = graph.get(cur_node, ())

            for next_node in next_nodes:
                if next_node not in visited and next_node not in self.game.object_handler.npc_positions:
                    queue.append(next_node)
                    visited[next_node] = cur_node

        return visited

    def get_distances(self, start):
        queue = deque([start])
        distances = {start: 0}

        while queue:
            cur_node = queue.popleft()
            for next_node in self.graph.get(cur_node, ()):
                if next_node not in distances:
                    distances[next_node] = distances[cur_node] + 1
                    queue.append(next_node)

        return distances

    def get_next_nodes(self, x, y):
        return [
            (x + dx, y + dy)
            for dx, dy in self.ways
            if (
                0 <= x + dx < self.game.map.cols
                and 0 <= y + dy < self.game.map.rows
                and (x + dx, y + dy) not in self.game.map.world_map
            )
        ]

    def get_graph(self):
        for y, row in enumerate(self.map):
            for x, col in enumerate(row):
                if not col:
                    self.graph[(x, y)] = self.graph.get((x, y), []) + self.get_next_nodes(x, y)