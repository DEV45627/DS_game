import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from core.ui import Sfx
from game.config import H, HP_LOSS_WRONG, W
from game.save import DEFAULT_PROGRESS
from scenes.base import App
from scenes.challenges.advanced_rooms import BSTRoom, BossRoom, GraphRoom, ListRoom
from scenes.challenges.queue_room import QueueRoom
from scenes.challenges.room_entry import start_challenge
from scenes.challenges.stack_room import StackRoom
from scenes.explore import ExploreScene


class TestDungeonRoomRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        screen = pygame.display.set_mode((W, H))
        self.app = App(screen, sfx=Sfx(), logical=(W, H))
        progress = dict(DEFAULT_PROGRESS)
        progress["completed"] = {}
        progress["achievements"] = []
        self.explore = ExploreScene(self.app, progress)
        self.app.push(self.explore)

    def test_every_portal_routes_to_a_playable_room(self):
        expected = {
            "stack": StackRoom,
            "queue": QueueRoom,
            "list": ListRoom,
            "bst": BSTRoom,
            "graph": GraphRoom,
            "boss": BossRoom,
        }
        for key, room_type in expected.items():
            start_challenge(self.app, self.explore, key)
            self.assertIsInstance(self.app.scene, room_type)
            self.assertTrue(self.app.scene.lesson["rule"])
            self.app.pop()

    def test_three_invalid_actions_require_level_restart(self):
        room = StackRoom(self.app, self.explore, "stack")
        self.app.push(room)
        wrong = next(h for h in room.hotspots if not h.correct)
        start_hp = self.explore.progress["hp"]
        for _ in range(3):
            room.on_use(wrong)
        self.assertEqual(room.mistakes, 3)
        self.assertTrue(room.locked_out)
        self.assertEqual(self.explore.progress["hp"],
                         start_hp - 3 * HP_LOSS_WRONG)
        room.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r))
        self.assertIsInstance(self.app.scene, StackRoom)
        self.assertFalse(self.app.scene.locked_out)
        self.assertEqual(self.explore.progress["hp"],
                         self.explore.progress["max_hp"])


if __name__ == "__main__":
    unittest.main()
