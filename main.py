"""
Final Project: Python not DOOM
Author: Marlowe Mauer
Reflection Questions:
1. How did you choose the goal of your program?
- I choose this through Lucus. I saw him following the video and thought it was really cool so I started doing it too. I was mostly through with it so I decided to have it be my final since I was already working on it.
2. What part of this project challenged you the most? How did you work through that challenge?
- There were so many parts I struggled with. One of the most recent one was that I made it so when you press 'E' you will do a quick melee attack. However, I had it so the ammo counter went away when you had the melee weapon out, and since the way the quick melee was made it basically just equips the melee weapon so the ammo counter went away. I did not like that. I did figure it out but I mostly just brute forced it. At one point I thought I found a fix but it made it so when melee was equipped the ammo counter was there. You can see how I figured it out in the single fire event at line 69 in the player file.
3. If you had 10 more hours to improve or expand your program, what would you change? Why?
- Theres a few main things I'd change and I do plan on implimenting these regardless if I turned it in already or not, add Alicia's custom bat sprite (I have the code written for it but not in this version. yet.) I would also finish the pacifist mode so all the photos of my cat are in. Unfortunately, that one is more up to if my cat poses the way I want him to rather than just sleep all day.

Code Attribution:
Core 3D raycasting engine, sprite projection, and BFS pathfinding adapted from
Coder Space (StanislavPetrovV), "Creating a DOOM (Wolfenstein) - style 3D Game in Python":
https://www.youtube.com/watch?v=ECqUrT7IdqQ
https://github.com/StanislavPetrovV/DOOM-style-Game

Custom features and modifications by author:
- Custom weapon system with melee and ranged weapons
- Custom enemy AI (not really ai) with pathfinding and player search mechanics
- Game difficulty settings
- Debugging features for development and testing (or for fun why not)
- Changed ray casting so ADS is possible and requires hit boxes for a hit to register (original method had it so if it was on screen it would hit)
- My cat is able to be pet in pacifist mode and to win u pet him instead of fighting bc pacifist mode is the best mode
- Made cyberdemon a boss fight with a health bar that may or may not be possible to beat in hard mode (no one has yet)
"""
import pygame as pg
import sys
from settings import *
from map import Map
from player import *
from raycasting import *
from object_renderer import ObjectRenderer
from sprite_object import AnimatedSprite, SpriteObject
from object_handler import *
from tool import Sharp, Tool
from sound import Sound
from pathfinding import *

class Game:
    def __init__(self):
        # Start pygame and set up the screen and clock.
        pg.init()
        pg.mouse.set_visible(False)
        # Set the game window size.
        self.screen = pg.display.set_mode(RES, pg.FULLSCREEN | pg.SCALED)
        # Use this clock to keep the frame rate steady.
        self.clock = pg.time.Clock()
        self.delta_time = 1
        self.global_trigger = False
        self.global_event = pg.USEREVENT + 0
        pg.time.set_timer(self.global_event, 40)
        self.paused = True
        self.start_menu = True
        self.end_screen = None
        self.end_screen_background = None
        self.end_choice_index = 0
        pg.mouse.set_visible(False)
        self.debug_boost_health = DEBUG_MODE
        self.debug_boost_damage = DEBUG_MODE
        self.debug_hitboxes = False
        self.debug_sharp_map = False
        self.debug_npc_sight_lines = False
        self.debug_npc_health_bars = True
        self.debug_option_names = (
            'hitboxes', 'boost_health', 'boost_damage', 'sharp_map',
            'sight_lines', 'npc_health_bars'
        )
        self.difficulty = 'easy'
        self.difficulty_names = {
            'pacifist': 'Pacifist',
            'easy': 'Easy',
            'medium': 'Medium',
            'hard': 'Hard',
        }
        self.difficulty_options = ['easy', 'medium', 'hard', 'pacifist']
        self.visible_difficulty_options = self.get_visible_difficulty_options()
        self.shift_mode = bool(pg.key.get_mods() & pg.KMOD_SHIFT)
        self.action_button_rect = pg.Rect(HALF_WIDTH - 230, 260, 460, 72)
        self.end_choice_rects = (
            pg.Rect(HALF_WIDTH - 210, 620, 420, 64),
            pg.Rect(HALF_WIDTH - 210, 704, 420, 64),
        )
        difficulty_positions = {
            'easy': (0, 0),
            'medium': (1, 0),
            'hard': (2, 0),
            'pacifist': (1, 1),
        }
        difficulty_row_width = 3 * 230 + 2 * 12
        difficulty_row_left = HALF_WIDTH - difficulty_row_width // 2
        self.difficulty_rects = {
            difficulty: pg.Rect(
                difficulty_row_left + column * 242,
                395 + row * 80,
                230,
                64,
            )
            for difficulty, (column, row) in difficulty_positions.items()
        }
        self.debug_rects = {
            option: pg.Rect(360 + (index % 2) * 440, 565 + (index // 2) * 54, 420, 46)
            for index, option in enumerate(self.debug_option_names)
        }
        self.difficulty_index = self.visible_difficulty_options.index(self.difficulty)
        self.menu_font = pg.font.Font('resources/fonts/PixelifySans.ttf', 38)
        self.menu_label_font = pg.font.Font('resources/fonts/PixelifySans.ttf', 26)
        self.menu_hint_font = pg.font.Font('resources/fonts/PixelifySans.ttf', 20)
        background = pg.image.load('resources/textures/screengrab.png').convert()
        background = pg.transform.smoothscale(background, RES)
        background = pg.transform.smoothscale(
            background, (max(1, WIDTH // 14), max(1, HEIGHT // 14))
        )
        self.menu_background = pg.transform.smoothscale(background, RES)
        logo = pg.image.load('resources/textures/logo.png').convert_alpha()
        self.menu_logo = pg.transform.smoothscale(logo, (680, 100))
        self.new_game()

    def get_visible_difficulty_options(self):
        if pg.key.get_mods() & pg.KMOD_SHIFT:
            return list(self.difficulty_options)
        return [
            difficulty for difficulty in self.difficulty_options
            if difficulty != 'pacifist'
        ]
        
        
    def new_game(self):
        # Recreate the game objects whenever a new game starts.
        self.map = Map(self)
        self.player = Player(self)
        self.tool = Tool(self)
        self.sharp = Sharp(self)
        self.object_renderer = ObjectRenderer(self)
        self.raycasting = RayCasting(self)
        self.object_handler = ObjectHandler(self)
        self.sound = Sound(self)
        self.pathfinding = PathFinding(self)
        pg.mixer.music.play(-1)

    def return_to_start_menu(self):
        self.paused = True
        self.start_menu = True
        self.end_screen = None
        self.player.shot = False
        pg.mouse.set_visible(False)
        pg.mouse.get_rel()

    def enter_end_screen(self, result):
        frame = self.screen.copy()
        frame = pg.transform.smoothscale(
            frame, (max(1, WIDTH // 14), max(1, HEIGHT // 14))
        )
        self.end_screen_background = pg.transform.smoothscale(frame, RES)
        self.paused = True
        self.start_menu = False
        self.end_screen = result
        self.end_choice_index = 0
        self.player.shot = False
        pg.mouse.set_visible(False)
        pg.mouse.get_rel()

    def activate_end_choice(self):
        if self.end_choice_index == 0:
            self.return_to_start_menu()
        else:
            pg.quit()
            sys.exit()

        
    def update(self):
        # Update the player and all game parts, then clear the shot flag.
        self.player.update()
        self.raycasting.update()
        self.object_handler.update()
        self.player.shot = False
        self.tool.update()
        self.sharp.update()
        if not self.sharp.swinging and self.player.quick_sharp_return_weapon is not None:
            self.player.active_weapon = self.player.quick_sharp_return_weapon
            self.player.quick_sharp_return_weapon = None
        if not self.sharp.swinging:
            self.player.quick_sharp_attack = False
        self.delta_time = self.clock.tick(FPS)
        pg.display.set_caption(f"{self.clock.get_fps() :.1f}")
    
    def draw(self):
        # Draw the scene, or show the win screen instead.
        # self.screen.fill('black')
        if self.object_handler.win_trigger:
            self.object_renderer.win()
        else:
            self.object_renderer.draw()
            if self.player.active_weapon == 'sharp':
                self.sharp.draw()
            else:
                self.tool.draw()
            if self.debug_sharp_map:
                self.sharp.draw_debug_map(
                    show_reach=self.player.active_weapon == 'sharp'
                )
        # self.map.draw()
        # self.player.draw()
    
    def draw_menu_button(self, rect, label, selected=False):
        pg.draw.rect(self.screen, (36, 39, 42), rect.move(6, 7))
        pg.draw.rect(self.screen, (120, 124, 128), rect)
        face = rect.inflate(-8, -8)
        pg.draw.rect(self.screen, (126, 131, 136) if selected else (91, 96, 101), face)
        pg.draw.line(self.screen, (220, 223, 226), face.topleft, face.topright, 3)
        pg.draw.line(self.screen, (220, 223, 226), face.topleft, face.bottomleft, 3)
        pg.draw.line(self.screen, (55, 59, 63), face.bottomleft, face.bottomright, 3)
        pg.draw.line(self.screen, (55, 59, 63), face.topright, face.bottomright, 3)
        text = self.menu_font.render(label, True, (242, 244, 246))
        shadow = self.menu_font.render(label, True, (35, 38, 41))
        text_rect = text.get_rect(center=rect.center)
        self.screen.blit(shadow, text_rect.move(2, 2))
        self.screen.blit(text, text_rect)

    def activate_menu_action(self):
        selected_difficulty = self.visible_difficulty_options[self.difficulty_index]
        difficulty_changed = selected_difficulty != self.difficulty
        self.difficulty = selected_difficulty
        if difficulty_changed or self.start_menu:
            self.new_game()
        self.paused = False
        self.start_menu = False
        pg.mouse.set_visible(False)
        pg.mouse.get_rel()

    def draw_pause_menu(self):
        self.screen.blit(self.menu_background, (0, 0))
        overlay = pg.Surface(RES, pg.SRCALPHA)
        overlay.fill((10, 12, 15, 112))
        self.screen.blit(overlay, (0, 0))
        logo_rect = self.menu_logo.get_rect(center=(HALF_WIDTH, 112))
        self.screen.blit(self.menu_logo, logo_rect)
        title = 'NEW GAME' if self.start_menu else 'PAUSED'
        title_surface = self.menu_label_font.render(title, True, (220, 224, 228))
        self.screen.blit(title_surface, title_surface.get_rect(center=(HALF_WIDTH, 207)))
        self.draw_menu_button(
            self.action_button_rect,
            'START GAME' if self.start_menu else 'RESUME GAME',
        )

        visible_difficulties = self.get_visible_difficulty_options()
        self.visible_difficulty_options = visible_difficulties
        shift_mode = bool(pg.key.get_mods() & pg.KMOD_SHIFT)
        if shift_mode != self.shift_mode:
            self.shift_mode = shift_mode
            if self.difficulty in visible_difficulties:
                self.difficulty_index = visible_difficulties.index(self.difficulty)
            else:
                self.difficulty_index = 0
        if self.difficulty_index >= len(visible_difficulties):
            self.difficulty_index = 0
        section = self.menu_hint_font.render('DIFFICULTY', True, (204, 209, 214))
        self.screen.blit(section, section.get_rect(center=(HALF_WIDTH, 365)))
        for index, difficulty in enumerate(visible_difficulties):
            self.draw_menu_button(
                self.difficulty_rects[difficulty],
                self.difficulty_names[difficulty].upper(),
                selected=index == self.difficulty_index,
            )

        if shift_mode:
            debug_states = {
                'hitboxes': self.debug_hitboxes,
                'boost_health': self.debug_boost_health,
                'boost_damage': self.debug_boost_damage,
                'sharp_map': self.debug_sharp_map,
                'sight_lines': self.debug_npc_sight_lines,
                'npc_health_bars': self.debug_npc_health_bars,
            }
            debug_labels = {
                'hitboxes': 'HITBOXES (H)',
                'boost_health': 'BOOSTED HEALTH (G)',
                'boost_damage': 'BOOSTED DAMAGE (D)',
                'sharp_map': 'SHARP MAP (M)',
                'sight_lines': 'SIGHT LINES (S)',
                'npc_health_bars': 'HEALTH BARS (B)',
            }
            for index, option in enumerate(self.debug_option_names):
                enabled = debug_states[option]
                option_available = option != 'sight_lines' or self.debug_sharp_map
                label = f"[{'X' if enabled else ' '}] {debug_labels[option]}"
                self.draw_menu_button(
                    self.debug_rects[option],
                    label,
                    selected=enabled or not option_available,
                )

        hint = 'LEFT / RIGHT: SELECT     ENTER: START / RESUME     P: PAUSE     ESC: QUIT    W / A / S / D: MOVE     MOUSE: LOOK     LEFT CLICK: SHOOT     E: MELEE'
        hint_surface = self.menu_hint_font.render(hint, True, (204, 209, 214))
        self.screen.blit(hint_surface, hint_surface.get_rect(center=(HALF_WIDTH, HEIGHT - 38)))

        pg.display.flip()
        self.clock.tick(FPS)

    def draw_end_menu(self):
        if self.end_screen_background is None:
            raise RuntimeError('End-screen background was not captured.')
        self.screen.blit(self.end_screen_background, (0, 0))

        overlay = pg.Surface(RES, pg.SRCALPHA)
        overlay.fill((10, 12, 15, 112))
        self.screen.blit(overlay, (0, 0))
        if self.end_screen == 'win':
            result_image = self.object_renderer.win_image
            image_center = (HALF_WIDTH, HALF_HEIGHT - 90)
        else:
            result_image = self.object_renderer.game_over_image.copy()
            result_image.set_colorkey((127, 0, 0))
            image_center = (HALF_WIDTH - 50, HALF_HEIGHT - 180)
        image_rect = result_image.get_rect(center=image_center)
        self.screen.blit(result_image, image_rect)

        result_label = 'YOU WIN' if self.end_screen == 'win' else 'GAME OVER'
        result_surface = self.menu_font.render(result_label, True, (222, 244, 246))
        self.screen.blit(
            result_surface,
            result_surface.get_rect(center=(HALF_WIDTH, 510)),
        )

        title = self.menu_label_font.render('PLAY AGAIN?', True, (220, 224, 228))
        self.screen.blit(title, title.get_rect(center=(HALF_WIDTH, 570)))
        for index, label in enumerate(('YES', 'NO')):
            self.draw_menu_button(
                self.end_choice_rects[index],
                label,
                selected=index == self.end_choice_index,
            )

        hint = 'UP / DOWN: SELECT     ENTER: CONFIRM     YES: MAIN MENU     NO: QUIT'
        hint_surface = self.menu_hint_font.render(hint, True, (204, 209, 214))
        self.screen.blit(hint_surface, hint_surface.get_rect(center=(HALF_WIDTH, HEIGHT - 38)))
        pg.display.flip()
        self.clock.tick(FPS)
        
        

    def check_events(self):
        # Check keyboard, mouse, quit, and timed events.
        self.global_trigger = False

        for event in pg.event.get():
            if event.type == pg.QUIT:
                pg.quit()
                sys.exit()

            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:
                    pg.quit()
                    sys.exit()

                if self.end_screen is not None:
                    if event.key in (pg.K_UP, pg.K_DOWN):
                        self.end_choice_index = 1 - self.end_choice_index
                    elif event.key in (pg.K_RETURN, pg.K_KP_ENTER):
                        self.activate_end_choice()
                    continue

                if event.key == pg.K_p:
                    if not self.start_menu:
                        self.paused = not self.paused
                    continue

                if self.paused:
                    if event.key == pg.K_h:
                        self.debug_hitboxes = not self.debug_hitboxes
                        continue
                    if event.key == pg.K_g:
                        self.debug_boost_health = not self.debug_boost_health
                        self.player.health = self.player.max_health
                        continue
                    if event.key == pg.K_d:
                        self.debug_boost_damage = not self.debug_boost_damage
                        continue
                    if event.key == pg.K_m:
                        self.debug_sharp_map = not self.debug_sharp_map
                        if not self.debug_sharp_map:
                            self.debug_npc_sight_lines = False
                        continue
                    if event.key == pg.K_s:
                        if self.debug_sharp_map:
                            self.debug_npc_sight_lines = not self.debug_npc_sight_lines
                        continue
                    if event.key == pg.K_b:
                        self.debug_npc_health_bars = not self.debug_npc_health_bars
                        continue
                    if event.key == pg.K_LEFT:
                        self.visible_difficulty_options = self.get_visible_difficulty_options()
                        self.difficulty_index = (
                            self.difficulty_index - 1
                        ) % len(self.visible_difficulty_options)
                        continue

                    if event.key == pg.K_RIGHT:
                        self.visible_difficulty_options = self.get_visible_difficulty_options()
                        self.difficulty_index = (
                            self.difficulty_index + 1
                        ) % len(self.visible_difficulty_options)
                        continue

                    if event.key in (pg.K_RETURN, pg.K_KP_ENTER):
                        self.activate_menu_action()
                        continue

            elif event.type == self.global_event:
                if not self.paused:
                    self.global_trigger = True

            if not self.paused:
                self.player.single_fire_event(event)

    def run(self):
        # Run input, update, and draw code in a repeating loop.
        while True:
            self.check_events()

            if not self.paused:
                self.update()
                if not self.paused:
                    self.draw()
                    pg.display.flip()
                elif self.end_screen is not None:
                    self.draw_end_menu()
                else:
                    self.draw_pause_menu()
            elif self.end_screen is not None:
                self.draw_end_menu()
            else:
                self.draw_pause_menu()

if __name__ == '__main__':
    game = Game()
    game.run()
