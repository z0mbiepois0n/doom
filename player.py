from settings import *
import pygame as pg
import math
from object_renderer import *

class Player:
    def __init__(self, game):
        self.game = game
        # Position is stored in map units, not just pixels.
        self.x, self.y = PLAYER_POS
        self.angle = PLAYER_ANGLE
        self.pitch = 0.0
        self.shot = False
        self.active_weapon = 'shell'
        self.quick_sharp_return_weapon = None
        self.quick_sharp_attack = False
        self.melee_cooldown = 450
        self.melee_time_prev = 0
        self.health = self.max_health
        self.rel = 0
        recovery_settings = {
            'pacifist': (2, 900),
            'easy': (2, 900),
            'medium': (2, 1000),
            'hard': (1, 1000),
        }
        self.health_recovery_amount, self.health_recovery_delay = recovery_settings[self.game.difficulty]
        self.time_prev = pg.time.get_ticks()
        self.diag_move_corr = 1 / math.sqrt(2)
        

    def recover_health(self):
        boss = self.game.object_handler.boss
        boss_active = boss is not None and boss.alive
        recovery_amount = self.health_recovery_amount
        recovery_delay = self.health_recovery_delay
        if boss_active:
            recovery_amount = max(1, recovery_amount // 2)
            recovery_delay *= 2

        if self.health < self.max_health and self.check_health_recovery_delay(recovery_delay):
            self.health = min(
                self.health + recovery_amount,
                self.max_health
            )

    @property
    def max_health(self):
        return DEBUG_PLAYER_HEALTH if self.game.debug_boost_health else PLAYER_MAX_HEALTH

    def check_health_recovery_delay(self, recovery_delay):
        time_now = pg.time.get_ticks()
        if time_now - self.time_prev > recovery_delay:
            self.time_prev = time_now
            return True

    def check_game_over(self):
        if self.health < 1 and not self.game.paused:
            self.game.enter_end_screen('lose')

    def get_damage(self, damage):
        if self.game.debug_boost_health:
            damage = round(damage * DEBUG_INCOMING_DAMAGE_MULTIPLIER)
        self.health -= damage
        self.game.object_renderer.player_damage()
        self.game.sound.player_pain.play()
        self.check_game_over()

    def single_fire_event(self, event):
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_1:
                self.quick_sharp_return_weapon = None
                self.quick_sharp_attack = False
                self.active_weapon = 'shell'
            elif event.key == pg.K_2:
                self.quick_sharp_return_weapon = None
                self.quick_sharp_attack = False
                self.active_weapon = 'sharp'
            elif event.key == pg.K_e:
                previous_weapon = self.active_weapon
                self.active_weapon = 'sharp'
                attack_started = self.melee_attack()
                self.quick_sharp_attack = attack_started
                if attack_started and previous_weapon != 'sharp':
                    self.quick_sharp_return_weapon = previous_weapon
                elif not attack_started and previous_weapon != 'sharp':
                    self.active_weapon = previous_weapon
            elif event.key == pg.K_r and self.active_weapon == 'shell':
                self.game.tool.start_reload()

        if event.type == pg.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self.active_weapon == 'sharp':
                    self.melee_attack()
                    return
                if self.shot:
                    return
                if self.game.tool.animation_mode == 'fire':
                    return
                if self.game.tool.reloading:
                    return
                if self.game.tool.ammo <= 0:
                    if self.game.tool.reserve_ammo <= 0:
                        self.game.tool.show_no_ammo()
                    return

                self.game.tool.ammo -= 1
                self.shot = True
                self.game.tool.play_fire_animation()

                if self.game.tool.ammo == 0:
                    if self.game.tool.reserve_ammo == 0:
                        self.game.tool.show_no_ammo()
                    else:
                        self.game.tool.request_auto_reload()

                self.game.sound.shell.play()

    def melee_attack(self):
        # Limit melee attacks and only damage the closest valid target.
        time_now = pg.time.get_ticks()
        if time_now - self.melee_time_prev < self.melee_cooldown:
            return False

        self.melee_time_prev = time_now
        self.game.sharp.swing()
        targets = []

        for npc in self.game.object_handler.npc_list:
            if not npc.alive:
                continue

            dx = npc.x - self.x
            dy = npc.y - self.y
            distance = math.hypot(dx, dy)
            if distance > self.game.sharp.reach:
                continue

            target_angle = math.atan2(dy, dx)
            angle_difference = abs((target_angle - self.angle + math.pi) % math.tau - math.pi)
            if angle_difference > self.game.sharp.attack_arc / 2:
                continue
            if not npc.ray_cast_player_npc():
                continue

            targets.append((distance, npc))

        if targets:
            _, target = min(targets, key=lambda item: item[0])
            damage = round(self.game.sharp.damage * target.sharp_damage_multiplier)
            target.health -= damage
            target.pain = True
            self.game.sound.npc_pain.play()
            target.check_health()
        return True

    def movement(self):
        sin_a = math.sin(self.angle)
        cos_a = math.cos(self.angle)
        dx, dy = 0, 0
        speed = PLAYER_SPEED * self.game.delta_time
        speed_sin = speed * sin_a
        speed_cos = speed * cos_a

        keys = pg.key.get_pressed()
        if keys[pg.K_w]:
            # Move forward and backward based on which way the player faces.
            dx += speed_cos
            dy += speed_sin
        if keys[pg.K_s]:
            dx += -speed_cos
            dy += -speed_sin
        if keys[pg.K_a]:
            dx += speed_sin
            dy += -speed_cos
        if keys[pg.K_d]:
            dx += -speed_sin
            dy += speed_cos

        # Check x and y separately so the player can slide along walls.
        self.check_wall_collision(dx, dy)

        # if keys[pg.K_LEFT]:
        #    self.angle -= PLAYER_ROT_SPEED * self.game.delta_time
        # if keys[pg.K_RIGHT]:
        #     self.angle += PLAYER_ROT_SPEED * self.game.delta_time
        self.angle %= math.tau

    def check_wall(self, x, y):
        return (x, y) not in self.game.map.world_map
    
    def check_wall_collision(self, dx, dy):
        scale = PLAYER_SIZE_SCALE / self.game.delta_time
        if self.check_wall(int(self.x + dx * scale), int(self.y)):
            self.x += dx
        if self.check_wall(int(self.x), int(self.y + dy * scale)):
            self.y += dy
        


    def draw(self):
        pg.draw.line(self.game.screen, 'yellow', (self.x * 100, self.y * 100),
                    (self.x * 100 + WIDTH * math.cos(self.angle),
                     self.y * 100 + WIDTH * math. sin(self.angle)), 2)
        pg.draw.circle(self.game.screen, 'green', (self.x * 100, self.y * 100), 15)

    def mouse_control(self):
        width, height = self.game.screen.get_size()
        rel_x, rel_y = pg.mouse.get_rel()
        pg.mouse.set_pos([width // 2, height // 2])
        pg.mouse.get_rel()
        self.rel = rel_x
        current_sensitivity = (
            ADS_MOUSE_SENSITIVITY
            if self.aiming
            else MOUSE_SENSITIVITY
        )
        self.angle += self.rel * current_sensitivity * self.game.delta_time
        if self.aiming:
            self.pitch = max(
                -ADS_MAX_VERTICAL_ANGLE,
                min(
                    ADS_MAX_VERTICAL_ANGLE,
                    self.pitch - rel_y * ADS_MOUSE_SENSITIVITY * self.game.delta_time
                )
            )
        else:
            self.pitch = 0.0

    @property
    def aiming(self):
        keys = pg.key.get_pressed()
        return (
            self.active_weapon == 'shell'
            and (
                pg.mouse.get_pressed()[2]
                or keys[pg.K_LSHIFT]
                or keys[pg.K_RSHIFT]
            )
        )

    @property
    def fov(self):
        return FOV * ADS_FOV_SCALE if self.aiming else FOV

    @property
    def pitch_offset(self):
        if self.pitch == 0:
            return 0
        screen_dist = HALF_WIDTH / math.tan(self.fov / 2)
        return round(screen_dist * math.tan(self.pitch))

    def update(self):
        self.movement()
        self.mouse_control()
        self.recover_health()

    @property
    def pos(self):
        return self.x, self.y

    @property
    def map_pos(self):
        return int(self.x), int(self.y)
