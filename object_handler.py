from sprite_object import *
from npc import *
from random import choices, randrange
import math


class ObjectHandler:
    def __init__(self, game):
        self.game = game
        self.sprite_list = []
        self.npc_list = []
        self.npc_sprite_path = 'resources/sprites/npc/'
        self.static_sprite_path = 'resources/sprites/static_sprites/'
        self.anim_sprite_path = 'resources/sprites/animated_sprites/'
        add_sprite = self.add_sprite
        add_npc = self.add_npc
        self.npc_positions = {}

        self.boss = None
        self.boss_spawned = False
        self.win_trigger = False

        enemy_counts = {
            'pacifist': 15,
            'easy': 15,
            'medium': 20,
            'hard': 25,
        }

        self.enemies = enemy_counts[self.game.difficulty]
        self.npc_types = [SoldierNPC, CacoDemonNPC]
        self.weights = [80, 20]
        self.restricted_area = {(i, j) for i in range(10) for j in range(10)}
        self.accounted_regular_npcs = set()
        self.spawn_npc()

        # Place the normal and animated decorations in the map.
        add_sprite(SpriteObject(game))
        add_sprite(AnimatedSprite(game))
        add_sprite(AnimatedSprite(game, pos=(5.5, 7.5)))
        add_sprite(AnimatedSprite(game, pos=(1.5, 1.5)))
        add_sprite(AnimatedSprite(game, path=self.anim_sprite_path + 'red_light/0.png', pos=(1.5, 7.5)))

        # Extra NPC spawn points can be enabled for testing.
        # add_npc(NPC(game))
        # add_npc(NPC(game, pos=(11.5, 4.5)))

    def spawn_npc(self):
        # Randomly pick enemies, with soldiers appearing more often.
        spawned_types = choices(self.npc_types, self.weights, k=self.enemies)
        soldier_count = sum(npc_type is SoldierNPC for npc_type in spawned_types)
        expected_soldiers = self.enemies * self.weights[0] / sum(self.weights)
        shortage = max(0, expected_soldiers - soldier_count)
        ammo_chance = min(0.95, 0.65 + 0.3 * shortage / expected_soldiers)

        for npc_type in spawned_types:
            pos = x, y = randrange(self.game.map.cols), randrange(self.game.map.rows)
            while (pos in self.game.map.world_map) or (pos in self.restricted_area):
                pos = x, y = randrange(self.game.map.cols), randrange(self.game.map.rows)
            if npc_type is SoldierNPC:
                spawned_npc = npc_type(
                    self.game,
                    pos=(x + 0.5, y + 0.5),
                    ammo_drop_chance=ammo_chance
                )
            else:
                spawned_npc = npc_type(self.game, pos=(x + 0.5, y + 0.5))
            self.accounted_regular_npcs.add(spawned_npc)
            self.add_npc(spawned_npc)

    def spawn_boss(self):
        # Try to place the boss somewhere not too close or too far away using a radius from player
        minimum_dist = 8
        maximum_dist = 15

        valid_positions = []
        fallback_positions = []

        for y in range(self.game.map.rows):
            for x in range(self.game.map.cols):
                pos = (x, y)

                if pos in self.game.map.world_map or pos in self.restricted_area:
                    continue

                distance = math.hypot(
                    x + 0.5 - self.game.player.x,
                    y + 0.5 - self.game.player.y
                )

                if minimum_dist <= distance <= maximum_dist:
                    valid_positions.append((x, y))
                elif distance >= minimum_dist:
                    fallback_positions.append((x, y))

        if valid_positions:
            x, y = choices(valid_positions)[0]
        elif fallback_positions:
            x, y = choices(fallback_positions)[0]
        else:
            return

        self.boss = CyberDemonNPC(
            self.game,
            pos=(x + 0.5, y + 0.5)
        )
        self.add_npc(self.boss)
        self.boss_spawned = True

    def check_win(self):
        if not self.boss_spawned or self.boss is None or self.boss.alive:
            return

        death_finished = self.boss.frame_counter >= len(self.boss.death_images) - 1
        if death_finished:
            self.win_trigger = True
            self.game.enter_end_screen('win')

    def remove_unaccounted_npcs(self):
        unaccounted_npcs = [
            npc for npc in self.npc_list
            if npc.alive
            and not isinstance(npc, CyberDemonNPC)
            and npc not in self.accounted_regular_npcs
        ]
        for npc in unaccounted_npcs:
            npc.health = 0
            npc.check_health()

    def update(self):
        if self.win_trigger:
            self.check_win()
            return

        self.npc_positions = {npc.map_pos for npc in self.npc_list if npc.alive}
        [sprite.update() for sprite in self.sprite_list]
        self.npc_list.sort(
            key=lambda npc: math.hypot(
                npc.x - self.game.player.x,
                npc.y - self.game.player.y
            ) if npc.alive else float('inf')
        )
        [npc.update() for npc in self.npc_list]
        self.remove_unaccounted_npcs()
        alive_regular_npcs = [
            npc for npc in self.npc_list
            if npc.alive and not isinstance(npc, CyberDemonNPC)
        ]

        if not alive_regular_npcs and not self.boss_spawned:
            self.spawn_boss()
        self.check_win()

    def add_npc(self, npc):
        self.npc_list.append(npc)

    def add_sprite(self, sprite):
        self.sprite_list.append(sprite)