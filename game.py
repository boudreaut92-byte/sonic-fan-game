#!/usr/bin/env python3
"""
Sonic Fan Game - Post Forces Adventure
A 2D platformer game built with Pygame
"""

import pygame
import sys
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple
import math

# Constants
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
GRAVITY = 0.6
SONIC_WIDTH = 40
SONIC_HEIGHT = 50
SONIC_SPEED = 8
JUMP_POWER = 15

# Colors
COLOR_SKY = (135, 206, 235)
COLOR_GROUND = (34, 139, 34)
COLOR_DARK_BG = (26, 26, 46)
COLOR_CYAN = (0, 212, 255)
COLOR_PINK = (255, 0, 110)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)


class GameScreen(Enum):
    """Game screens"""
    TITLE = 1
    MENU = 2
    CUTSCENE = 3
    GAME = 4
    GAME_OVER = 5
    PAUSE = 6


@dataclass
class Vector2:
    """Simple 2D vector"""
    x: float
    y: float

    def __add__(self, other):
        return Vector2(self.x + other.x, self.y + other.y)

    def __mul__(self, scalar):
        return Vector2(self.x * scalar, self.y * scalar)


class Player:
    """Player character - Sonic"""

    def __init__(self, x: float, y: float):
        self.position = Vector2(x, y)
        self.velocity = Vector2(0, 0)
        self.width = SONIC_WIDTH
        self.height = SONIC_HEIGHT
        self.is_jumping = False
        self.direction = 1  # 1 for right, -1 for left
        self.is_running = False
        self.frame_index = 0
        self.animation_counter = 0

    def update(self, keys: dict):
        """Update player physics and animation"""
        # Horizontal movement
        if keys.get('left'):
            self.velocity.x = -SONIC_SPEED
            self.direction = -1
            self.is_running = True
        elif keys.get('right'):
            self.velocity.x = SONIC_SPEED
            self.direction = 1
            self.is_running = True
        else:
            self.velocity.x *= 0.8
            self.is_running = False

        # Jumping
        if keys.get('jump') and not self.is_jumping:
            self.velocity.y = -JUMP_POWER
            self.is_jumping = True

        # Apply gravity
        self.velocity.y += GRAVITY
        if self.velocity.y > 20:
            self.velocity.y = 20

        # Update position
        self.position.x += self.velocity.x
        self.position.y += self.velocity.y

        # Boundary checks
        if self.position.x < 0:
            self.position.x = 0
        if self.position.x + self.width > SCREEN_WIDTH:
            self.position.x = SCREEN_WIDTH - self.width

        # Ground collision
        ground_y = SCREEN_HEIGHT - 100
        if self.position.y + self.height >= ground_y:
            self.position.y = ground_y - self.height
            self.velocity.y = 0
            self.is_jumping = False

        # Animation
        if self.is_running:
            self.animation_counter += 1
            if self.animation_counter > 5:
                self.frame_index = (self.frame_index + 1) % 4
                self.animation_counter = 0
        else:
            self.frame_index = 0

    def draw(self, surface: pygame.Surface):
        """Draw the player"""
        rect = pygame.Rect(self.position.x, self.position.y, self.width, self.height)

        # Draw Sonic (simplified)
        # Body
        pygame.draw.ellipse(surface, (0, 132, 255), (rect.x + 5, rect.y + 15, rect.width - 10, rect.height - 25))
        # Head
        pygame.draw.circle(surface, (0, 132, 255), (int(rect.centerx + 5), int(rect.y + 12)), 12)
        # Eyes
        pygame.draw.circle(surface, COLOR_WHITE, (int(rect.centerx + 2), int(rect.y + 8)), 3)
        pygame.draw.circle(surface, COLOR_BLACK, (int(rect.centerx + 2), int(rect.y + 8)), 1)


@dataclass
class Ring:
    """Collectible ring"""
    position: Vector2
    radius: int = 15
    collected: bool = False

    def draw(self, surface: pygame.Surface, time: float):
        """Draw the ring with rotation"""
        angle = (time * 0.003) % (math.pi * 2)
        x = int(self.position.x + math.cos(angle) * self.radius)
        y = int(self.position.y + math.sin(angle) * (self.radius * 0.5))
        pygame.draw.circle(surface, (255, 215, 0), (x, y), 3)
        pygame.draw.circle(surface, (255, 215, 0), (x, y), 3, 2)

    def check_collision(self, player: Player) -> bool:
        """Check if player collected the ring"""
        dx = player.position.x + player.width / 2 - self.position.x
        dy = player.position.y + player.height / 2 - self.position.y
        distance = math.sqrt(dx * dx + dy * dy)
        return distance < 40


class Game:
    """Main game class"""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption('Sonic Fan Game - Post Forces Adventure')
        self.clock = pygame.time.Clock()
        self.running = True
        self.current_screen = GameScreen.TITLE
        self.paused = False
        self.font_large = pygame.font.Font(None, 80)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 32)
        self.font_tiny = pygame.font.Font(None, 24)

        # Game state
        self.player = Player(100, SCREEN_HEIGHT - 150)
        self.rings: List[Ring] = []
        self.score = 0
        self.rings_collected = 0
        self.level = 1
        self.lives = 3
        self.cutscene_index = 0
        self.time = 0

        # Cutscenes
        self.cutscenes = [
            {
                "title": "Sonic Forces - The Aftermath",
                "text": "After the defeat of the Infinite and Eggman's Phantom Ruby plan,\nthe world begins to heal...\n\nBut something stirs in the shadows..."
            },
            {
                "title": "A New Threat Emerges",
                "text": "Dr. Eggman's abandoned facilities across the world are being reactivated!\n\nSonic must investigate before it's too late."
            },
            {
                "title": "The Adventure Begins",
                "text": "With Tails and Knuckles by his side, Sonic embarks on a new adventure...\n\nLet the adventure begin!"
            }
        ]

        self.init_level()

    def init_level(self):
        """Initialize the level"""
        self.rings = [
            Ring(Vector2(450, 300)),
            Ring(Vector2(550, 300)),
            Ring(Vector2(750, 350)),
            Ring(Vector2(850, 350)),
            Ring(Vector2(1050, 380)),
            Ring(Vector2(1150, 380)),
        ]
        self.player = Player(100, SCREEN_HEIGHT - 150)

    def handle_events(self):
        """Handle input events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.handle_space()
                elif event.key == pygame.K_p:
                    if self.current_screen == GameScreen.GAME:
                        self.paused = not self.paused
                elif event.key == pygame.K_ESCAPE:
                    if self.current_screen == GameScreen.GAME:
                        self.current_screen = GameScreen.MENU

    def handle_space(self):
        """Handle space key press"""
        if self.current_screen == GameScreen.TITLE:
            self.current_screen = GameScreen.MENU
        elif self.current_screen == GameScreen.CUTSCENE:
            self.next_cutscene()

    def next_cutscene(self):
        """Show next cutscene or start game"""
        self.cutscene_index += 1
        if self.cutscene_index >= len(self.cutscenes):
            self.start_game()
        else:
            self.current_screen = GameScreen.CUTSCENE

    def start_game(self):
        """Start the game"""
        self.current_screen = GameScreen.GAME
        self.paused = False
        self.score = 0
        self.rings_collected = 0
        self.init_level()

    def update(self):
        """Update game state"""
        self.time += 1

        if self.current_screen == GameScreen.GAME and not self.paused:
            keys = self.get_input()
            self.player.update(keys)

            # Check ring collisions
            for ring in self.rings[:]:
                if ring.check_collision(self.player):
                    self.rings.remove(ring)
                    self.rings_collected += 1
                    self.score += 100

            # Check if fell off screen
            if self.player.position.y > SCREEN_HEIGHT:
                self.lives -= 1
                if self.lives <= 0:
                    self.current_screen = GameScreen.GAME_OVER
                else:
                    self.player = Player(100, SCREEN_HEIGHT - 150)

    def get_input(self) -> dict:
        """Get current input state"""
        keys_pressed = pygame.key.get_pressed()
        return {
            'left': keys_pressed[pygame.K_LEFT] or keys_pressed[pygame.K_a],
            'right': keys_pressed[pygame.K_RIGHT] or keys_pressed[pygame.K_d],
            'jump': keys_pressed[pygame.K_SPACE] or keys_pressed[pygame.K_w],
        }

    def draw(self):
        """Draw the game"""
        if self.current_screen == GameScreen.TITLE:
            self.draw_title()
        elif self.current_screen == GameScreen.MENU:
            self.draw_menu()
        elif self.current_screen == GameScreen.CUTSCENE:
            self.draw_cutscene()
        elif self.current_screen == GameScreen.GAME:
            self.draw_game()
        elif self.current_screen == GameScreen.GAME_OVER:
            self.draw_game_over()

        pygame.display.flip()

    def draw_title(self):
        """Draw title screen"""
        gradient_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for y in range(SCREEN_HEIGHT):
            ratio = y / SCREEN_HEIGHT
            r = int(15 * (1 - ratio) + 0 * ratio)
            g = int(26 * (1 - ratio) + 52 * ratio)
            b = int(46 * (1 - ratio) + 96 * ratio)
            pygame.draw.line(gradient_surface, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        self.screen.blit(gradient_surface, (0, 0))

        title_text = self.font_large.render('🔴 SONIC', True, COLOR_CYAN)
        subtitle_text = self.font_medium.render('Post Forces Adventure', True, COLOR_PINK)
        press_text = self.font_small.render('Press SPACE to Start', True, COLOR_WHITE)

        self.screen.blit(title_text, (SCREEN_WIDTH // 2 - title_text.get_width() // 2, 100))
        self.screen.blit(subtitle_text, (SCREEN_WIDTH // 2 - subtitle_text.get_width() // 2, 200))
        self.screen.blit(press_text, (SCREEN_WIDTH // 2 - press_text.get_width() // 2, 400))

    def draw_menu(self):
        """Draw menu screen"""
        self.screen.fill(COLOR_DARK_BG)

        menu_text = self.font_large.render('MAIN MENU', True, COLOR_CYAN)
        play_text = self.font_medium.render('Press SPACE to Play', True, COLOR_CYAN)
        exit_text = self.font_small.render('Close window to exit', True, COLOR_WHITE)

        self.screen.blit(menu_text, (SCREEN_WIDTH // 2 - menu_text.get_width() // 2, 100))
        self.screen.blit(play_text, (SCREEN_WIDTH // 2 - play_text.get_width() // 2, 300))
        self.screen.blit(exit_text, (SCREEN_WIDTH // 2 - exit_text.get_width() // 2, 500))

    def draw_cutscene(self):
        """Draw cutscene"""
        self.screen.fill(COLOR_BLACK)

        if 0 <= self.cutscene_index < len(self.cutscenes):
            cutscene = self.cutscenes[self.cutscene_index]
            title_text = self.font_medium.render(cutscene["title"], True, COLOR_CYAN)
            text_lines = cutscene["text"].split('\n')
            text_surfaces = [self.font_small.render(line, True, COLOR_WHITE) for line in text_lines]

            self.screen.blit(title_text, (SCREEN_WIDTH // 2 - title_text.get_width() // 2, 100))

            y_offset = 250
            for text_surf in text_surfaces:
                self.screen.blit(text_surf, (SCREEN_WIDTH // 2 - text_surf.get_width() // 2, y_offset))
                y_offset += 50

            continue_text = self.font_tiny.render('Press SPACE to continue...', True, COLOR_CYAN)
            self.screen.blit(continue_text, (SCREEN_WIDTH // 2 - continue_text.get_width() // 2, 600))

    def draw_game(self):
        """Draw game screen"""
        # Sky
        self.screen.fill(COLOR_SKY)

        # Clouds
        cloud_x = (self.time * 0.1) % SCREEN_WIDTH
        pygame.draw.ellipse(self.screen, (255, 255, 255, 180), (cloud_x, 100, 160, 80))
        pygame.draw.ellipse(self.screen, (255, 255, 255, 180), (cloud_x + 400, 150, 200, 100))

        # Ground
        pygame.draw.rect(self.screen, COLOR_GROUND, (0, SCREEN_HEIGHT - 100, SCREEN_WIDTH, 100))

        # Platforms
        pygame.draw.rect(self.screen, (139, 69, 19), (400, SCREEN_HEIGHT - 200, 200, 30))
        pygame.draw.rect(self.screen, (139, 69, 19), (700, SCREEN_HEIGHT - 250, 200, 30))
        pygame.draw.rect(self.screen, (139, 69, 19), (1000, SCREEN_HEIGHT - 280, 200, 30))

        # Draw rings
        for ring in self.rings:
            ring.draw(self.screen, self.time)

        # Draw player
        self.player.draw(self.screen)

        # Draw HUD
        ring_text = self.font_small.render(f'Rings: {self.rings_collected}', True, COLOR_CYAN)
        score_text = self.font_small.render(f'Score: {self.score}', True, COLOR_CYAN)
        level_text = self.font_small.render(f'Level: {self.level}-1', True, COLOR_CYAN)
        lives_text = self.font_small.render(f'Lives: {self.lives}', True, COLOR_CYAN)

        self.screen.blit(ring_text, (20, 20))
        self.screen.blit(score_text, (20, 60))
        self.screen.blit(level_text, (SCREEN_WIDTH - 200, 20))
        self.screen.blit(lives_text, (SCREEN_WIDTH - 200, 60))

        if self.paused:
            pause_text = self.font_large.render('PAUSED', True, COLOR_PINK)
            self.screen.blit(pause_text, (SCREEN_WIDTH // 2 - pause_text.get_width() // 2, 300))

    def draw_game_over(self):
        """Draw game over screen"""
        self.screen.fill(COLOR_DARK_BG)

        gameover_text = self.font_large.render('GAME OVER', True, COLOR_PINK)
        score_text = self.font_medium.render(f'Score: {self.score}', True, COLOR_CYAN)
        rings_text = self.font_medium.render(f'Rings: {self.rings_collected}', True, COLOR_CYAN)
        space_text = self.font_small.render('Press SPACE to return to menu', True, COLOR_WHITE)

        self.screen.blit(gameover_text, (SCREEN_WIDTH // 2 - gameover_text.get_width() // 2, 100))
        self.screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 250))
        self.screen.blit(rings_text, (SCREEN_WIDTH // 2 - rings_text.get_width() // 2, 320))
        self.screen.blit(space_text, (SCREEN_WIDTH // 2 - space_text.get_width() // 2, 500))

    def run(self):
        """Main game loop"""
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


def main():
    """Entry point"""
    game = Game()
    game.run()


if __name__ == '__main__':
    main()
