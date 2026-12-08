from sprite_object import *
from settings import *
import os


class Tool(AnimatedSprite):
    def __init__(self, game, path='resources/sprites/tool/shell/0.png', scale=0.4, animation_time=110):
        if game.difficulty == 'pacifist':
            path = 'resources/sprites/pacifist/tool/shell/0.png'
        super().__init__(game=game, path=path, scale=scale, animation_time=animation_time)
        self.frames = []
        for frame_number in range(6):
            frame_path = f'{self.path}/{frame_number}.png'
            if game.difficulty == 'pacifist' and not os.path.isfile(frame_path):
                frame_path = 'resources/sprites/placeholder.png'
            image = pg.image.load(frame_path).convert_alpha()
            size = int(image.get_width() * scale), int(image.get_height() * scale)
            self.frames.append(pg.transform.smoothscale(image, size))

        self.images = deque(self.frames)
        self.idle_image = self.frames[0]
        self.fire_frames = self.frames[1:3]
        self.reload_frames = self.frames[3:6]
        self.image = self.idle_image
        self.tool_pos = (HALF_WIDTH - self.image.get_width() // 2, HEIGHT - self.image.get_height())
        self.reloading = False
        self.animation_mode = None
        self.fire_frame_index = 0
        self.reload_frame_index = 0
        self.pending_reload = False
        self.ammo = 10
        self.magazine_size = 10
        self.reserve_ammo = 20
        self.reloading_magazine = False
        self.no_ammo_started = None

    def show_no_ammo(self):
        self.no_ammo_started = pg.time.get_ticks()

    @property
    def damage(self):
        damage = DEBUG_SHELL_DAMAGE if self.game.debug_boost_damage else SHELL_DAMAGE
        if self.game.player.aiming:
            damage = round(damage * ADS_DAMAGE_MULT[self.game.difficulty])
        return damage

    def start_reload(self):
        if (not self.reloading and self.ammo < self.magazine_size
                and self.reserve_ammo > 0):
            self.pending_reload = False
            self.reloading = True
            self.reloading_magazine = True
            self.animation_mode = 'reload'
            self.reload_frame_index = 1
            self.image = self.reload_frames[0]
            self.animation_time_prev = pg.time.get_ticks()

    def request_auto_reload(self):
        if (
            self.game.difficulty == 'hard'
            or self.ammo != 0
            or self.reserve_ammo <= 0
            or self.reloading
        ):
            return

        if self.animation_mode == 'fire':
            self.pending_reload = True
        else:
            self.start_reload()

    def play_fire_animation(self):
        if not self.reloading:
            self.animation_mode = 'fire'
            self.fire_frame_index = 1
            self.image = self.fire_frames[0]
            self.animation_time_prev = pg.time.get_ticks()

    def animate(self):
        if not self.animation_trigger:
            return

        if self.animation_mode == 'fire':
            if self.fire_frame_index < len(self.fire_frames):
                self.image = self.fire_frames[self.fire_frame_index]
                self.fire_frame_index += 1
            else:
                self.animation_mode = None
                self.image = self.idle_image
                if self.pending_reload:
                    self.pending_reload = False
                    self.start_reload()

        elif self.animation_mode == 'reload':
            if self.reload_frame_index < len(self.reload_frames):
                self.image = self.reload_frames[self.reload_frame_index]
                self.reload_frame_index += 1
            else:
                needed = self.magazine_size - self.ammo
                loaded = min(needed, self.reserve_ammo)
                self.ammo += loaded
                self.reserve_ammo -= loaded
                self.reloading = False
                self.reloading_magazine = False
                self.animation_mode = None
                self.image = self.idle_image

    def draw(self):
        if self.game.player.aiming:
            pos = (
                HALF_WIDTH - self.image.get_width() // 2,
                HEIGHT - self.image.get_height(),
            )
        else:
            pos = self.tool_pos
        self.game.screen.blit(self.image, pos)

    def update(self):
        self.check_animation_time()
        self.animate()


class Sharp(SpriteObject):
    def __init__(self, game, scale=0.9):
        self.asset_dir = (
            'resources/sprites/pacifist/tool/sharp'
            if game.difficulty == 'pacifist'
            else 'resources/sprites/tool/sharp'
        )
        frame_count = 4 if game.difficulty == 'pacifist' else 6
        frame_paths = [
            os.path.join(self.asset_dir, f'{frame_number}.png')
            for frame_number in range(frame_count)
        ]
        super().__init__(game, path=frame_paths[0], scale=scale, shift=0.15)

        self.frames = []
        for path in frame_paths:
            image = pg.image.load(path).convert_alpha()
            size = (
                max(1, int(image.get_width() * scale)),
                max(1, int(image.get_height() * scale))
            )
            image = pg.transform.scale(image, size)
            pixels = pg.PixelArray(image)
            try:
                for x in range(image.get_width()):
                    for y in range(image.get_height()):
                        color = image.unmap_rgb(pixels[x, y])
                        hue, saturation, value, alpha = color.hsva
                        color.hsva = (hue, min(100, saturation * 1.35), value, alpha)
                        pixels[x, y] = image.map_rgb(color)
            finally:
                del pixels
            self.frames.append(image)

        self.image = self.frames[0]
        self.reach = 1.7
        self.attack_arc = math.radians(100)
        self.swing_duration = 300
        self.swing_started = 0
        self.swinging = False

    def swing(self):
        self.image = self.frames[1]
        self.swing_started = pg.time.get_ticks()
        self.swinging = True

    @property
    def damage(self):
        return DEBUG_SHARP_DAMAGE if self.game.debug_boost_damage else SHARP_DAMAGE

    def update(self):
        if not self.swinging:
            return

        elapsed = pg.time.get_ticks() - self.swing_started
        if elapsed >= self.swing_duration:
            self.image = self.frames[0]
            self.swinging = False
            return

        frame_index = 1 + min(
            len(self.frames) - 2,
            elapsed * (len(self.frames) - 1) // self.swing_duration
        )
        self.image = self.frames[frame_index]

    def draw(self):
        pos = (
            HALF_WIDTH - self.image.get_width() // 2,
            HEIGHT - self.image.get_height()
        )
        self.game.screen.blit(self.image, pos)

    def draw_debug_map(self, show_reach=False):
        # Draw the debug map with walls, enemies, player direction, and melee range.
        cell_size = 18
        map_width = self.game.map.cols * cell_size
        map_height = self.game.map.rows * cell_size
        origin_x, origin_y = 20, 120
        overlay = pg.Surface((map_width, map_height), pg.SRCALPHA)
        overlay.fill((0, 0, 0, 190))

        for wall_x, wall_y in self.game.map.world_map:
            pg.draw.rect(
                overlay,
                (90, 90, 90, 255),
                (wall_x * cell_size, wall_y * cell_size, cell_size, cell_size)
            )

        player_x = self.game.player.x * cell_size
        player_y = self.game.player.y * cell_size
        if show_reach:
            arc_points = []
            arc_steps = 24
            start_angle = self.game.player.angle - self.attack_arc / 2

            for step in range(arc_steps + 1):
                angle = start_angle + self.attack_arc * step / arc_steps
                arc_points.append((
                    player_x + math.cos(angle) * self.reach * cell_size,
                    player_y + math.sin(angle) * self.reach * cell_size
                ))

            pg.draw.polygon(
                overlay,
                (255, 150, 0, 90),
                [(player_x, player_y), *arc_points]
            )
            pg.draw.lines(overlay, (255, 190, 40, 255), False, arc_points, 2)
            pg.draw.line(overlay, (255, 190, 40, 255), (player_x, player_y), arc_points[0], 2)
            pg.draw.line(overlay, (255, 190, 40, 255), (player_x, player_y), arc_points[-1], 2)

        for npc in self.game.object_handler.npc_list:
            if npc.alive:
                if npc.player_search_trigger:
                    color = (255, 220, 0, 255)
                elif npc.player_last_seen is not None:
                    color = (255, 150, 0, 255)
                else:
                    color = (230, 60, 60, 255)
                pg.draw.circle(
                    overlay,
                    color,
                    (round(npc.x * cell_size), round(npc.y * cell_size)),
                    4
                )

        player_angle = self.game.player.angle
        marker_center = (round(player_x), round(player_y))
        marker_tip = (
            player_x + math.cos(player_angle) * 11,
            player_y + math.sin(player_angle) * 11,
        )
        marker_points = [marker_tip]
        for step in range(13):
            angle = player_angle + math.pi / 2 + math.pi * step / 12
            marker_points.append((
                player_x - math.cos(player_angle) * 2 + math.cos(angle) * 5,
                player_y - math.sin(player_angle) * 2 + math.sin(angle) * 5,
            ))
        pg.draw.polygon(
            overlay,
            (70, 255, 100, 255),
            [(round(x), round(y)) for x, y in marker_points]
        )
        self.game.screen.blit(overlay, (origin_x, origin_y))
