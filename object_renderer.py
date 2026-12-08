import math
import pygame as pg
from settings import *


class ObjectRenderer:
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.wall_textures = self.load_wall_textures()
        self.sky_image = self.get_texture('resources/textures/sky.png', (WIDTH, HALF_HEIGHT))
        self.sky_offset = 0
        self.blood_screen = self.get_texture('resources/textures/blood_screen.png', RES)
        self.damage_screen = self.get_texture('resources/textures/damage.png', RES)
        self.damage_flash_started = None
        self.digit_size = 90
        self.digit_images = [self.get_texture(f'resources/textures/digits/{i}.png', [self.digit_size] * 2)
                             for i in range(11)]
        self.digits = dict(zip(map(str, range(11)), self.digit_images))
        self.game_over_image = self.get_texture('resources/textures/game_over.png', RES)
        self.win_image = self.get_texture('resources/textures/win.png', RES)

        self.ammo_digit_size = 45
        self.ammo_separator = self.get_texture(
            'resources/textures/digits/11.png', (24, 24)
        )
        self.ammo_digits = {
            str(i): self.get_texture(
                f'resources/textures/digits/{i}.png',
                (self.ammo_digit_size, self.ammo_digit_size)
            )
            for i in range(10)
        }
        self.no_ammo_font = pg.font.Font(None, 38)
        self.boss_name_font = pg.font.Font(None, 32)
                          
    def draw(self):
        self.draw_background()
        self.render_game_objects()
        if self.game.debug_npc_health_bars:
            self.draw_npc_health_bars()
        if self.game.debug_npc_sight_lines:
            self.draw_npc_sight_lines()
        if self.game.debug_hitboxes:
            self.draw_npc_hitboxes()
        self.draw_player_health()
        self.draw_boss_health()
        if self.game.player.active_weapon == 'shell' or self.game.player.quick_sharp_attack:
            self.draw_ammo()
        self.draw_crosshair()
        self.draw_low_health_overlay()
        self.draw_damage_overlay()

    def draw_low_health_overlay(self):
        health = self.game.player.health
        if health <= 10:
            opacity = 200
        elif health <= 20:
            opacity = 130
        elif health <= 30:
            opacity = 70
        elif health <= 45:
            opacity = 80
        else:
            return

        original_alpha = self.damage_screen.get_alpha()
        self.damage_screen.set_alpha(opacity)
        self.screen.blit(self.damage_screen, (0, 0))
        self.damage_screen.set_alpha(original_alpha)

    def draw_damage_overlay(self):
        if self.damage_flash_started is None:
            return

        duration = 300
        elapsed = pg.time.get_ticks() - self.damage_flash_started
        if elapsed >= duration:
            self.damage_flash_started = None
            return

        opacity = round(220 * (1 - elapsed / duration))
        original_alpha = self.blood_screen.get_alpha()
        self.blood_screen.set_alpha(opacity)
        self.screen.blit(self.blood_screen, (0, 0))
        self.blood_screen.set_alpha(original_alpha)

    def draw_npc_hitboxes(self):
        for npc in self.game.object_handler.npc_list:
            if npc.alive and npc.hit_rect is not None:
                pg.draw.rect(self.screen, 'lime', npc.hit_rect, 1)

    def draw_npc_health_bars(self):
        ray_results = self.game.raycasting.ray_casting_result
        if not ray_results:
            return

        for npc in self.game.object_handler.npc_list:
            if (
                npc is self.game.object_handler.boss
                or not npc.alive
                or npc.screen_rect is None
                or npc.health == npc.max_health
            ):
                continue

            width = max(24, min(80, npc.screen_rect.width))
            height = max(4, width // 12)
            x = npc.screen_rect.centerx - width // 2
            y = npc.screen_rect.top - height - 4
            health_ratio = max(0, min(1, npc.health / npc.max_health))
            bar_surface = pg.Surface((width, height), pg.SRCALPHA)
            bar_rect = pg.Rect(0, 0, width, height)
            pg.draw.rect(bar_surface, 'darkred', bar_rect)
            pg.draw.rect(
                bar_surface,
                'lime',
                (0, 0, round(width * health_ratio), height)
            )
            pg.draw.rect(bar_surface, 'black', bar_rect, 1)

            visible_spans = []
            span_start = None
            for screen_x in range(max(0, x), min(WIDTH, x + width)):
                ray = screen_x // SCALE
                visible = (
                    ray < len(ray_results)
                    and ray_results[ray][0] >= npc.norm_dist - 0.05
                )
                if visible and span_start is None:
                    span_start = screen_x
                elif not visible and span_start is not None:
                    visible_spans.append((span_start, screen_x))
                    span_start = None
            if span_start is not None:
                visible_spans.append((span_start, min(WIDTH, x + width)))

            for span_left, span_right in visible_spans:
                self.screen.blit(
                    bar_surface,
                    (x, y),
                    (span_left - x, 0, span_right - span_left, height)
                )

    def draw_npc_sight_lines(self):
        cell_size = 18
        map_width = self.game.map.cols * cell_size
        map_height = self.game.map.rows * cell_size
        origin = (20, 120)
        overlay = pg.Surface((map_width, map_height), pg.SRCALPHA)
        overlay.fill((0, 0, 0, 190))

        for wall_x, wall_y in self.game.map.world_map:
            pg.draw.rect(
                overlay,
                (90, 90, 90, 255),
                (wall_x * cell_size, wall_y * cell_size, cell_size, cell_size)
            )

        player_pos = (
            round(self.game.player.x * cell_size),
            round(self.game.player.y * cell_size),
        )
        for npc in self.game.object_handler.npc_list:
            if not npc.alive:
                continue

            npc_pos = (round(npc.x * cell_size), round(npc.y * cell_size))
            if npc.ray_cast_player_npc():
                pg.draw.line(overlay, (255, 150, 0, 255), npc_pos, player_pos, 2)
            pg.draw.circle(overlay, (230, 60, 60, 255), npc_pos, 4)

        player_angle = self.game.player.angle
        marker_tip = (
            player_pos[0] + math.cos(player_angle) * 11,
            player_pos[1] + math.sin(player_angle) * 11,
        )
        marker_points = [marker_tip]
        for step in range(13):
            angle = player_angle + math.pi / 2 + math.pi * step / 12
            marker_points.append((
                player_pos[0] - math.cos(player_angle) * 2 + math.cos(angle) * 5,
                player_pos[1] - math.sin(player_angle) * 2 + math.sin(angle) * 5,
            ))
        pg.draw.polygon(
            overlay,
            (70, 255, 100, 255),
            [(round(x), round(y)) for x, y in marker_points]
        )
        self.screen.blit(overlay, origin)

    def draw_crosshair(self):
        aim_scale = ADS_AIM_SCALE if self.game.player.aiming else 1.0
        half_width = max(1, round(AIM_HALF_WIDTH[self.game.difficulty] * aim_scale))
        marker_height = max(1, round(AIM_HALF_HEIGHT * aim_scale))
        left_x = HALF_WIDTH - half_width
        right_x = HALF_WIDTH + half_width

        pg.draw.line(
            self.screen, 'white',
            (left_x, HALF_HEIGHT - marker_height),
            (left_x, HALF_HEIGHT + marker_height), 2
        )
        pg.draw.line(
            self.screen, 'white',
            (right_x, HALF_HEIGHT - marker_height),
            (right_x, HALF_HEIGHT + marker_height), 2
        )
        pg.draw.line(self.screen, 'white', (HALF_WIDTH - 7, HALF_HEIGHT), (HALF_WIDTH + 7, HALF_HEIGHT), 2)
        pg.draw.line(self.screen, 'white', (HALF_WIDTH, HALF_HEIGHT - 7), (HALF_WIDTH, HALF_HEIGHT + 7), 2)

    def win(self):
        self.screen.blit(self.win_image, (0, 0))

    def game_over(self):
        self.screen.blit(self.game_over_image, (0, 0))

    def draw_boss_health(self):
        boss = self.game.object_handler.boss

        if boss is None or not boss.alive:
            return

        width = 600
        height = 24
        x = (WIDTH - width) // 2
        y = 50

        name = self.boss_name_font.render('Cyber Demon', True, 'white')
        self.screen.blit(name, name.get_rect(midbottom=(HALF_WIDTH, y - 6)))

        pg.draw.rect(self.screen, 'darkred', (x, y, width, height))

        health_width = width * boss.health / boss.max_health
        pg.draw.rect(self.screen, 'red', (x, y, health_width, height))

    def draw_player_health(self):
        health = str(self.game.player.health)
        for i, char in enumerate(health):
            self.screen.blit(self.digits[char], (i * self.digit_size, 0))
        self.screen.blit(self.digits['10'], ((i + 1) * self.digit_size, 0))

    def draw_ammo(self):
        magazine = str(self.game.tool.ammo)
        reserve = str(self.game.tool.reserve_ammo)
        y = HEIGHT - self.ammo_digit_size - 20
        x = WIDTH - 20

        for char in reserve[::-1]:
            x -= self.ammo_digit_size
            self.screen.blit(self.ammo_digits[char], (x, y))

        separator_rect = self.ammo_separator.get_rect(
            midright=(x - 8, y + self.ammo_digit_size // 2)
        )
        self.screen.blit(self.ammo_separator, separator_rect)

        x = separator_rect.left - 8
        for char in magazine[::-1]:
            x -= self.ammo_digit_size
            self.screen.blit(self.ammo_digits[char], (x, y))

        self.draw_no_ammo(y)

    def draw_no_ammo(self, ammo_y):
        started = self.game.tool.no_ammo_started
        if started is None:
            return

        duration = 1000
        elapsed = pg.time.get_ticks() - started
        if elapsed >= duration:
            self.game.tool.no_ammo_started = None
            return

        progress = elapsed / duration
        text = self.no_ammo_font.render('NO AMMO', True, (255, 80, 80))
        text.set_alpha(int(255 * (1 - progress)))
        text_rect = text.get_rect(
            midbottom=(WIDTH - 110, ammo_y - 8 - int(35 * progress))
        )
        self.screen.blit(text, text_rect)

    def player_damage(self):
        self.damage_flash_started = pg.time.get_ticks()

    def draw_background(self):
        # Move the sky with the player's look and pitch.
        self.sky_offset = (self.sky_offset + 4.5 * self.game.player.rel) % WIDTH
        pitch_offset = self.game.player.pitch_offset
        sky_y = pitch_offset
        self.screen.fill(FLOOR_COLOR)
        if sky_y > 0:
            sky_top_color = self.sky_image.get_at((WIDTH // 2, 0))
            pg.draw.rect(
                self.screen,
                sky_top_color,
                (0, 0, WIDTH, min(sky_y, HEIGHT))
            )
        self.screen.blit(self.sky_image, (-self.sky_offset, sky_y))
        self.screen.blit(self.sky_image, (-self.sky_offset + WIDTH, sky_y))

    def render_game_objects(self):
        # Draw far objects first so closer objects appear in front.
        list_objects = sorted(self.game.raycasting.objects_to_render, key=lambda t: t[0], reverse=True)
        for depth, image, pos in list_objects:
            self.screen.blit(image, pos)

    @staticmethod
    def get_texture(path, res=(TEXTURE_SIZE, TEXTURE_SIZE)):
        texture = pg.image.load(path).convert_alpha()
        return pg.transform.scale(texture, res)

    def load_wall_textures(self):
        return {
            1: self.get_texture('resources/textures/1.png'),
            2: self.get_texture('resources/textures/2.png'),
            3: self.get_texture('resources/textures/3.png'),
            4: self.get_texture('resources/textures/4.png'),
            5: self.get_texture('resources/textures/5.png'),
        }