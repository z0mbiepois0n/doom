import pygame as pg
from settings import *
import os
from collections import deque

class SpriteObject:
    def __init__(self, game, path='resources/sprites/static_sprites/candlebra.png', 
                pos=(10.5, 3.5), scale=0.7, shift=0.27):
        self.game = game
        self.player = game.player
        self.x, self.y = pos
        if game.difficulty == 'pacifist' and not os.path.isfile(path):
            path = 'resources/sprites/placeholder.png'
        self.image = pg.image.load(path).convert_alpha()
        self.IMAGE_WIDTH = self.image.get_width()
        self.IMAGE_HALF_WIDTH = self.image.get_width() // 2
        self.IMAGE_RATIO = self.IMAGE_WIDTH / self.image.get_height()
        self.dx, self.dy, self.theta, self.screen_x, self.dist, self.norm_dist = 0, 0, 0, 0, 1, 1
        self.sprite_half_width = 0
        self.screen_rect = None
        self.hit_mask = None
        self.hit_rect = None
        self.SPRITE_SCALE = scale
        self.SPRITE_HEIGHT_SHIFT = shift

    def get_sprite_projection(self):
        # Make the sprite smaller or bigger depending on distance.
        HALF_FOV = self.player.fov / 2
        SCREEN_DIST = HALF_WIDTH / math.tan(HALF_FOV)
        proj = SCREEN_DIST / max(self.norm_dist, 0.5) * self.SPRITE_SCALE
        proj_width, proj_height = proj * self.IMAGE_RATIO, proj

        image = pg.transform.scale(self.image, (proj_width, proj_height))

        self.sprite_half_width = proj_width // 2
        height_shift = proj_height * self.SPRITE_HEIGHT_SHIFT
        view_center_y = HALF_HEIGHT + self.player.pitch_offset
        pos = self.screen_x - self.sprite_half_width, view_center_y - proj_height // 2 + height_shift
        self.screen_rect = pg.Rect(
            round(pos[0]), round(pos[1]), round(proj_width), round(proj_height)
        )
        self.hit_mask = pg.mask.from_surface(image)
        hit_bounds = self.hit_mask.get_bounding_rects()
        if hit_bounds:
            self.hit_rect = hit_bounds[0].copy()
            for bounds in hit_bounds[1:]:
                self.hit_rect.union_ip(bounds)
            self.hit_rect.move_ip(self.screen_rect.left, self.screen_rect.top)
        else:
            self.hit_rect = self.screen_rect.copy()

        self.game.raycasting.objects_to_render.append((self.norm_dist, image, pos))

    def get_sprite(self):
        self.screen_rect = None
        self.hit_mask = None
        self.hit_rect = None
        # Find which screen column the sprite should appear on.
        dx = self.x - self.player.x
        dy = self.y - self.player.y
        self.dx, self.dy = dx, dy
        self.theta = math.atan2(dy, dx)

        delta = self.theta - self.player.angle
        if (dx > 0 and self.player.angle > math.pi) or (dx < 0 and dy < 0):
            delta += math.tau

        DELTA_ANGLE = self.player.fov / NUM_RAYS
        delta_rays = delta / DELTA_ANGLE
        self.screen_x = (HALF_NUM_RAYS + delta_rays) * SCALE

        self.dist = math.hypot(dx, dy)
        self.norm_dist = self.dist * math.cos(delta)
        if -self.IMAGE_HALF_WIDTH < self.screen_x < (WIDTH + self.IMAGE_HALF_WIDTH) and self.norm_dist > 0.1:
            self.get_sprite_projection()

    def update(self):
        self.get_sprite()


class AnimatedSprite(SpriteObject):
    def __init__(self, game, path='resources/sprites/animated_sprites/green_light/0.png', 
                pos=(11.5, 3.5), scale=0.8, shift=0.15, animation_time=120):
        super().__init__(game, path, pos, scale, shift)
        self.animation_time = animation_time
        self.path = path.rsplit('/', 1)[0]
        self.images = self.get_images(self.path)
        self.animation_time_prev = pg.time.get_ticks()
        self.animation_trigger = False

    def update(self):
        super().update()
        self.check_animation_time()
        self.animate(self.images)

    def animate(self, images):
        if self.animation_trigger:
            images.rotate(-1)
            self.image = images[0]

    def check_animation_time(self):
        # Change frames with real time so the animation is not frame-rate dependent.
        self.animation_trigger = False
        time_now = pg.time.get_ticks()
        if time_now - self.animation_time_prev > self.animation_time:
            self.animation_time_prev = time_now
            self.animation_trigger = True

    def get_images(self, path):
        images = deque()
        if os.path.isdir(path):
            for file_name in sorted(os.listdir(path)):
                image_path = os.path.join(path, file_name)
                if os.path.isfile(image_path):
                    img = pg.image.load(image_path).convert_alpha()
                    images.append(img)

        if not images and self.game.difficulty == 'pacifist':
            placeholder = pg.image.load('resources/sprites/placeholder.png').convert_alpha()
            images.append(placeholder)
        return images