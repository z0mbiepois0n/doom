from sprite_object import *
from random import randint, random, choice

class NPC(AnimatedSprite):
    def __init__(self, game, path='resources/sprites/npc/soldier/0.png', pos=(10.5, 5.5),
                 scale=0.6, shift=0.38, animation_time=180):
        if game.difficulty == 'pacifist':
            # Dolce (my cat) mode. Obviously, the best choice.
            path = path.replace(
                'resources/sprites/npc/',
                'resources/sprites/pacifist/npc/',
                1
            )
        super().__init__(game, path, pos, scale, shift, animation_time)
        self.attack_images = self.get_images(self.path + '/attack')
        self.death_images = self.get_images(self.path + '/death')
        self.idle_images = self.get_images(self.path + '/idle')
        self.pain_images = self.get_images(self.path + '/pain')
        self.walk_images = self.get_images(self.path + '/walk')

        self.attack_dist = randint(3, 6)
        self.speed = 0.03
        self.size = 10
        self.player_hit_cooldown = None
        self.last_player_hit_time = None
        self.sharp_damage_multiplier = 1.0
        self.health = 100
        self.max_health = self.health
        self.attack_damage = 7
        accuracy_settings = {
            'pacifist': 0.10,
            'easy': 0.10,
            'medium': 0.15,
            'hard': 0.30,
        }

        self.accuracy = accuracy_settings[self.game.difficulty]
        self.alive = True
        self.pain = False
        self.ray_cast_value = False
        self.head_hit_rect = None
        self.frame_counter = 0
        self.death_animation_prev = pg.time.get_ticks()
        self.player_search_trigger = False
        self.roaming = False
        tracking_memory = {
            'pacifist': 1200,
            'easy': 1200,
            'medium': 2500,
            'hard': 3500,
        }
        self.tracking_memory = tracking_memory[self.game.difficulty]
        self.player_last_seen = None
        self.boss_attack_duration = None
        self.boss_attack_started = None
        self.boss_attack_break_until = None
        roam_speed_multipliers = {
            'pacifist': 0.5,
            'easy': 0.5,
            'medium': 0.7,
            'hard': 0.95,
        }
        variation = 0.8 + random() * 0.4
        self.roam_speed_multiplier = max(
            0.05,
            min(1.0, roam_speed_multipliers[self.game.difficulty] * variation)
        )
        roam_seek_chances = {
            'pacifist': 0.3,
            'easy': 0.3,
            'medium': 0.6,
            'hard': 0.85,
        }
        self.roam_seek_chance = max(
            0.05,
            min(0.95, roam_seek_chances[self.game.difficulty] * variation)
        )
        self.roam_target = None
        speed_multipliers = {
            'pacifist': 0.8,
            'easy': 0.8,
            'medium': 1.0,
            'hard': 1.15,
        }

        self.speed *= speed_multipliers[self.game.difficulty]
        self.roam_speed = self.speed * self.roam_speed_multiplier

    def drop_ammo(self):
        pass
            
    def update(self):
        self.check_animation_time()
        self.head_hit_rect = None
        self.get_sprite()
        self.run_logic()

    def movement(self):
        # Use BFS to find the next tile and walk toward it.
        next_pos = self.game.pathfinding.get_path(self.map_pos, self.game.player.map_pos)
        next_x, next_y = next_pos

        # pg.draw.rect(self.game.screen, 'blue', (100 * next_x, 100 * next_y, 100, 100))
        if next_pos not in self.game.object_handler.npc_positions:
            angle = math.atan2(next_y + 0.5 - self.y, next_x + 0.5 - self.x)
            dx = math.cos(angle) * self.speed
            dy = math.sin(angle) * self.speed
            self.check_wall_collision(dx, dy)

    def roam(self):
        # Pick an open nearby tile when roaming; sometimes move toward the player.
        if self.roam_target is None or self.map_pos == self.roam_target:
            neighbors = self.game.pathfinding.get_next_nodes(*self.map_pos)
            occupied_positions = set()
            for npc in self.game.object_handler.npc_list:
                if npc is self or not npc.alive:
                    continue
                occupied_positions.add(npc.map_pos)
                if npc.roam_target is not None:
                    occupied_positions.add(npc.roam_target)

            neighbors = [
                pos for pos in neighbors
                if pos not in occupied_positions
                and pos != self.game.player.map_pos
            ]
            if neighbors:
                distances_to_player = self.game.pathfinding.get_distances(
                    self.game.player.map_pos
                )
                current_distance = distances_to_player.get(self.map_pos)
                closer_neighbors = [
                    pos for pos in neighbors
                    if current_distance is not None
                    and distances_to_player.get(pos, float('inf')) < current_distance
                ]
                if closer_neighbors and random() < self.roam_seek_chance:
                    self.roam_target = choice(closer_neighbors)
                else:
                    self.roam_target = choice(neighbors)
            else:
                self.roam_target = None

        if self.roam_target is None:
            self.animate(self.idle_images)
            return

        target_x, target_y = self.roam_target
        angle = math.atan2(target_y + 0.5 - self.y, target_x + 0.5 - self.x)
        self.check_wall_collision(
            math.cos(angle) * self.roam_speed,
            math.sin(angle) * self.roam_speed
        )

    def attack(self):
        if self.animation_trigger:
            self.game.sound.npc_shot.play()
            damage_multipliers = {
                'pacifist': 0.75,
                'easy': 0.75,
                'medium': 1.0,
                'hard': 1.15,
            }

            damage = round(
                self.attack_damage *
                damage_multipliers[self.game.difficulty]
            )
            if random() < self.accuracy:
                time_now = pg.time.get_ticks()
                if (
                    self.player_hit_cooldown is None
                    or self.last_player_hit_time is None
                    or time_now - self.last_player_hit_time >= self.player_hit_cooldown
                ):
                    self.game.player.get_damage(damage)
                    self.last_player_hit_time = time_now

    def boss_attack_on_break(self, time_now):
        if self.boss_attack_duration is None:
            return False

        if self.boss_attack_break_until is not None:
            if time_now < self.boss_attack_break_until:
                return True
            self.boss_attack_break_until = None
            self.boss_attack_started = None

        if self.boss_attack_started is None:
            self.boss_attack_started = time_now
        elif time_now - self.boss_attack_started >= self.boss_attack_duration:
            self.boss_attack_break_until = time_now + 1700
            self.boss_attack_started = None
            return True

        return False

    def check_wall(self, x, y):
        return (x, y) not in self.game.map.world_map
    
    def check_wall_collision(self, dx, dy):
        if self.check_wall(int(self.x + dx * self.size), int(self.y)):
            self.x += dx
        if self.check_wall(int(self.x), int(self.y + dy * self.size)):
            self.y += dy

    def animate_death(self):
        if not self.alive:
            if not self.game.global_trigger:
                return

            if self.frame_counter < len(self.death_images) - 1:
                self.death_images.rotate(-1)
                self.image = self.death_images[0]
                self.frame_counter += 1

    def animate_pain(self):
        self.animate(self.pain_images)
        if self.animation_trigger:
            self.pain = False

    def check_hit_in_npc(self):
        # A shot hits only if the aim box overlaps and there is no wall in the way.
        if not self.game.player.shot:
            return
        if self.hit_rect is None:
            return

        aim_scale = ADS_AIM_SCALE if self.game.player.aiming else 1.0
        aim_half_width = max(1, round(AIM_HALF_WIDTH[self.game.difficulty] * aim_scale))
        aim_half_height = max(1, round(AIM_HALF_HEIGHT * aim_scale))
        aim_area = pg.Rect(
            HALF_WIDTH - aim_half_width,
            HALF_HEIGHT - aim_half_height,
            aim_half_width * 2 + 1,
            aim_half_height * 2 + 1,
        )
        hit_area = self.hit_rect.clip(aim_area)
        if hit_area.width <= 0 or hit_area.height <= 0:
            return

        ray_results = self.game.raycasting.ray_casting_result
        if not ray_results:
            return

        first_ray = max(0, hit_area.left // SCALE)
        last_ray = min(len(ray_results) - 1, (hit_area.right - 1) // SCALE)
        visible_overlap = any(
            ray_results[ray][0] >= self.norm_dist - 0.05
            for ray in range(first_ray, last_ray + 1)
        )
        if not visible_overlap:
            return

        headshot = (
            isinstance(self, SoldierNPC)
            and self.game.player.aiming
            and self.head_hit_rect is not None
            and self.head_hit_rect.colliderect(aim_area)
        )
        self.game.sound.npc_pain.play()
        self.game.player.shot = False
        self.pain = True
        if headshot:
            self.health = 0
        else:
            self.health -= self.game.tool.damage
        self.check_health()

    def check_health(self):
        if self.health < 1:
            self.alive = False
            self.death_animation_prev = pg.time.get_ticks()
            self.game.sound.npc_death.play()
            self.drop_ammo()

    def run_logic(self):
        # Choose one action: die, react to pain, chase/attack, search, roam, or wait.
        if self.alive:
            self.ray_cast_value = self.ray_cast_player_npc()
            time_now = pg.time.get_ticks()
            if self.ray_cast_value:
                self.player_search_trigger = True
                self.roaming = False
                self.player_last_seen = time_now
                self.roam_target = None
            elif (
                self.player_search_trigger
                and self.player_last_seen is not None
                and time_now - self.player_last_seen >= self.tracking_memory
            ):
                self.player_search_trigger = False
                self.roaming = True
            if not self.ray_cast_value or self.dist >= self.attack_dist:
                self.boss_attack_started = None

            self.check_hit_in_npc()

            if self.pain:
                self.animate_pain()

            elif self.ray_cast_value:
                if self.dist < self.attack_dist:
                    if self.boss_attack_on_break(time_now):
                        self.animate(self.idle_images)
                    else:
                        self.animate(self.attack_images)
                        self.attack()
                else:
                    self.boss_attack_started = None
                    self.animate(self.walk_images)
                    self.movement()
                    
            elif self.player_search_trigger:
                self.animate(self.walk_images)
                self.movement()

            elif self.roaming:
                self.animate(self.walk_images)
                self.roam()

            else:
                self.animate(self.idle_images)
        else:
            self.animate_death()

    @property
    def map_pos(self):
        return int(self.x), int(self.y)

    def ray_cast_player_npc(self):
        # Check along the line to the player for walls.
        player_x, player_y = self.game.player.pos
        dx = self.x - player_x
        dy = self.y - player_y
        distance = math.hypot(dx, dy)
        steps = max(1, math.ceil(distance * 20))

        for step in range(1, steps):
            fraction = step / steps
            tile = int(player_x + dx * fraction), int(player_y + dy * fraction)
            if tile in self.game.map.world_map:
                return False

        return True

class AmmoBox(SpriteObject):
    def __init__(self, game, pos, amount):
        super().__init__(
            game,
            path='resources/sprites/tool/shell/ammo_box/0.png',
            pos=pos,
            scale=0.2,
            shift=1.75
        )
        self.amount = amount
        self.active = True

    def update(self):
        if not self.active:
            return

        super().update()

        dist = math.hypot(self.game.player.x - self.x, self.game.player.y - self.y)
        if dist < 0.7:
            self.game.tool.reserve_ammo += self.amount
            self.game.tool.request_auto_reload()
            self.active = False

class SoldierNPC(NPC):
    HEAD_CROP_RATIO = 0.22

    def __init__(self, game, path='resources/sprites/npc/soldier/0.png', pos=(10.5, 5.5),
                 scale=0.6, shift=0.38, animation_time=180, ammo_drop_chance=0.65):
        super().__init__(game, path, pos, scale, shift, animation_time)
        self.head_images = {}
        animation_frames = (
            self.images,
            self.attack_images,
            self.death_images,
            self.idle_images,
            self.pain_images,
            self.walk_images,
        )
        source_images = [self.image]
        for frames in animation_frames:
            source_images.extend(frames)
        for image in source_images:
            head_height = max(1, round(image.get_height() * self.HEAD_CROP_RATIO))
            self.head_images[id(image)] = image.subsurface(
                (0, 0, image.get_width(), head_height)
            ).copy()
        self.can_drop_ammo = random() < ammo_drop_chance
        drop_ranges = {
            'pacifist': (4, 6),
            'easy': (4, 6),
            'medium': (4, 8),
            'hard': (5, 10),
        }
        self.ammo_drop_amount = randint(*drop_ranges[self.game.difficulty])

    def get_sprite_projection(self):
        super().get_sprite_projection()
        if self.screen_rect is None:
            return

        head_image = self.head_images.get(id(self.image))
        if head_image is None:
            return

        head_height = max(
            1,
            round(self.screen_rect.height * head_image.get_height() / self.image.get_height())
        )
        projected_head = pg.transform.scale(
            head_image, (self.screen_rect.width, head_height)
        )
        self.head_hit_rect = pg.Rect(
            self.screen_rect.left,
            self.screen_rect.top,
            self.screen_rect.width,
            head_height,
        )
        self.game.raycasting.objects_to_render.append(
            (self.norm_dist, projected_head, self.head_hit_rect.topleft)
        )

    def drop_ammo(self):
        if self.can_drop_ammo:
            ammo_box = AmmoBox(
                self.game,
                pos=(self.x, self.y),
                amount=self.ammo_drop_amount
            )
            self.game.object_handler.add_sprite(ammo_box)
            self.can_drop_ammo = False

class CacoDemonNPC(NPC):
    def __init__(self, game, path='resources/sprites/npc/caco_demon/0.png', pos=(10.5, 6.5),
                 scale=0.7, shift=0.27, animation_time=250):
        super().__init__(game, path, pos, scale, shift, animation_time)
        self.attack_dist = 1.0
        self.health = 150
        self.max_health = self.health
        self.attack_damage = 5
        self.sharp_damage_multiplier = 2.5
        self.speed = 0.02
        self.accuracy = 0.15

class CyberDemonNPC(NPC):
    def __init__(self, game, path='resources/sprites/npc/cyber_demon/0.png', pos=(11.5, 6.0),
                 scale=1.0, shift=0.04, animation_time=210):
        super().__init__(game, path, pos, scale, shift, animation_time)
        boss_stats = {
            'pacifist': {'attack_dist': 9, 'health': 1200, 'speed': 0.03, 'accuracy': 0.25, 'damage': 18},
            'easy': {'attack_dist': 9, 'health': 1200, 'speed': 0.03, 'accuracy': 0.25, 'damage': 18},
            'medium': {'attack_dist': 11, 'health': 1500, 'speed': 0.04, 'accuracy': 0.25, 'damage': 24},
            'hard': {'attack_dist': 14, 'health': 2000, 'speed': 0.05, 'accuracy': 0.5, 'damage': 35},
        }
        stats = boss_stats[self.game.difficulty]
        self.attack_dist = stats['attack_dist']
        self.health = stats['health']
        self.max_health = self.health
        self.attack_damage = stats['damage']
        self.speed = stats['speed']
        self.roam_speed = stats['speed'] * 0.55
        self.roaming = True
        self.accuracy = stats['accuracy']
        if self.game.difficulty in ('medium', 'hard'):
            self.player_hit_cooldown = 1000
        if self.game.difficulty in ('medium', 'hard'):
            self.boss_attack_duration = 5000