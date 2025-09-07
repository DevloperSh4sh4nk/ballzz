import pygame
import sys
import random
import math
import json
import os

# --- Constants & Settings ---
SCREEN_WIDTH = 1100
SCREEN_HEIGHT = 750
FPS = 60
FIELD_COLOR_LIGHT = (40, 180, 99)
FIELD_COLOR_DARK = (30, 160, 89)
LINE_COLOR = (255, 255, 255)
MENU_BG_COLOR = (10, 10, 30)
TEAM_A_COLOR = (220, 50, 50)
TEAM_B_COLOR = (50, 50, 220)
UI_FONT_COLOR = (255, 255, 255)
LEADERBOARD_FILE = "leaderboard.txt"
FONT_FILE = "BebasNeue-Regular.ttf"
NUM_PARTICLES = 200

# --- New color constants for the "Old Skool" menu UI ---
BUTTON_COLOR = (5, 15, 80, 200)
BUTTON_HOVER_COLOR = (255, 215, 0)
BUTTON_TEXT_COLOR = (240, 240, 240)
BUTTON_HOVER_TEXT_COLOR = (10, 10, 10)

# --- FIFA-style UI Colors ---
FIFA_BG_COLOR = (8, 12, 20)
FIFA_ACCENT_COLOR = (0, 200, 255)
FIFA_SECONDARY_COLOR = (30, 45, 70)
FIFA_TEXT_COLOR = (255, 255, 255)
FIFA_SUBTEXT_COLOR = (180, 180, 180)
FIFA_BUTTON_BG = (20, 30, 50, 200)
FIFA_BUTTON_HOVER = (0, 200, 255, 220)
FIFA_BUTTON_TEXT = (255, 255, 255)
FIFA_BUTTON_HOVER_TEXT = (8, 12, 20)
FIFA_PANEL_BG = (15, 25, 40, 240)
FIFA_GRADIENT_TOP = (12, 18, 30)
FIFA_GRADIENT_BOTTOM = (5, 8, 15)
FIFA_GLOW_COLOR = (0, 200, 255, 40)
FIFA_BORDER_COLOR = (40, 60, 90)

# --- Physics Constants ---
PLAYER_ACCELERATION_BASE = 2.2  # Much more responsive
PLAYER_DAMPING = 0.98          # Smooth glide
PLAYER_MAX_SPEED_BASE = 18.0    # Very high top speed
BALL_DAMPING = 0.985
KICK_STRENGTH_DEFAULT = 12
KICK_STRENGTH_MAX = 22
PASS_STRENGTH = 11

# --- Add at the top, after imports ---
LOGO_FILES = [
    "vecteezy_football-club-team-emblem-soccer-badge-shield-logo_14631119.jpg",
    "vecteezy_football-soccer-team-logo_12646079.jpg",
    "7046561.jpg",
    "7078922.jpg"
]

class TunnelParticle:
    def __init__(self, screen_center):
        self.center = screen_center
        self.angle = random.uniform(0, 2 * math.pi)
        self.distance = random.uniform(1, screen_center[0])
        self.speed = random.uniform(1, 4)
        self.thickness = 1
        self.color = (0, 0, 0)
        self.pos = pygame.math.Vector2(0, 0)
        self.prev_pos = pygame.math.Vector2(0, 0)
        self.update()

    def update(self):
        self.prev_pos.x, self.prev_pos.y = self.pos.x, self.pos.y
        self.distance += self.speed
        
        self.pos.x = self.center[0] + math.cos(self.angle) * self.distance
        self.pos.y = self.center[1] + math.sin(self.angle) * self.distance
        
        ratio = self.distance / self.center[0]
        self.thickness = int(1 + ratio * 4)
        
        # --- BUG FIX: Clamp the color value to prevent ValueError ---
        c_unclamped = int(100 + ratio * 155)
        c = max(0, min(255, c_unclamped))
        self.color = (c, c, int(c * 0.8))
        # --- END BUG FIX ---

        if (self.pos.x < 0 or self.pos.x > SCREEN_WIDTH or 
            self.pos.y < 0 or self.pos.y > SCREEN_HEIGHT):
            self.distance = 1
            self.angle = random.uniform(0, 2 * math.pi)
            self.speed = random.uniform(1, 4)
            self.pos.x = self.center[0] + math.cos(self.angle) * self.distance
            self.pos.y = self.center[1] + math.sin(self.angle) * self.distance
            self.prev_pos.x, self.prev_pos.y = self.pos.x, self.pos.y

    def draw(self, surface):
        pygame.draw.line(surface, self.color, self.prev_pos, self.pos, self.thickness)

class SpriteSheetAnimation(pygame.sprite.Sprite):
    def __init__(self, filename, cols, rows, scale=1.0):
        super().__init__()
        self.frames = []
        self.is_running = True
        try:
            self.sheet = pygame.image.load(filename).convert_alpha()
            if scale != 1.0:
                new_size = (int(self.sheet.get_width() * scale), int(self.sheet.get_height() * scale))
                self.sheet = pygame.transform.scale(self.sheet, new_size)
            self.cols = cols; self.rows = rows
            self.frame_width = self.sheet.get_width() // cols; self.frame_height = self.sheet.get_height() // rows
            self._load_frames()
            self.current_frame = 0; self.image = self.frames[self.current_frame]
            self.rect = self.image.get_rect()
            self.animation_speed = 80; self.last_update = pygame.time.get_ticks()
        except pygame.error:
            print(f"Warning: Animation file '{filename}' not found. Skipping animation.")
            self.is_running = False
    def _load_frames(self):
        for row in range(self.rows):
            for col in range(self.cols):
                x = col * self.frame_width; y = row * self.frame_height
                self.frames.append(self.sheet.subsurface(pygame.Rect(x, y, self.frame_width, self.frame_height)))
    def update(self):
        if not self.is_running: return
        now = pygame.time.get_ticks()
        if now - self.last_update > self.animation_speed:
            self.last_update = now; self.current_frame = (self.current_frame + 1) % len(self.frames)
            self.image = self.frames[self.current_frame]

def create_player_image(color, is_user, player_type=None, jersey_number=None, skin_tone=None):
    # Create a more realistic player shape with better proportions and details
    image = pygame.Surface((50, 60), pygame.SRCALPHA)
    
    # Player body (torso) - more realistic football player shape
    body_rect = pygame.Rect(12, 20, 26, 22)
    
    # Enhanced shadow with multiple layers
    pygame.draw.ellipse(image, (0, 0, 0, 60), (body_rect.x + 2, body_rect.y + 2, body_rect.width, body_rect.height))
    pygame.draw.ellipse(image, (0, 0, 0, 40), (body_rect.x + 1, body_rect.y + 1, body_rect.width, body_rect.height))
    pygame.draw.ellipse(image, (0, 0, 0), body_rect)
    
    # Main body with gradient effect
    for y in range(body_rect.height):
        ratio = y / body_rect.height
        r = int(color[0] * (1 - ratio * 0.3))
        g = int(color[1] * (1 - ratio * 0.3))
        b = int(color[2] * (1 - ratio * 0.3))
        pygame.draw.line(image, (r, g, b), (body_rect.x, body_rect.y + y), (body_rect.right, body_rect.y + y))
    
    # Body highlight for 3D effect
    highlight_rect = pygame.Rect(body_rect.x + 2, body_rect.y + 2, body_rect.width // 3, body_rect.height // 2)
    pygame.draw.ellipse(image, (255, 255, 255, 80), highlight_rect)
    
    # Player head - more realistic head shape with better proportions
    head_rect = pygame.Rect(15, 8, 20, 18)
    
    # Head shadow
    pygame.draw.ellipse(image, (0, 0, 0, 60), (head_rect.x + 1, head_rect.y + 1, head_rect.width, head_rect.height))
    pygame.draw.ellipse(image, (0, 0, 0), head_rect)
    
    # Skin tone with variation
    if skin_tone:
        pygame.draw.ellipse(image, skin_tone, (head_rect.x, head_rect.y, head_rect.width, head_rect.height - 2))
    
    # Head highlight
    pygame.draw.ellipse(image, (255, 255, 255, 100), (head_rect.x + 3, head_rect.y + 3, head_rect.width // 3, head_rect.height // 3))
    
    # Player legs - more realistic leg positioning and details
    # Left leg
    left_leg_rect = pygame.Rect(14, 42, 10, 16)
    pygame.draw.ellipse(image, (0, 0, 0, 60), (left_leg_rect.x + 1, left_leg_rect.y + 1, left_leg_rect.width, left_leg_rect.height))
    pygame.draw.ellipse(image, (0, 0, 0), left_leg_rect)
    
    # Left leg with gradient
    for y in range(left_leg_rect.height):
        ratio = y / left_leg_rect.height
        r = int(color[0] * (1 - ratio * 0.4))
        g = int(color[1] * (1 - ratio * 0.4))
        b = int(color[2] * (1 - ratio * 0.4))
        pygame.draw.line(image, (r, g, b), (left_leg_rect.x, left_leg_rect.y + y), (left_leg_rect.right, left_leg_rect.y + y))
    
    # Right leg
    right_leg_rect = pygame.Rect(26, 42, 10, 16)
    pygame.draw.ellipse(image, (0, 0, 0, 60), (right_leg_rect.x + 1, right_leg_rect.y + 1, right_leg_rect.width, right_leg_rect.height))
    pygame.draw.ellipse(image, (0, 0, 0), right_leg_rect)
    
    # Right leg with gradient
    for y in range(right_leg_rect.height):
        ratio = y / right_leg_rect.height
        r = int(color[0] * (1 - ratio * 0.4))
        g = int(color[1] * (1 - ratio * 0.4))
        b = int(color[2] * (1 - ratio * 0.4))
        pygame.draw.line(image, (r, g, b), (right_leg_rect.x, right_leg_rect.y + y), (right_leg_rect.right, right_leg_rect.y + y))
    
    # Player arms - more realistic arm positioning and details
    # Left arm
    left_arm_rect = pygame.Rect(8, 22, 8, 12)
    pygame.draw.ellipse(image, (0, 0, 0, 60), (left_arm_rect.x + 1, left_arm_rect.y + 1, left_arm_rect.width, left_arm_rect.height))
    pygame.draw.ellipse(image, (0, 0, 0), left_arm_rect)
    
    # Left arm with gradient
    for y in range(left_arm_rect.height):
        ratio = y / left_arm_rect.height
        r = int(color[0] * (1 - ratio * 0.3))
        g = int(color[1] * (1 - ratio * 0.3))
        b = int(color[2] * (1 - ratio * 0.3))
        pygame.draw.line(image, (r, g, b), (left_arm_rect.x, left_arm_rect.y + y), (left_arm_rect.right, left_arm_rect.y + y))
    
    # Right arm
    right_arm_rect = pygame.Rect(34, 22, 8, 12)
    pygame.draw.ellipse(image, (0, 0, 0, 60), (right_arm_rect.x + 1, right_arm_rect.y + 1, right_arm_rect.width, right_arm_rect.height))
    pygame.draw.ellipse(image, (0, 0, 0), right_arm_rect)
    
    # Right arm with gradient
    for y in range(right_arm_rect.height):
        ratio = y / right_arm_rect.height
        r = int(color[0] * (1 - ratio * 0.3))
        g = int(color[1] * (1 - ratio * 0.3))
        b = int(color[2] * (1 - ratio * 0.3))
        pygame.draw.line(image, (r, g, b), (right_arm_rect.x, right_arm_rect.y + y), (right_arm_rect.right, right_arm_rect.y + y))
    
    # Add jersey number (random number 1-99)
    if jersey_number:
        try:
            number_font = pygame.font.Font(FONT_FILE, 12)
        except:
            number_font = pygame.font.SysFont("Arial", 12)
        
        number_surf = number_font.render(str(jersey_number), True, (255, 255, 255))
        number_rect = number_surf.get_rect(center=(25, 31))
        image.blit(number_surf, number_rect)
    
    # Add user indicator (golden outline and star)
    if is_user:
        # Enhanced golden outline
        pygame.draw.ellipse(image, (255, 215, 0), (8, 8, 34, 50), 3)
        
        # Add a star indicator
        star_points = [(25, 2), (27, 8), (33, 8), (29, 12), (31, 18), (25, 15), (19, 18), (21, 12), (17, 8), (23, 8)]
        pygame.draw.polygon(image, (255, 215, 0), star_points)
        
        # Add glow effect around user player
        glow_surf = pygame.Surface((54, 64), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_surf, (255, 215, 0, 30), (0, 0, 54, 64))
        image.blit(glow_surf, (-2, -2))
    
    # Add subtle team color accent on jersey
    accent_rect = pygame.Rect(15, 25, 20, 8)
    pygame.draw.ellipse(image, (255, 255, 255, 40), accent_rect)
    
    return image

def create_ball_image():
    # Create a more realistic football/soccer ball with enhanced graphics
    image = pygame.Surface((32, 32), pygame.SRCALPHA)
    
    # Enhanced ball shadow with blur effect
    for shadow in range(3):
        alpha = 40 - shadow * 10
        pygame.draw.circle(image, (0, 0, 0, alpha), (16, 18 + shadow), 14 - shadow * 2)
    
    # Ball outer glow
    for glow in range(3):
        alpha = 30 - glow * 10
        pygame.draw.circle(image, (255, 255, 255, alpha), (16, 16), 15 + glow)
    
    # Main ball body with gradient
    for i in range(13):
        alpha = 255 - (i * 15)
        color = (255, 255, 255, alpha)
        pygame.draw.circle(image, color, (16, 16), 13 - i)
    
    # Enhanced ball pattern (modern soccer ball design)
    # Multiple pentagon patterns for realistic ball
    patterns = []
    for pattern in range(3):
        angle_offset = pattern * 120
        points = []
        for i in range(5):
            angle = (i * 72 + angle_offset) * math.pi / 180
            x = 16 + 6 * math.cos(angle)
            y = 16 + 6 * math.sin(angle)
            points.append((x, y))
        patterns.append(points)
    
    # Draw black pentagons with different opacities
    for i, points in enumerate(patterns):
        opacity = 200 - i * 30
        pygame.draw.polygon(image, (0, 0, 0, opacity), points)
    
    # Draw white connecting lines with glow
    for points in patterns:
        for i in range(5):
            start = points[i]
            end = points[(i + 2) % 5]
            # Glow effect for lines
            for glow in range(2):
                alpha = 150 - glow * 50
                pygame.draw.line(image, (255, 255, 255, alpha), start, end, 3 - glow)
    
    # Corner details with glow
    for i in range(5):
        angle = i * 72 * math.pi / 180 + 36 * math.pi / 180
        x = 16 + 10 * math.cos(angle)
        y = 16 + 10 * math.sin(angle)
        # Glow effect
        for glow in range(2):
            alpha = 100 - glow * 30
            pygame.draw.circle(image, (0, 0, 0, alpha), (int(x), int(y)), 3 - glow)
        pygame.draw.circle(image, (0, 0, 0), (int(x), int(y)), 2)
    
    # Enhanced highlight with multiple layers
    for highlight in range(3):
        alpha = 120 - highlight * 30
        size = 5 - highlight
        pygame.draw.circle(image, (255, 255, 255, alpha), (12, 12), size)
    
    # Add subtle texture dots
    for dot in range(8):
        angle = dot * 45 * math.pi / 180
        dot_radius = 10
        dot_x = 16 + dot_radius * math.cos(angle)
        dot_y = 16 + dot_radius * math.sin(angle)
        pygame.draw.circle(image, (200, 200, 200, 80), (int(dot_x), int(dot_y)), 1)
    
    return image

def create_goal_post_image(width, height, is_left_goal=True):
    """Create a realistic goal post image with 3D effect, shadow, and netting"""
    image = pygame.Surface((width + 30, height + 30), pygame.SRCALPHA)
    # Goal post dimensions
    post_width = 8
    crossbar_height = 8
    # Shadow
    shadow_color = (60, 60, 60, 90)
    pygame.draw.ellipse(image, shadow_color, (8, height + 10, width + 10, 16))
    # Calculate positions
    left_post_x = 15
    right_post_x = width - 5
    crossbar_y = 15
    # Draw goal posts with 3D effect
    # Left post (vertical)
    pygame.draw.rect(image, (100, 100, 100), (left_post_x - 2, crossbar_y - 2, post_width + 4, height - crossbar_y + 4))  # Shadow
    pygame.draw.rect(image, (80, 80, 80), (left_post_x - 1, crossbar_y - 1, post_width + 2, height - crossbar_y + 2))  # Dark outline
    pygame.draw.rect(image, (230, 230, 230), (left_post_x, crossbar_y, post_width, height - crossbar_y))  # Main post
    pygame.draw.rect(image, (255, 255, 255), (left_post_x + 1, crossbar_y + 1, post_width - 2, 2))  # Highlight
    # Right post (vertical)
    pygame.draw.rect(image, (100, 100, 100), (right_post_x - 2, crossbar_y - 2, post_width + 4, height - crossbar_y + 4))  # Shadow
    pygame.draw.rect(image, (80, 80, 80), (right_post_x - 1, crossbar_y - 1, post_width + 2, height - crossbar_y + 2))  # Dark outline
    pygame.draw.rect(image, (230, 230, 230), (right_post_x, crossbar_y, post_width, height - crossbar_y))  # Main post
    pygame.draw.rect(image, (255, 255, 255), (right_post_x + 1, crossbar_y + 1, post_width - 2, 2))  # Highlight
    # Crossbar (horizontal)
    pygame.draw.rect(image, (100, 100, 100), (left_post_x - 2, crossbar_y - 2, right_post_x - left_post_x + post_width + 4, crossbar_height + 4))  # Shadow
    pygame.draw.rect(image, (80, 80, 80), (left_post_x - 1, crossbar_y - 1, right_post_x - left_post_x + post_width + 2, crossbar_height + 2))  # Dark outline
    pygame.draw.rect(image, (230, 230, 230), (left_post_x, crossbar_y, right_post_x - left_post_x + post_width, crossbar_height))  # Main crossbar
    pygame.draw.rect(image, (255, 255, 255), (left_post_x + 1, crossbar_y + 1, right_post_x - left_post_x + post_width - 2, 2))  # Highlight
    # Goal net (more detailed)
    net_color = (220, 220, 220, 120)
    for i in range(0, width - 10, 10):
        pygame.draw.line(image, net_color, (left_post_x + i, crossbar_y + crossbar_height), (left_post_x + i, height), 1)
    for i in range(0, height - crossbar_y, 10):
        pygame.draw.line(image, net_color, (left_post_x, crossbar_y + crossbar_height + i), (right_post_x + post_width, crossbar_y + crossbar_height + i), 1)
    return image

def draw_goals_front(self):
    """Draw the improved goal posts with realistic graphics, aligned with the field edge"""
    # Draw left goal (Team A)
    goal_a_pos = (self.goal_a_rect.x - 15, self.goal_a_rect.y - 15)
    self.screen.blit(self.goal_a_image, goal_a_pos)
    # Draw right goal (Team B)
    goal_b_pos = (self.goal_b_rect.x - 15, self.goal_b_rect.y - 15)
    self.screen.blit(self.goal_b_image, goal_b_pos)

class Button(pygame.sprite.Sprite):
    def __init__(self, x, y, width, height, text, font, on_click=None, style="fifa", game=None):
        super().__init__()
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.on_click = on_click
        self.is_hovered = False
        self.is_pressed = False
        self.style = style
        self.game = game  # Reference to game for sound effects

    def draw(self, surface, is_selected=False):
        if self.style == "fifa":
            self.draw_fifa_style(surface, is_selected)
        else:
            self.draw_classic_style(surface, is_selected)

    def draw_fifa_style(self, surface, is_selected=False):
        # Create button surface with alpha
        button_surface = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        
        # Enhanced background with multiple layers
        if self.is_hovered or is_selected:
            # Outer glow effect
            glow_surface = pygame.Surface((self.rect.width + 8, self.rect.height + 8), pygame.SRCALPHA)
            pygame.draw.rect(glow_surface, FIFA_GLOW_COLOR, (0, 0, self.rect.width + 8, self.rect.height + 8), border_radius=12)
            surface.blit(glow_surface, (self.rect.x - 4, self.rect.y - 4))
            
            # Main button with gradient effect
            bg_color = FIFA_BUTTON_HOVER
            text_color = FIFA_BUTTON_HOVER_TEXT
            
            # Create gradient background
            for y in range(self.rect.height):
                ratio = y / self.rect.height
                r = int(bg_color[0] * (1 - ratio * 0.3))
                g = int(bg_color[1] * (1 - ratio * 0.3))
                b = int(bg_color[2] * (1 - ratio * 0.3))
                a = int(bg_color[3] * (1 - ratio * 0.2))
                pygame.draw.line(button_surface, (r, g, b, a), (0, y), (self.rect.width, y))
        else:
            # Subtle gradient for normal state
            bg_color = FIFA_BUTTON_BG
            text_color = FIFA_BUTTON_TEXT
            
            for y in range(self.rect.height):
                ratio = y / self.rect.height
                r = int(bg_color[0] * (1 - ratio * 0.2))
                g = int(bg_color[1] * (1 - ratio * 0.2))
                b = int(bg_color[2] * (1 - ratio * 0.2))
                a = int(bg_color[3] * (1 - ratio * 0.1))
                pygame.draw.line(button_surface, (r, g, b, a), (0, y), (self.rect.width, y))
        
        # Add subtle border
        border_color = FIFA_ACCENT_COLOR if self.is_hovered or is_selected else FIFA_BORDER_COLOR
        pygame.draw.rect(button_surface, border_color, (0, 0, self.rect.width, self.rect.height), 2, border_radius=10)
        
        # Add top highlight for 3D effect
        if self.is_hovered or is_selected:
            highlight_surface = pygame.Surface((self.rect.width, self.rect.height // 3), pygame.SRCALPHA)
            pygame.draw.rect(highlight_surface, (255, 255, 255, 40), (0, 0, self.rect.width, self.rect.height // 3), border_radius=10)
            button_surface.blit(highlight_surface, (0, 0))
        
        # Draw text with shadow for better readability
        text_surf = self.font.render(self.text, True, text_color)
        
        # Add text shadow
        shadow_surf = self.font.render(self.text, True, (0, 0, 0, 100))
        shadow_rect = text_surf.get_rect(center=(self.rect.width // 2 + 2, self.rect.height // 2 + 2))
        button_surface.blit(shadow_surf, shadow_rect)
        
        # Main text
        text_rect = text_surf.get_rect(center=(self.rect.width // 2, self.rect.height // 2))
        button_surface.blit(text_surf, text_rect)
        
        # Add selection indicator with animation
        if self.is_hovered or is_selected:
            # Animated indicator
            indicator_alpha = int(200 + 55 * abs(math.sin(pygame.time.get_ticks() * 0.01)))
            indicator_surf = pygame.Surface((20, 20), pygame.SRCALPHA)
            pygame.draw.polygon(indicator_surf, (*FIFA_ACCENT_COLOR, indicator_alpha), [(0, 10), (15, 5), (15, 15)])
            indicator_rect = indicator_surf.get_rect(centery=self.rect.height // 2, left=15)
            button_surface.blit(indicator_surf, indicator_rect)
        
        surface.blit(button_surface, self.rect.topleft)

    def draw_classic_style(self, surface, is_selected=False):
        bg_color = BUTTON_HOVER_COLOR if self.is_hovered or is_selected else BUTTON_COLOR
        text_color = BUTTON_HOVER_TEXT_COLOR if self.is_hovered or is_selected else BUTTON_TEXT_COLOR
        
        button_surface = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        button_surface.fill(bg_color)
        surface.blit(button_surface, self.rect.topleft)
        pygame.draw.rect(surface, UI_FONT_COLOR, self.rect, 2, border_radius=5)
        text_surf = self.font.render(self.text, True, text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

        if self.is_hovered:
            selector_surf = self.font.render(">", True, BUTTON_HOVER_COLOR)
            selector_rect = selector_surf.get_rect(centery=self.rect.centery, right=self.rect.left - 20)
            surface.blit(selector_surf, selector_rect)

    def handle_event(self, event):
        self.is_hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            self.is_pressed = True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.is_pressed and self.is_hovered:
                # Play button click sound
                if self.game and self.game.sounds.get('button_click') and self.game.settings.get('sfx_on', True):
                    print('Button click sound played')  # Debug print
                    self.game.sounds['button_click'].play()
                
                if self.on_click:
                    self.on_click()
                self.is_pressed = False
                return True
            self.is_pressed = False
        return False

class TextBox:
    def __init__(self, x, y, width, height, font, style="fifa"):
        self.rect = pygame.Rect(x, y, width, height)
        self.font = font
        self.text = ""
        self.is_active = False
        self.style = style
        if style == "fifa":
            self.color_inactive = FIFA_SECONDARY_COLOR
            self.color_active = FIFA_ACCENT_COLOR
            self.text_color = FIFA_TEXT_COLOR
            self.placeholder_color = FIFA_SUBTEXT_COLOR
        else:
            self.color_inactive = (150, 150, 170)
            self.color_active = (200, 200, 220)
            self.text_color = (0, 0, 0)
            self.placeholder_color = (100, 100, 100)
        self.color = self.color_inactive
        self.placeholder = "Enter player name..."
        self.cursor_blink = 0
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.is_active = not self.is_active
            else:
                self.is_active = False
            self.color = self.color_active if self.is_active else self.color_inactive
        if event.type == pygame.KEYDOWN and self.is_active:
            if event.key == pygame.K_RETURN:
                return True
            elif event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif len(self.text) < 20:
                self.text += event.unicode
        return False
        
    def draw(self, surface):
        if self.style == "fifa":
            self.draw_fifa_style(surface)
        else:
            self.draw_classic_style(surface)
    
    def draw_fifa_style(self, surface):
        # Create textbox surface
        textbox_surface = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        
        # Enhanced background with gradient
        for y in range(self.rect.height):
            ratio = y / self.rect.height
            r = int(FIFA_PANEL_BG[0] * (1 - ratio * 0.3))
            g = int(FIFA_PANEL_BG[1] * (1 - ratio * 0.3))
            b = int(FIFA_PANEL_BG[2] * (1 - ratio * 0.3))
            a = int(FIFA_PANEL_BG[3] * (1 - ratio * 0.2))
            pygame.draw.line(textbox_surface, (r, g, b, a), (0, y), (self.rect.width, y))
        
        # Enhanced border with glow effect when active
        if self.is_active:
            # Outer glow
            glow_surface = pygame.Surface((self.rect.width + 6, self.rect.height + 6), pygame.SRCALPHA)
            pygame.draw.rect(glow_surface, FIFA_GLOW_COLOR, (0, 0, self.rect.width + 6, self.rect.height + 6), border_radius=12)
            surface.blit(glow_surface, (self.rect.x - 3, self.rect.y - 3))
            
            border_color = FIFA_ACCENT_COLOR
        else:
            border_color = FIFA_BORDER_COLOR
        
        pygame.draw.rect(textbox_surface, border_color, (0, 0, self.rect.width, self.rect.height), 2, border_radius=10)
        
        # Add subtle highlight
        highlight_surface = pygame.Surface((self.rect.width, self.rect.height // 4), pygame.SRCALPHA)
        pygame.draw.rect(highlight_surface, (255, 255, 255, 30), (0, 0, self.rect.width, self.rect.height // 4), border_radius=10)
        textbox_surface.blit(highlight_surface, (0, 0))
        
        # Draw text or placeholder with enhanced styling
        if self.text:
            text_surf = self.font.render(self.text, True, self.text_color)
        else:
            text_surf = self.font.render(self.placeholder, True, self.placeholder_color)
        
        # Add blinking cursor if active with smooth animation
        if self.is_active:
            self.cursor_blink += 1
            if self.cursor_blink < 30:  # Blink every 30 frames
                # Create animated cursor
                cursor_alpha = int(200 + 55 * abs(math.sin(pygame.time.get_ticks() * 0.01)))
                cursor_surf = pygame.Surface((3, self.rect.height - 20), pygame.SRCALPHA)
                pygame.draw.rect(cursor_surf, (*FIFA_ACCENT_COLOR, cursor_alpha), (0, 0, 3, self.rect.height - 20))
                
                # Combine text and cursor
                combined_surf = pygame.Surface((text_surf.get_width() + 10, text_surf.get_height()), pygame.SRCALPHA)
                combined_surf.blit(text_surf, (0, 0))
                combined_surf.blit(cursor_surf, (text_surf.get_width() + 5, 10))
                text_surf = combined_surf
            if self.cursor_blink >= 60:
                self.cursor_blink = 0
        
        # Position text with shadow for better readability
        # Text shadow
        shadow_surf = self.font.render(self.text if self.text else self.placeholder, True, (0, 0, 0, 80))
        shadow_rect = text_surf.get_rect(midleft=(17, self.rect.height // 2 + 1))
        textbox_surface.blit(shadow_surf, shadow_rect)
        
        # Main text
        text_rect = text_surf.get_rect(midleft=(15, self.rect.height // 2))
        textbox_surface.blit(text_surf, text_rect)
        
        surface.blit(textbox_surface, self.rect.topleft)
    
    def draw_classic_style(self, surface):
        pygame.draw.rect(surface, self.color, self.rect, border_radius=5)
        text_surf = self.font.render(self.text, True, (0, 0, 0))
        surface.blit(text_surf, (self.rect.x + 10, self.rect.y + 5))

class Player(pygame.sprite.Sprite):
    def __init__(self, pos, team_color, role, team_id, max_speed, acceleration, difficulty, is_user=False):
        super().__init__()
        self.team_color = team_color
        self.role = role
        self.team_id = team_id
        self.max_speed = max_speed
        self.acceleration = acceleration
        self.pos = pygame.math.Vector2(pos)
        self.vel = pygame.math.Vector2(0, 0)
        self.start_pos = pygame.math.Vector2(pos)
        self.is_user = is_user
        self.stamina_max = 100
        self.stamina = self.stamina_max
        
        # Enhanced player properties
        self.player_type = self._assign_player_type()
        self.jersey_number = random.randint(1, 99)
        self.skin_tone = random.choice([(255, 218, 185), (255, 205, 148), (255, 198, 140), (255, 173, 96)])
        self.animation_frame = 0
        self.animation_timer = 0
        self.is_running = False
        self.direction_facing = 1  # 1 for right, -1 for left
        
        # Celebration system
        self.is_celebrating = False
        self.celebration_timer = 0
        self.celebration_duration = 2000  # 2 seconds
        self.celebration_type = "jump"
        
        # Create player image with enhanced details
        self.image = create_player_image(self.team_color, self.is_user, self.player_type, self.jersey_number, self.skin_tone)
        self.rect = self.image.get_rect(center=pos)
        
        # Enhanced movement and physics
        self.is_sliding = False
        self.slide_duration = 350
        self.slide_cooldown = 1500
        self.slide_end_time = 0
        self.slide_cooldown_end_time = 0
        self.is_diving = False
        self.dive_end_time = 0
        self.dive_duration = 400
        
        # Enhanced visual effects
        self.trail_particles = []
        self.max_trail_particles = 8
        self.effect_timer = 0
        
        # Set AI movement control
        if not self.is_user:
            self.ai_target_pos = None
            self.ai_update_timer = 0
            self.allow_ai_movement = True  # AI players can move automatically
            if difficulty == "Easy":
                self.ai_reaction_time = 30
                self.ai_targeting_error = 40
                self.ai_kick_chance = 0.008
            elif difficulty == "Medium":
                self.ai_reaction_time = 15
                self.ai_targeting_error = 20
                self.ai_kick_chance = 0.025
            else:
                self.ai_reaction_time = 5
                self.ai_targeting_error = 5
                self.ai_kick_chance = 0.045
        else:
            self.allow_ai_movement = False  # User players don't move automatically
    
    def _assign_player_type(self):
        """Assign a player type based on role for visual variety"""
        if self.role == "ATTACKER":
            return random.choice(["striker", "winger", "forward"])
        elif self.role == "DEFENDER":
            return random.choice(["center_back", "full_back", "defender"])
        else:
            return "player"
    
    def update_animation(self):
        """Update player animation based on movement"""
        self.animation_timer += 1
        
        # Update running animation
        if self.vel.length() > 2:
            self.is_running = True
            if self.animation_timer % 8 == 0:  # Animation speed
                self.animation_frame = (self.animation_frame + 1) % 4
        else:
            self.is_running = False
            self.animation_frame = 0
        
        # Update direction facing
        if self.vel.x > 1:
            self.direction_facing = 1
        elif self.vel.x < -1:
            self.direction_facing = -1
        
        # Update trail particles
        if self.vel.length() > 3:
            self._add_trail_particle()
        
        self._update_trail_particles()
    
    def _add_trail_particle(self):
        """Add trail particle when player is moving fast"""
        if len(self.trail_particles) < self.max_trail_particles:
            particle = {
                'pos': self.pos.copy(),
                'life': 20,
                'max_life': 20,
                'color': self.team_color
            }
            self.trail_particles.append(particle)
    
    def _update_trail_particles(self):
        """Update trail particles"""
        for particle in self.trail_particles[:]:
            particle['life'] -= 1
            if particle['life'] <= 0:
                self.trail_particles.remove(particle)
    
    def draw_trail_effects(self, surface):
        """Draw enhanced trail effects for the player"""
        for particle in self.trail_particles:
            alpha = int((particle['life'] / particle['max_life']) * 255)
            size = 3 * (particle['life'] / particle['max_life'])
            
            # Enhanced particle colors with team color
            base_color = particle['color']
            if self.is_user:
                # User player gets very subtle transparent trail
                color = (255, 255, 255, alpha // 8)  # Extremely transparent white
            else:
                color = (*base_color, alpha)
            
            # Create particle with glow effect
            particle_surf = pygame.Surface((size * 4, size * 4), pygame.SRCALPHA)
            
            # Outer glow
            for glow in range(3):
                glow_alpha = alpha // (glow + 1)
                glow_color = (*color[:3], glow_alpha)
                pygame.draw.circle(particle_surf, glow_color, (size * 2, size * 2), size + glow)
            
            # Main particle
            pygame.draw.circle(particle_surf, color, (size * 2, size * 2), size)
            
            # Inner highlight
            if self.is_user:
                highlight_color = (255, 255, 255, alpha // 12)  # Extremely subtle for user
            else:
                highlight_color = (255, 255, 255, alpha // 2)
            pygame.draw.circle(particle_surf, highlight_color, (size * 2, size * 2), size // 2)
            
            surface.blit(particle_surf, (particle['pos'].x - size * 2, particle['pos'].y - size * 2))
    
    def set_control(self, is_user):
        self.is_user = is_user
        self.image = create_player_image(self.team_color, self.is_user, self.player_type, self.jersey_number, self.skin_tone)
        # Update AI movement control based on user control
        if self.is_user:
            self.allow_ai_movement = False  # User-controlled players don't move automatically
        else:
            self.allow_ai_movement = True   # AI-controlled players can move automatically
    def update(self, ball=None, opponent_goal=None, own_goal=None, game_sounds=None, game_settings=None):
        if self.role == "KEEPER":
            self.keeper_update()
            return
        
        # Update celebrations
        self.update_celebration()
        
        # Don't update movement if celebrating
        if self.is_celebrating:
            return
        
        # Update animations and effects
        self.update_animation()
        
        now = pygame.time.get_ticks()
        acc = pygame.math.Vector2(0, 0)
        
        if self.is_sliding:
            if now > self.slide_end_time:
                self.is_sliding = False
                self.vel *= 0.1
        else:
            if self.is_user: 
                acc = self.user_control()
            else: 
                # Only allow AI movement for non-user players (teammates and opponents)
                # This prevents the user player from moving automatically when not controlled
                if hasattr(self, 'allow_ai_movement') and self.allow_ai_movement:
                    acc = self.ai_control(ball, opponent_goal, own_goal, game_sounds, game_settings)
                else:
                    # Stop movement for user players when not controlled
                    self.vel *= 0.8  # Apply damping to stop movement
                    acc = pygame.math.Vector2(0, 0)
        
        self.vel += acc
        self.vel *= PLAYER_DAMPING
        
        current_max_speed = self.max_speed
        if self.is_user:
            keys = pygame.key.get_pressed()
            is_sprinting = keys[pygame.K_LSHIFT] and self.stamina > 0
            if is_sprinting:
                current_max_speed *= 1.5
                self.stamina -= 0.8
            else:
                if self.stamina < self.stamina_max:
                    self.stamina += 0.3
            self.stamina = max(0, min(self.stamina, self.stamina_max))
        
        if self.vel.length() > current_max_speed:
            self.vel.scale_to_length(current_max_speed)
        
        if self.vel.length() < 0.1:
            self.vel = pygame.math.Vector2(0, 0)
        
        self.pos += self.vel
        self.rect.center = self.pos
        
        # Enhanced boundary checking with smoother collision
        field_margin = 50
        if self.rect.left < field_margin:
            self.rect.left = field_margin
            self.vel.x = max(0, self.vel.x)  # Bounce off left wall
        if self.rect.right > SCREEN_WIDTH - field_margin:
            self.rect.right = SCREEN_WIDTH - field_margin
            self.vel.x = min(0, self.vel.x)  # Bounce off right wall
        if self.rect.top < field_margin:
            self.rect.top = field_margin
            self.vel.y = max(0, self.vel.y)  # Bounce off top wall
        if self.rect.bottom > SCREEN_HEIGHT - field_margin:
            self.rect.bottom = SCREEN_HEIGHT - field_margin
            self.vel.y = min(0, self.vel.y)  # Bounce off bottom wall
        
        self.pos.x, self.pos.y = self.rect.centerx, self.rect.centery
    def user_control(self):
        acc = pygame.math.Vector2(0, 0); keys = pygame.key.get_pressed()
        if keys[pygame.K_d]: self.slide_tackle(); return acc
        if keys[pygame.K_LEFT]: acc.x = -self.acceleration
        if keys[pygame.K_RIGHT]: acc.x = self.acceleration
        if keys[pygame.K_UP]: acc.y = -self.acceleration
        if keys[pygame.K_DOWN]: acc.y = self.acceleration
        if acc.length() > 0: acc.scale_to_length(self.acceleration)
        return acc
    def slide_tackle(self):
        now = pygame.time.get_ticks()
        if not self.is_sliding and now > self.slide_cooldown_end_time:
            self.is_sliding = True; self.slide_end_time = now + self.slide_duration; self.slide_cooldown_end_time = now + self.slide_cooldown + self.slide_duration
            if self.vel.length() > 1.5: self.vel.scale_to_length(self.max_speed * 2.5)
            else: self.vel = pygame.math.Vector2((1 if self.team_id == 1 else -1) * self.max_speed * 2, 0)
    def ai_control(self, ball, opponent_goal, own_goal, game_sounds, game_settings):
        acc = pygame.math.Vector2(0, 0); self.ai_update_timer += 1
        
        # Enhanced shooting logic for attackers
        if ball.owner == self and self.role == "ATTACKER":
            # Calculate distance to goal
            dist_to_goal = self.pos.distance_to(pygame.math.Vector2(opponent_goal.center))
            
            # Much more aggressive shooting based on difficulty and position
            shoot_chance = self.ai_kick_chance
            if game_settings["difficulty"] == "Hard":
                shoot_chance *= 4.0  # Even more aggressive on hard
            elif game_settings["difficulty"] == "Medium":
                shoot_chance *= 2.5  # More aggressive on medium
            else:
                shoot_chance *= 1.7  # Slightly more aggressive on easy
            
            # Increase shooting chance when closer to goal
            if dist_to_goal < 200:
                shoot_chance *= 4.0  # Much more likely to shoot when close
            elif dist_to_goal < 300:
                shoot_chance *= 2.5  # More likely to shoot when in range
            
            # Rush to goal from farther away
            if dist_to_goal < 140:
                direction_to_goal = pygame.math.Vector2(opponent_goal.center) - self.pos
                acc = direction_to_goal.normalize() * self.acceleration * 1.7  # Rush harder
                return acc
            
            # Shoot if conditions are met
            if random.random() < shoot_chance:
                direction_to_goal = pygame.math.Vector2(opponent_goal.center) - self.pos
                
                # Enhanced kick strength based on distance and difficulty
                base_strength = KICK_STRENGTH_DEFAULT
                if dist_to_goal < 120:
                    base_strength = KICK_STRENGTH_MAX  # Full power when close
                elif dist_to_goal < 220:
                    base_strength = KICK_STRENGTH_MAX * 0.95  # High power when in range
                
                # Add some randomness but keep it strong
                kick_strength = random.uniform(base_strength * 0.9, base_strength)
                
                # Add slight angle variation for more realistic shots
                angle_variation = random.uniform(-0.07, 0.07)  # Less angle variation
                direction_to_goal = direction_to_goal.rotate(angle_variation * 180 / math.pi)
                
                ball.kick(direction_to_goal, kick_strength, self.team_id, is_shot=True)
                if game_settings['sfx_on'] and game_sounds['kick']: game_sounds['kick'].play()
                return acc
        
        # Enhanced movement logic
        if self.ai_update_timer >= max(3, self.ai_reaction_time - 7) or self.ai_target_pos is None:
            self.ai_update_timer = 0; ideal_target = None
            our_team_has_ball = ball.owner is not None and ball.owner.team_id == self.team_id
            dist_to_ball = self.pos.distance_to(ball.pos)
            
            if self.role == "DEFENDER":
                defensive_pos = own_goal.center + (ball.pos - own_goal.center).normalize() * 150
                ideal_target = (defensive_pos * 0.7) + (self.start_pos * 0.3)
                if dist_to_ball > SCREEN_WIDTH / 2.5: ideal_target = self.start_pos
            
            elif self.role == "ATTACKER":
                if our_team_has_ball:
                    # Aggressive attacking positioning
                    ball_carrier_pos = ball.owner.pos
                    direction_to_goal = pygame.math.Vector2(opponent_goal.center) - ball_carrier_pos
                    if dist_to_ball < 120:
                        ideal_target = ball_carrier_pos + direction_to_goal.normalize() * 60
                    else:
                        ideal_target = ball_carrier_pos + direction_to_goal.normalize() * 110
                    lateral_offset = random.uniform(-30, 30)
                    ideal_target.y += lateral_offset
                else:
                    # Aggressive ball pursuit for attackers
                    ideal_target = ball.pos
                    if ball.vel.length() > 2:
                        ball_prediction = ball.pos + ball.vel * 18  # More prediction
                        ideal_target = (ideal_target * 0.5) + (ball_prediction * 0.5)
                    if ball.pos.x > SCREEN_WIDTH // 2:
                        ideal_target = ball.pos
                        direction_to_goal = pygame.math.Vector2(opponent_goal.center) - ball.pos
                        ideal_target += direction_to_goal.normalize() * 40
            if ideal_target:
                # Reduced targeting error for more precise movement
                error_multiplier = 0.3 if self.role == "ATTACKER" else 1.0
                error_x = random.uniform(-self.ai_targeting_error * error_multiplier, self.ai_targeting_error * error_multiplier)
                error_y = random.uniform(-self.ai_targeting_error * error_multiplier, self.ai_targeting_error * error_multiplier)
                self.ai_target_pos = ideal_target + pygame.math.Vector2(error_x, error_y)
        if self.ai_target_pos:
            direction = self.ai_target_pos - self.pos
            if direction.length() > 12:  # More responsive
                acc_multiplier = 1.35 if self.role == "ATTACKER" else 1.0
                acc = direction.normalize() * self.acceleration * acc_multiplier
                if self.role == "ATTACKER":
                    dist_to_goal = self.pos.distance_to(pygame.math.Vector2(opponent_goal.center))
                    if dist_to_goal < 220:
                        acc *= 1.4  # Move even faster when in scoring range
        return acc
    def reset(self):
        self.pos = self.start_pos.copy(); self.vel = pygame.math.Vector2(0, 0)
        self.rect.center = self.pos; self.stamina = self.stamina_max; self.is_sliding = False; self.is_diving = False
    def keeper_update(self, player_controlled=False):
        if self.is_diving and pygame.time.get_ticks() > self.dive_end_time:
            self.is_diving = False; self.vel.x = 0
        if player_controlled and not self.is_diving:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT]: self.dive('left')
            elif keys[pygame.K_RIGHT]: self.dive('right')
        self.pos += self.vel; self.rect.center = self.pos
        self.rect.centerx = max(self.start_pos.x - 70, min(self.start_pos.x + 70, self.rect.centerx))
        self.pos.x = self.rect.centerx
    def dive(self, direction):
        if not self.is_diving:
            self.is_diving = True; self.dive_end_time = pygame.time.get_ticks() + self.dive_duration
            self.vel.x = -self.max_speed * 1.5 if direction == 'left' else self.max_speed * 1.5
    def ai_dive(self, ball_target_x):
        if not self.is_diving:
            if ball_target_x < self.pos.x - 10: self.dive('left')
            elif ball_target_x > self.pos.x + 10: self.dive('right')

    def start_celebration(self):
        """Start celebration animation when player scores"""
        self.is_celebrating = True
        self.celebration_timer = pygame.time.get_ticks()
        self.celebration_type = random.choice(["jump", "spin", "wave", "dance"])
    
    def update_celebration(self):
        """Update celebration animation"""
        if self.is_celebrating:
            elapsed = pygame.time.get_ticks() - self.celebration_timer
            if elapsed > self.celebration_duration:
                self.is_celebrating = False
                return
            
            # Celebration effects
            if self.celebration_type == "jump":
                # Make player bounce up and down
                bounce_height = 5 * math.sin(elapsed * 0.01)
                self.rect.y = self.start_pos.y + bounce_height
            elif self.celebration_type == "spin":
                # Rotate the player image
                rotation_angle = (elapsed * 0.5) % 360
                self.image = pygame.transform.rotate(create_player_image(self.team_color, self.is_user, self.player_type, self.jersey_number, self.skin_tone), rotation_angle)
            elif self.celebration_type == "wave":
                # Wave arms animation
                wave_offset = 3 * math.sin(elapsed * 0.02)
                self.rect.x = self.start_pos.x + wave_offset
            elif self.celebration_type == "dance":
                # Dance animation - move in a small circle
                dance_radius = 8
                dance_angle = elapsed * 0.005
                self.rect.x = self.start_pos.x + dance_radius * math.cos(dance_angle)
                self.rect.y = self.start_pos.y + dance_radius * math.sin(dance_angle)

class Ball(pygame.sprite.Sprite):
    def __init__(self, pos, game):
        super().__init__(); self.image = create_ball_image(); self.rect = self.image.get_rect(center=pos)
        self.pos = pygame.math.Vector2(pos); self.vel = pygame.math.Vector2(0, 0)
        self.owner = None; self.game = game
    def update(self, goal_a_rect=None, goal_b_rect=None):
        if self.owner:
            dribble_direction = self.owner.vel.normalize() if self.owner.vel.length() > 0.5 else pygame.math.Vector2(1 if self.owner.team_id == 1 else -1, 0)
            target_pos = self.owner.pos + dribble_direction * 25
            self.pos.move_towards_ip(target_pos, self.owner.max_speed * 1.1)
            self.vel = self.owner.vel.copy()
        else:
            self.vel *= BALL_DAMPING; self.pos += self.vel
            if self.vel.length() < 0.1: self.vel = pygame.math.Vector2(0, 0)
        if goal_a_rect:
            goal_y_top = goal_a_rect.top; goal_y_bottom = goal_a_rect.bottom
            # Only bounce the ball if it's not going into a goal
            if self.pos.x <= 0 and not (goal_y_top < self.pos.y < goal_y_bottom): 
                self.vel.x *= -0.8; self.pos.x = 1
            if self.pos.x >= SCREEN_WIDTH and not (goal_y_top < self.pos.y < goal_y_bottom): 
                self.vel.x *= -0.8; self.pos.x = SCREEN_WIDTH - 1
            if self.pos.y <= 50 or self.pos.y >= SCREEN_HEIGHT - 50: 
                self.vel.y *= -0.8; self.pos.y = max(51, min(SCREEN_HEIGHT - 51, self.pos.y))
        self.rect.center = self.pos
    def kick(self, direction, strength, team_id=None, is_shot=False):
        self.owner = None
        if direction.length() > 0: self.vel = direction.normalize() * strength
        if is_shot and team_id is not None:
            if team_id == 0: self.game.stats['ai_shots'] += 1
            else: self.game.stats['player_shots'] += 1
    def reset(self):
        self.pos = pygame.math.Vector2(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.vel = pygame.math.Vector2(0, 0); self.owner = None

class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("2D Football Champions")
        self.clock = pygame.time.Clock()
        self.game_state = "LOGO_PRESENTATION"  # Start with logo animation
        self.settings = {"player_name": "Player1", "match_time": 1, "music_on": True, "sfx_on": True, "difficulty": "Medium"}
        self.stats = {'player_shots': 0, 'ai_shots': 0, 'player_possession': 0, 'ai_possession': 0}
        self.possession_info = {'team': None, 'start_time': 0}
        # Initialize pause tracking variables
        self.total_paused_duration = 0
        self.pause_start_time = None
        # Initialize music_available before using it
        self.music_available = False
        
        # Initialize ground settings
        self.ground_styles = ["Classic", "Night", "Rainy", "Retro"]
        self.ground_index = 0
        self.time_limits = [1, 2, 3, 5, 10]
        self.time_limit_index = 0
        
        # Goal verification system
        self.pending_goal_verification = False
        self.pending_goal_info = None
        self.goal_verification_question = None
        self.goal_verification_options = []
        self.goal_verification_correct_answer = None
        self.goal_verification_selected_answer = None
        self.goal_verification_timeout = 0
        self.goal_verification_duration = 10000  # 10 seconds to answer
        
        # Goal animation system
        self.goal_animation_active = False
        self.goal_animation_start_time = 0
        self.goal_animation_duration = 3000  # 3 seconds
        self.goal_animation_player = None
        
        # Toss system
        self.toss_result = None
        self.player_choice = None
        self.player_won_toss = False
        self.player_chose_side = None
        
        # Load resources in proper order
        self.load_fonts()
        self.load_media()
        self.load_quiz_questions()
        self.leaderboard = self.load_leaderboard()
        
        # Start music only after everything is loaded
        if self.settings["music_on"] and self.music_available:
            pygame.mixer.music.play(-1)
        
        self.next_player_to_control = None
        self.settings["logos"] = None  # Will store {'user': idx, 'ai': [idx, idx, idx]}

    def load_fonts(self):
        try:
            self.main_font_small = pygame.font.Font(FONT_FILE, 28)
            self.main_font_medium = pygame.font.Font(FONT_FILE, 48)
            self.main_font_large = pygame.font.Font(FONT_FILE, 72)
            self.main_font_huge = pygame.font.Font(FONT_FILE, 120)
        except pygame.error:
            print(f"Warning: Font '{FONT_FILE}' not found. Using default font.")
            self.main_font_small = pygame.font.SysFont("Verdana", 22)
            self.main_font_medium = pygame.font.SysFont("Verdana", 40)
            self.main_font_large = pygame.font.SysFont("Verdana", 60)
            self.main_font_huge = pygame.font.SysFont("Verdana", 80)
    
    def load_media(self):
        self.sounds = {'kick': None, 'goal': None, 'whistle': None, 'commentary_goal_user': None, 'messi_goal': None, 'ronaldo_goal': None}
        # Load background music
        try:
            pygame.mixer.music.load("vibe-intro-335240.mp3")
            self.music_available = True
        except pygame.error:
            print("Warning: Background music not found.")
            self.settings["music_on"] = False
            self.music_available = False
        # Load sound effects
        try:
            self.sounds['kick'] = pygame.mixer.Sound("kick-greg-232043.mp3")
        except pygame.error:
            print("Warning: kick sound not found.")
        try:
            self.sounds['goal'] = pygame.mixer.Sound("crowd-screaming-6850.mp3")
        except pygame.error:
            print("Warning: goal sound not found.")
        try:
            self.sounds['whistle'] = pygame.mixer.Sound("whistle-84607.mp3")
        except pygame.error:
            print("Warning: whistle sound not found.")
        try:
            self.sounds['commentary_goal_user'] = pygame.mixer.Sound("ronaldo_gooaallll.mp3")
        except pygame.error:
            print("Warning: user goal commentary sound not found.")
        try:
            self.sounds['messi_goal'] = pygame.mixer.Sound("messi_vs_madrid_ucl.mp3")
        except pygame.error:
            print("Warning: Messi goal sound not found.")
        try:
            self.sounds['ronaldo_goal'] = pygame.mixer.Sound("ronaldo_gooaallll.mp3")
        except pygame.error:
            print("Warning: Ronaldo goal sound not found.")
        
        # UI sound effects
        try:
            self.sounds['button_click'] = pygame.mixer.Sound("button-202966.mp3")
            self.sounds['button_click'].set_volume(0.7)
        except Exception as e:
            print("Button click sound could not be loaded:", e)
            self.sounds['button_click'] = None

    def load_quiz_questions(self):
        self.quiz_questions = [
            {"q": "How many players on a standard football team on the field?", "a": "11"},
            {"q": "What country won the first ever World Cup in 1930?", "a": "uruguay"},
            {"q": "Which planet is known as the Red Planet?", "a": "mars"},
            {"q": "What is the capital of France?", "a": "paris"},
            {"q": "How many sides does a hexagon have?", "a": "6"},
            {"q": "What is the largest ocean on Earth?", "a": "pacific"},
            {"q": "Who wrote 'Romeo and Juliet'?", "a": "shakespeare"},
            {"q": "What is the chemical symbol for gold?", "a": "au"},
            {"q": "In what year did the Titanic sink?", "a": "1912"},
            {"q": "What is the main ingredient in guacamole?", "a": "avocado"}
        ]
        random.shuffle(self.quiz_questions)

    def create_player(self, pos, color, role, team_id, is_user=False):
        max_speed = PLAYER_MAX_SPEED_BASE
        acceleration = PLAYER_ACCELERATION_BASE
        
        if not is_user:
            if self.settings["difficulty"] == "Easy":
                max_speed *= 0.75
                acceleration *= 0.80
            elif self.settings["difficulty"] == "Medium":
                max_speed *= 0.90
                acceleration *= 0.90
            elif self.settings["difficulty"] == "Hard":
                max_speed *= 1.05
                acceleration *= 1.0
        
        player = Player(pos, color, role, team_id, max_speed, acceleration, self.settings["difficulty"], is_user)
        
        # Only add to sprite groups if they exist (for penalty shootout)
        if hasattr(self, 'all_sprites'):
            self.all_sprites.add(player)
        if hasattr(self, 'players'):
            self.players.add(player)
        
        return player

    def setup_pause_menu(self):
        """Setup the comprehensive pause menu with all settings"""
        self.pause_menu_state = "main"  # Track current pause menu state
        self.pause_buttons = []
        # Create all pause menu buttons
        self.create_pause_menu_buttons()
        # Remove player name input for settings (no name box)

    def create_pause_menu_buttons(self):
        """Create all pause menu buttons with organized categories"""
        self.pause_buttons = []
        menu_start_y = 350
        button_width = 280
        button_height = 55
        gap = button_height + 20
        # Main pause menu options
        self.pause_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, menu_start_y, button_width, button_height, "RESUME GAME", self.main_font_small, on_click=self.resume_game, style="fifa", game=self))
        # Game Settings Section
        self.pause_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, menu_start_y + gap, button_width, button_height, "GAME SETTINGS", self.main_font_small, on_click=self.open_game_settings, style="fifa", game=self))
        # Audio Settings Section
        self.pause_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, menu_start_y + 2 * gap, button_width, button_height, "AUDIO SETTINGS", self.main_font_small, on_click=self.open_audio_settings, style="fifa", game=self))
        # How to Play
        self.pause_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, menu_start_y + 3 * gap, button_width, button_height, "HOW TO PLAY", self.main_font_small, on_click=self.go_to_controls, style="fifa", game=self))
        # Quit Game
        self.pause_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, menu_start_y + 4 * gap, button_width, button_height, "QUIT GAME", self.main_font_small, on_click=sys.exit, style="fifa", game=self))

    def open_game_settings(self):
        """Open game settings submenu"""
        self.pause_menu_state = "game"
        self.game_settings_buttons = []
        
        button_width = 280
        button_height = 55
        gap = button_height + 20
        start_y = 350
        
        # Difficulty settings
        self.game_settings_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, start_y, button_width, button_height, "DIFFICULTY: " + self.settings['difficulty'], self.main_font_medium, on_click=self.cycle_difficulty, style="fifa", game=self))
        
        # Time limit setting
        self.game_settings_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, start_y + gap, button_width, button_height, f"MATCH TIME: {self.settings['match_time']} MIN", self.main_font_medium, on_click=self.cycle_time_limit, style="fifa", game=self))
        
        # Back to menu
        self.game_settings_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, start_y + 3 * gap, button_width, button_height, "BACK TO MENU", self.main_font_medium, on_click=self.back_to_pause_menu, style="fifa", game=self))

    def open_audio_settings(self):
        """Open audio settings submenu"""
        self.pause_menu_state = "audio"
        self.audio_settings_buttons = []
        
        button_width = 280
        button_height = 55
        gap = button_height + 20
        start_y = 350
        
        # Music setting
        music_text = f"MUSIC: {'ON' if self.settings['music_on'] else 'OFF'}"
        self.audio_settings_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, start_y, button_width, button_height, music_text, self.main_font_medium, on_click=self.toggle_music, style="fifa", game=self))
        
        # Sound effects setting
        sfx_text = f"SFX: {'ON' if self.settings['sfx_on'] else 'OFF'}"
        self.audio_settings_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, start_y + gap, button_width, button_height, sfx_text, self.main_font_medium, on_click=self.toggle_sfx, style="fifa", game=self))
        
        # Back to menu
        self.audio_settings_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, start_y + 3 * gap, button_width, button_height, "BACK TO MENU", self.main_font_medium, on_click=self.back_to_pause_menu, style="fifa", game=self))

    def open_visual_settings(self):
        """Open visual settings submenu"""
        self.pause_menu_state = "visual"
        self.visual_settings_buttons = []
        
        button_width = 280
        button_height = 55
        gap = button_height + 20
        start_y = 350
        
        # Ground/pitch setting
        ground_text = f"PITCH: {self.settings.get('ground', 'Classic').upper()}"
        self.visual_settings_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, start_y, button_width, button_height, ground_text, self.main_font_medium, on_click=self.cycle_ground, style="fifa", game=self))
        
        # Back to menu
        self.visual_settings_buttons.append(Button(SCREEN_WIDTH//2 - button_width//2, start_y + 2 * gap, button_width, button_height, "BACK TO MENU", self.main_font_medium, on_click=self.back_to_pause_menu, style="fifa", game=self))

    def back_to_pause_menu(self):
        """Return to main pause menu"""
        self.pause_menu_state = "main"

    def resume_game(self):
        """Resume the game from pause menu"""
        if self.pause_start_time is not None:
            paused_duration = pygame.time.get_ticks() - self.pause_start_time
            self.total_paused_duration += paused_duration
            self.match_start_time += paused_duration
            self.pause_start_time = None
        if self.settings["music_on"] and self.music_available:
            pygame.mixer.music.unpause()
        self.game_state = "PLAYING"

    def cycle_difficulty(self):
        """Cycle through difficulty levels"""
        difficulties = ["Easy", "Medium", "Hard"]
        current_index = difficulties.index(self.settings['difficulty'])
        next_index = (current_index + 1) % len(difficulties)
        self.settings['difficulty'] = difficulties[next_index]
        # Update button text
        for btn in self.game_settings_buttons:
            if "DIFFICULTY:" in btn.text:
                btn.text = "DIFFICULTY: " + self.settings['difficulty']
                break

    def cycle_time_limit(self):
        """Cycle through time limits"""
        self.time_limits = [1, 2, 3, 5, 10]
        self.time_limit_index = (self.time_limit_index + 1) % len(self.time_limits)
        self.settings["match_time"] = self.time_limits[self.time_limit_index]
        # Update button text
        for btn in self.game_settings_buttons:
            if "MATCH TIME:" in btn.text:
                btn.text = f"MATCH TIME: {self.settings['match_time']} MIN"
                break

    def cycle_ground(self):
        """Cycle through ground styles"""
        self.ground_styles = ["Classic", "Night", "Rainy", "Retro"]
        self.ground_index = (self.ground_index + 1) % len(self.ground_styles)
        self.settings["ground"] = self.ground_styles[self.ground_index]
        # Update button text
        for btn in self.visual_settings_buttons:
            if "PITCH:" in btn.text:
                btn.text = f"PITCH: {self.settings['ground'].upper()}"
                break
    
    def set_difficulty(self, level):
        self.settings['difficulty'] = level
        print(f"Difficulty set to: {self.settings['difficulty']}")

    def toggle_music(self):
        self.settings['music_on'] = not self.settings['music_on']
        # Update button text in audio settings
        if hasattr(self, 'audio_settings_buttons'):
            for btn in self.audio_settings_buttons:
                if "MUSIC:" in btn.text:
                    btn.text = f"MUSIC: {'ON' if self.settings['music_on'] else 'OFF'}"
                    break
        if self.settings['music_on'] and self.music_available:
            pygame.mixer.music.play(-1)
        else:
            pygame.mixer.music.stop()

    def toggle_sfx(self):
        self.settings['sfx_on'] = not self.settings['sfx_on']
        # Update button text in audio settings
        if hasattr(self, 'audio_settings_buttons'):
            for btn in self.audio_settings_buttons:
                if "SFX:" in btn.text:
                    btn.text = f"SFX: {'ON' if self.settings['sfx_on'] else 'OFF'}"
                    break
    

    
    def go_to_controls(self): self.game_state = "CONTROLS"
    def go_to_leaderboard(self): self.game_state = "LEADERBOARD"

    def back_to_game_from_controls(self):
        """Return to game from controls screen"""
        self.game_state = "PLAYING"
    
    def back_to_game_from_leaderboard(self):
        """Return to game from leaderboard screen"""
        self.game_state = "PLAYING"
    
    def start_new_game(self):
        """Start a new game"""
        self.game_state = "PRE_GAME_TRANSITION"



    def draw_pause_menu(self):
        """Draw the pause menu based on current state"""
        if self.pause_menu_state == "main":
            self.draw_pause_main_menu()
        elif self.pause_menu_state == "game":
            self.draw_game_settings_menu()
        elif self.pause_menu_state == "audio":
            self.draw_audio_settings_menu()
        elif self.pause_menu_state == "visual":
            self.draw_visual_settings_menu()

    def draw_pause_main_menu(self):
        """Draw the main pause menu"""
        # Draw pause title
        title_shadow = self.main_font_huge.render("GAME MENU", True, (0, 0, 0))
        self.screen.blit(title_shadow, title_shadow.get_rect(center=(SCREEN_WIDTH//2 + 2, 280 + 2)))
        
        title_surf = self.main_font_huge.render("GAME MENU", True, FIFA_ACCENT_COLOR)
        self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH//2, 280)))
        
        # Draw decorative separator line
        separator_length = 250
        separator_y = 320
        separator_alpha = int(150 + 105 * abs(math.sin(pygame.time.get_ticks() * 0.001)))
        separator_surf = pygame.Surface((separator_length, 3), pygame.SRCALPHA)
        pygame.draw.line(separator_surf, (*FIFA_ACCENT_COLOR, separator_alpha), (0, 1.5), (separator_length, 1.5), 3)
        self.screen.blit(separator_surf, (SCREEN_WIDTH//2 - separator_length//2, separator_y))
        
        # Draw pause menu buttons
        for btn in self.pause_buttons:
                btn.draw(self.screen)

    def draw_game_settings_menu(self):
        """Draw game settings submenu"""
        # Draw title
        title_shadow = self.main_font_large.render("GAME SETTINGS", True, (0, 0, 0))
        self.screen.blit(title_shadow, title_shadow.get_rect(center=(SCREEN_WIDTH//2 + 2, 280 + 2)))
        
        title_surf = self.main_font_large.render("GAME SETTINGS", True, FIFA_ACCENT_COLOR)
        self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH//2, 280)))
        
        # Draw buttons
        for btn in self.game_settings_buttons:
            btn.draw(self.screen)

    def draw_audio_settings_menu(self):
        """Draw audio settings submenu"""
        # Draw title
        title_shadow = self.main_font_large.render("AUDIO SETTINGS", True, (0, 0, 0))
        self.screen.blit(title_shadow, title_shadow.get_rect(center=(SCREEN_WIDTH//2 + 2, 280 + 2)))
        
        title_surf = self.main_font_large.render("AUDIO SETTINGS", True, FIFA_ACCENT_COLOR)
        self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH//2, 280)))
        
        # Draw buttons
        for btn in self.audio_settings_buttons:
            btn.draw(self.screen)

    def draw_visual_settings_menu(self):
        """Draw visual settings submenu"""
        # Draw title
        title_shadow = self.main_font_large.render("VISUAL SETTINGS", True, (0, 0, 0))
        self.screen.blit(title_shadow, title_shadow.get_rect(center=(SCREEN_WIDTH//2 + 2, 280 + 2)))
        
        title_surf = self.main_font_large.render("VISUAL SETTINGS", True, FIFA_ACCENT_COLOR)
        self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH//2, 280)))
        
        # Draw buttons
        for btn in self.visual_settings_buttons:
            btn.draw(self.screen)

    def draw_fifa_background(self):
        # Create enhanced gradient background
        for y in range(SCREEN_HEIGHT):
            ratio = y / SCREEN_HEIGHT
            r = int(FIFA_GRADIENT_TOP[0] * (1 - ratio) + FIFA_GRADIENT_BOTTOM[0] * ratio)
            g = int(FIFA_GRADIENT_TOP[1] * (1 - ratio) + FIFA_GRADIENT_BOTTOM[1] * ratio)
            b = int(FIFA_GRADIENT_TOP[2] * (1 - ratio) + FIFA_GRADIENT_BOTTOM[2] * ratio)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        
        # Add subtle animated grid pattern
        grid_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        time_offset = pygame.time.get_ticks() * 0.001
        for x in range(0, SCREEN_WIDTH, 60):
            for y in range(0, SCREEN_HEIGHT, 60):
                alpha = int(8 + 4 * abs(math.sin(time_offset + x * 0.01 + y * 0.01)))
                pygame.draw.circle(grid_surface, (255, 255, 255, alpha), (x, y), 1)
        self.screen.blit(grid_surface, (0, 0))

    def draw_player_name_section(self):
        # Enhanced player name panel with better styling - centered and moved up
        panel_rect = pygame.Rect(SCREEN_WIDTH//2 - 300, 200, 600, 100)  # Moved from 240 to 200
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        
        # Enhanced panel background with gradient
        for y in range(panel_rect.height):
            ratio = y / panel_rect.height
            r = int(FIFA_PANEL_BG[0] * (1 - ratio * 0.4))
            g = int(FIFA_PANEL_BG[1] * (1 - ratio * 0.4))
            b = int(FIFA_PANEL_BG[2] * (1 - ratio * 0.4))
            a = int(FIFA_PANEL_BG[3] * (1 - ratio * 0.3))
            pygame.draw.line(panel_surface, (r, g, b, a), (0, y), (panel_rect.width, y))
        
        # Enhanced border with glow
        pygame.draw.rect(panel_surface, FIFA_ACCENT_COLOR, (0, 0, panel_rect.width, panel_rect.height), 3, border_radius=15)
        
        # Enhanced highlight
        highlight_surface = pygame.Surface((panel_rect.width, panel_rect.height // 3), pygame.SRCALPHA)
        pygame.draw.rect(highlight_surface, (255, 255, 255, 40), (0, 0, panel_rect.width, panel_rect.height // 3), border_radius=15)
        panel_surface.blit(highlight_surface, (0, 0))
        
        self.screen.blit(panel_surface, panel_rect.topleft)
        
        # Enhanced label with shadow - moved up
        label_shadow = self.main_font_medium.render("PLAYER NAME", True, (0, 0, 0))
        self.screen.blit(label_shadow, label_shadow.get_rect(center=(SCREEN_WIDTH//2 + 2, 220 + 2)))  # Moved from 260 to 220
        
        label_surf = self.main_font_medium.render("PLAYER NAME", True, FIFA_ACCENT_COLOR)
        self.screen.blit(label_surf, label_surf.get_rect(center=(SCREEN_WIDTH//2, 220)))  # Moved from 260 to 220
        
        # Text box - moved up
        self.name_box.rect.y = 240  # Moved from 280 to 240
        self.name_box.draw(self.screen)
    
    def run_controls_screen(self):
        back_button = Button(SCREEN_WIDTH/2 - 100, SCREEN_HEIGHT - 80, 200, 50, "BACK TO GAME", self.main_font_medium, on_click=self.back_to_game_from_controls, style="fifa", game=self)
        controls_text = [
            ("Movement", "Arrow Keys"),
            ("Sprint", "Hold L-Shift"),
            ("Shoot", "Mouse Aim + Space"),
            ("Pass", "S Key"),
            ("Switch Player", "Tab"),
            ("Slide Tackle", "D Key"),
            ("Pause", "Escape")
        ]
        
        while self.game_state == "CONTROLS":
            for event in pygame.event.get():
                if event.type == pygame.QUIT: pygame.quit(); sys.exit()
                back_button.handle_event(event)
            
            # Draw FIFA-style background
            self.draw_fifa_background()
            
            # Draw title with emoji
            title_surf = self.main_font_huge.render("HOW TO PLAY", True, FIFA_TEXT_COLOR)
            self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH/2, 100)))
            
            # Draw subtitle
            subtitle_surf = self.main_font_medium.render("Master the Controls", True, FIFA_ACCENT_COLOR)
            self.screen.blit(subtitle_surf, subtitle_surf.get_rect(center=(SCREEN_WIDTH/2, 150)))
            
            # Draw controls with individual boxes
            y_pos = 200
            for i, (action, key) in enumerate(controls_text):
                # Create individual box for each control - full width
                box_rect = pygame.Rect(100, y_pos, SCREEN_WIDTH - 200, 40)
                pygame.draw.rect(self.screen, FIFA_SECONDARY_COLOR, box_rect, border_radius=10)
                
                # Action text with emoji
                action_surf = self.main_font_medium.render(action, True, FIFA_TEXT_COLOR)
                self.screen.blit(action_surf, (120, y_pos + 8))
                
                # Key text
                key_surf = self.main_font_medium.render(key, True, FIFA_ACCENT_COLOR)
                self.screen.blit(key_surf, (SCREEN_WIDTH - 300, y_pos + 8))
                
                y_pos += 50  # Increased gap between boxes
            
            back_button.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(FPS)
            
    def setup_field(self):
        self.settings["player_name"] = self.settings.get("player_name", "Player1")
        self.score = {"A": 0, "B": 0}
        self.match_start_time = pygame.time.get_ticks()
        self.last_goal_time = 0
        self.goal_flash_info = {'alpha': 0, 'color': (0,0,0)}
        self.stats = {'player_shots': 0, 'ai_shots': 0, 'player_possession': 0, 'ai_possession': 0}
        self.possession_info = {'team': None, 'start_time': pygame.time.get_ticks()}
        self.game_state = "KICK_OFF"
        
        # Create goal rectangles - make them wider and position them correctly
        self.goal_a_rect = pygame.Rect(0, SCREEN_HEIGHT // 2 - 80, 50, 160)
        self.goal_b_rect = pygame.Rect(SCREEN_WIDTH - 50, SCREEN_HEIGHT // 2 - 80, 50, 160)
        
        # Create goal post images
        self.goal_a_image = create_goal_post_image(20, 160, is_left_goal=True)
        self.goal_b_image = create_goal_post_image(20, 160, is_left_goal=False)
        
        self.all_sprites = pygame.sprite.Group()
        self.players = pygame.sprite.Group()
        self.ball = Ball((SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2), self)
        
        # Create players with improved graphics
        self.create_player((SCREEN_WIDTH*0.35, SCREEN_HEIGHT*0.5), TEAM_A_COLOR, "ATTACKER", 0)
        self.create_player((SCREEN_WIDTH*0.2, SCREEN_HEIGHT*0.3), TEAM_A_COLOR, "DEFENDER", 0)
        self.create_player((SCREEN_WIDTH*0.2, SCREEN_HEIGHT*0.7), TEAM_A_COLOR, "DEFENDER", 0)
        
        initial_user_player = self.create_player((SCREEN_WIDTH*0.65, SCREEN_HEIGHT*0.5), TEAM_B_COLOR, "ATTACKER", 1, is_user=True)
        self.create_player((SCREEN_WIDTH*0.8, SCREEN_HEIGHT*0.3), TEAM_B_COLOR, "DEFENDER", 1)
        self.create_player((SCREEN_WIDTH*0.8, SCREEN_HEIGHT*0.7), TEAM_B_COLOR, "DEFENDER", 1)
        
        self.user_player = initial_user_player
        self.all_sprites.add(self.ball)
        # Make SETTINGS button larger
        self.pause_button = Button(SCREEN_WIDTH - 110, SCREEN_HEIGHT - 70, 100, 50, "SETTINGS", self.main_font_small, on_click=self.open_pause_menu_from_button, game=self)
        # Move ground button to bottom left with same size as settings button
        self.ground_button_in_game = Button(10, SCREEN_HEIGHT - 70, 100, 50, f"{self.settings.get('ground', 'Classic').upper()}", self.main_font_small, on_click=self.cycle_ground_in_game, game=self)
        
        # Setup pause menu
        self.setup_pause_menu()

    def cycle_ground_in_game(self):
        # Pause the game and show ground selection modal
        self.game_state = "GROUND_SELECT_PAUSE"
        self.run_ground_select_menu()

    def run_ground_select_menu(self):
        running = True
        font = self.main_font_large
        resume_button = Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 100, 200, 60, "RESUME", self.main_font_medium)
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if resume_button.handle_event(event):
                    running = False
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # Cycle ground on click anywhere except resume button
                    if not resume_button.rect.collidepoint(event.pos):
                        self.ground_index = (self.ground_index + 1) % len(self.ground_styles)
                        new_ground = self.ground_styles[self.ground_index]
                        self.settings['ground'] = new_ground
                        self.ground_button_in_game.text = f"{self.settings.get('ground', 'Classic').upper()}"
                        if hasattr(self, 'ground_button'):
                            self.ground_button.text = f"GROUND: {self.settings.get('ground', 'Classic').upper()}"
            # Draw overlay
            self.draw_field()
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            # Draw ground selection info
            text = f"GROUND: {self.settings.get('ground', 'Classic').upper()}"
            text_surf = font.render(text, True, (255, 215, 0))
            self.screen.blit(text_surf, text_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))
            resume_button.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(FPS)
        # Resume game
        self.game_state = "PLAYING"

    def open_pause_menu_from_button(self):
        if self.game_state in ["PLAYING", "KICK_OFF"]:
            self.game_state = "PAUSED"
            self.pause_start_time = pygame.time.get_ticks()
            self.run_pause_menu()

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            
            # Handle goal verification input
            if self.game_state == "GOAL_VERIFICATION":
                self.handle_goal_verification_input(event)
                continue
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and self.ball.owner == self.user_player:
                    # Always kick towards enemy goal (for team B player, target goal A)
                    if self.user_player.team_id == 1:  # Team B (user)
                        target_goal = self.goal_a_rect.center
                    else:  # Team A (user)
                        target_goal = self.goal_b_rect.center
                    
                    direction = pygame.math.Vector2(target_goal) - self.user_player.pos
                    strength = min(KICK_STRENGTH_DEFAULT + direction.length() / 15, KICK_STRENGTH_MAX)
                    self.ball.kick(direction, strength, self.user_player.team_id, is_shot=True)
                    if self.settings['sfx_on'] and self.sounds['kick']: self.sounds['kick'].play()
                elif event.key == pygame.K_s and self.ball.owner == self.user_player: self.pass_ball()
                elif event.key == pygame.K_TAB: self.switch_player()
                elif event.key == pygame.K_ESCAPE: self.game_state = "PAUSED"; self.run_pause_menu()
            # Add mouse support for pause and ground buttons
            if self.game_state in ["PLAYING", "KICK_OFF"]:
                self.pause_button.handle_event(event)
                self.ground_button_in_game.handle_event(event)


    
    def update_game_state(self):
        if self.game_state == "GOAL_SCORED_PAUSE":
            if pygame.time.get_ticks() - self.last_goal_time > 2500:
                # Fade out/stop commentary when celebration ends
                if self.sounds.get('commentary_goal_user'):
                    self.sounds['commentary_goal_user'].fadeout(500)
                for p in self.players: p.reset()
                self.ball.reset(); self.game_state = "KICK_OFF"
        elif self.game_state in ["PLAYING", "KICK_OFF"]:
            self.update_secondary_indicator()
            for player in self.players: player.update(self.ball, self.goal_b_rect, self.goal_a_rect, self.sounds, self.settings)
            self.ball.update(self.goal_a_rect, self.goal_b_rect)
            self.check_collisions(); self.check_goal(); self.update_possession()
            if self.game_state == "KICK_OFF" and self.ball.owner is not None: self.game_state = "PLAYING"
        elif self.game_state == "GOAL_VERIFICATION":
            # Update goal verification timeout
            if pygame.time.get_ticks() > self.goal_verification_timeout:
                self.complete_goal_verification()
        elif self.game_state == "GOAL_DENIED":
            # Goal denied state is handled in draw_goal_denied_screen
            pass
        
        # Update goal animation
        self.update_goal_animation()
        self.check_timer()

    def run_penalty_shootout(self):
        self.penalty_score = {"player": 0, "ai": 0}; self.penalty_turn = 1; self.penalty_total_turns = 5
        self.penalty_sub_state = "ASKING_QUESTION"; self.penalty_message = ""; self.penalty_message_end_time = 0; self.was_answer_correct = False
        self.penalty_question_timer = 0; self.penalty_question_timeout = 10000  # 10 seconds in milliseconds
        self.load_quiz_questions(); self.current_question_index = 0
        center_x, center_y = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        answer_box = TextBox(center_x - 200, center_y, 400, 50, self.main_font_medium); submit_button = Button(center_x - 125, center_y + 80, 250, 60, "SUBMIT", self.main_font_medium, game=self)
        shooter_pos = (center_x, SCREEN_HEIGHT * 0.7); goal_pos = (center_x, SCREEN_HEIGHT * 0.25)
        
        player_shooter = Player(shooter_pos, TEAM_B_COLOR, "ATTACKER", 1, 0,0,"Hard", True)
        ai_keeper = Player(goal_pos, TEAM_A_COLOR, "KEEPER", 0, 6,0.5,"Hard")
        player_keeper = Player(goal_pos, TEAM_B_COLOR, "KEEPER", 1, 6,0.5,"Hard", True)
        ai_shooter = Player(shooter_pos, TEAM_A_COLOR, "ATTACKER", 0, 0,0,"Hard")
        
        penalty_ball = Ball(shooter_pos, self)
        penalty_sprites = pygame.sprite.Group(player_shooter, ai_keeper, penalty_ball)

        def submit_answer():
            user_answer = answer_box.text.lower().strip(); correct_answer = self.quiz_questions[self.current_question_index]['a'].lower().strip()
            self.was_answer_correct = user_answer == correct_answer
            if self.was_answer_correct: self.penalty_message = "CORRECT!"
            else: self.penalty_message = f"WRONG!"
            self.penalty_sub_state = "SHOW_ANSWER_RESULT"; self.penalty_message_end_time = pygame.time.get_ticks() + 1500
            self.penalty_question_timer = 0  # Reset timer
        submit_button.on_click = submit_answer

        while self.game_state == "PENALTY_SHOOTOUT":
            now = pygame.time.get_ticks(); mouse_pos = pygame.mouse.get_pos()
            
            # Update timer for question
            if self.penalty_sub_state == "ASKING_QUESTION":
                if self.penalty_question_timer == 0:
                    self.penalty_question_timer = now
                elif now - self.penalty_question_timer >= self.penalty_question_timeout:
                    # Time's up - treat as wrong answer
                    self.was_answer_correct = False
                    self.penalty_message = "TIME'S UP!"
                    self.penalty_sub_state = "SHOW_ANSWER_RESULT"
                    self.penalty_message_end_time = now + 1500
                    self.penalty_question_timer = 0  # Reset timer
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT: pygame.quit(); sys.exit()
                if self.penalty_sub_state == "ASKING_QUESTION":
                    if answer_box.handle_event(event) or submit_button.handle_event(event): submit_answer()
                elif self.penalty_sub_state == "PLAYER_SHOOTING" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    direction = pygame.math.Vector2(mouse_pos) - penalty_ball.pos
                    penalty_ball.kick(direction, KICK_STRENGTH_MAX, 1); ai_keeper.ai_dive(mouse_pos[0]); self.penalty_sub_state = "PLAYER_BALL_IN_FLIGHT"
            
            if self.penalty_sub_state == "AI_TURN_SETUP":
                self.penalty_message = "MAKE THE SAVE!"; self.penalty_sub_state = "PLAYER_SAVING"; penalty_ball.pos = pygame.math.Vector2(shooter_pos); penalty_ball.vel.x=0; player_keeper.reset()
                
                # AI miss chances based on difficulty
                miss_chance = 0.0
                if self.settings['difficulty'] == "Easy":
                    miss_chance = 0.35  # 35% chance to miss on Easy
                elif self.settings['difficulty'] == "Medium":
                    miss_chance = 0.20  # 20% chance to miss on Medium
                else: # Hard
                    miss_chance = 0.10  # 10% chance to miss on Hard
                
                # Check if AI misses
                if random.random() < miss_chance:
                    # AI misses - shoot wide or over
                    miss_type = random.choice(["wide_left", "wide_right", "over"])
                    if miss_type == "wide_left":
                        target_x = goal_pos[0] - 200  # Far left
                    elif miss_type == "wide_right":
                        target_x = goal_pos[0] + 200  # Far right
                    else:  # over
                        target_x = goal_pos[0]  # Center but high
                        target_y = goal_pos[1] - 100  # Above the goal
                        direction = pygame.math.Vector2(target_x, target_y) - penalty_ball.pos
                        shot_power = KICK_STRENGTH_MAX * (0.8 + 0.2 * random.random())
                        penalty_ball.kick(direction, shot_power, 0)
                        self.penalty_sub_state = "AI_BALL_IN_FLIGHT"
                        continue
                    
                    direction = pygame.math.Vector2(target_x, goal_pos[1]) - penalty_ball.pos
                    shot_power = KICK_STRENGTH_MAX * (0.7 + 0.3 * random.random())  # Less power when missing
                else:
                    # AI aims for goal with normal accuracy
                    shot_power = KICK_STRENGTH_MAX * (0.9 + 0.1 * random.random())
                goal_width = 120
                    # AI aims within the goal area, with some error for realism
                min_x = goal_pos[0] - goal_width // 2 + 20
                max_x = goal_pos[0] + goal_width // 2 - 20
                if self.settings['difficulty'] == "Easy":
                    target_x = random.randint(min_x + 20, max_x - 20)
                elif self.settings['difficulty'] == "Medium":
                    target_x = random.randint(min_x + 10, max_x - 10)
                else: # Hard
                    target_x = random.randint(min_x, max_x)
                # Add a small chance to shoot closer to the post for Hard
                if self.settings['difficulty'] == "Hard" and random.random() < 0.2:
                    target_x = random.choice([min_x, max_x])
                direction = pygame.math.Vector2(target_x, goal_pos[1]) - penalty_ball.pos
                
                penalty_ball.kick(direction, shot_power, 0)
                self.penalty_sub_state = "AI_BALL_IN_FLIGHT"

            if self.penalty_sub_state == "AI_BALL_IN_FLIGHT":
                penalty_ball.update()
                player_keeper.keeper_update(player_controlled=True)
                goal_rect = pygame.Rect(goal_pos[0] - 120, goal_pos[1] - 50, 240, 100)
                
                # Check if ball goes out of bounds (miss)
                if (penalty_ball.pos.x < 0 or penalty_ball.pos.x > SCREEN_WIDTH or 
                    penalty_ball.pos.y < 0 or penalty_ball.pos.y > SCREEN_HEIGHT):
                    self.penalty_message = "MISS!"; self.penalty_sub_state = "NEXT_TURN_SETUP"; self.penalty_message_end_time = now + 1500
                elif goal_rect.colliderect(penalty_ball.rect) and not player_keeper.rect.colliderect(penalty_ball.rect):
                    self.penalty_score["ai"] += 1; self.penalty_message = "GOAL!"; self.penalty_sub_state = "NEXT_TURN_SETUP"; self.penalty_message_end_time = now + 1500
                elif player_keeper.rect.colliderect(penalty_ball.rect) or penalty_ball.vel.length() < 0.5:
                    self.penalty_message = "SAVED!"; self.penalty_sub_state = "NEXT_TURN_SETUP"; self.penalty_message_end_time = now + 1500
            
            if self.penalty_sub_state == "PLAYER_BALL_IN_FLIGHT":
                penalty_ball.update(); ai_keeper.update()
                goal_rect = pygame.Rect(goal_pos[0] - 120, goal_pos[1] - 50, 240, 100)
                if goal_rect.colliderect(penalty_ball.rect) and not ai_keeper.rect.colliderect(penalty_ball.rect):
                    self.penalty_score["player"] += 1; self.penalty_message = "GOAL!"; self.penalty_sub_state = "SHOW_SHOT_RESULT"; self.penalty_message_end_time = now + 1500
                elif ai_keeper.rect.colliderect(penalty_ball.rect) or penalty_ball.vel.length() < 0.5:
                    self.penalty_message = "SAVED!"; self.penalty_sub_state = "SHOW_SHOT_RESULT"; self.penalty_message_end_time = now + 1500

            if self.penalty_sub_state == "SHOW_SHOT_RESULT" and now > self.penalty_message_end_time:
                self.penalty_sub_state = "AI_TURN_SETUP"

            if self.penalty_sub_state == "SHOW_ANSWER_RESULT" and now > self.penalty_message_end_time:
                if self.was_answer_correct:
                    self.penalty_sub_state = "PLAYER_SHOOTING"
                    penalty_ball.pos = pygame.math.Vector2(shooter_pos); penalty_ball.vel.x = 0; ai_keeper.reset()
                else: self.penalty_sub_state = "AI_TURN_SETUP"
            
            if self.penalty_sub_state == "NEXT_TURN_SETUP" and now > self.penalty_message_end_time:
                self.penalty_turn += 1; self.current_question_index = (self.current_question_index + 1) % len(self.quiz_questions)
                if self.penalty_turn > self.penalty_total_turns: self.game_state = "GAME_OVER_PENALTY"; break
                else: self.penalty_sub_state = "ASKING_QUESTION"; answer_box.text = ""; self.penalty_question_timer = 0

            self.screen.fill(MENU_BG_COLOR)
            title_surf = self.main_font_large.render("PENALTY SHOOTOUT", True, UI_FONT_COLOR); self.screen.blit(title_surf, title_surf.get_rect(centerx=center_x, y=50))
            score_text = f"{self.settings['player_name']}: {self.penalty_score['player']} | AI: {self.penalty_score['ai']}"; score_surf = self.main_font_medium.render(score_text, True, UI_FONT_COLOR); self.screen.blit(score_surf, score_surf.get_rect(centerx=center_x, y=150))
            turn_text = f"SHOT {self.penalty_turn} / {self.penalty_total_turns}"; turn_surf = self.main_font_small.render(turn_text, True, (255,215,0)); self.screen.blit(turn_surf, turn_surf.get_rect(centerx=center_x, y=210))
            
            if self.penalty_sub_state == "ASKING_QUESTION":
                q_text = self.quiz_questions[self.current_question_index]['q']
                q_surf = self.main_font_medium.render(q_text, True, UI_FONT_COLOR)
                self.screen.blit(q_surf, q_surf.get_rect(centerx=center_x, y=center_y - 100))

                # Draw timer bar only (no timer text)
                if self.penalty_question_timer > 0:
                    elapsed = now - self.penalty_question_timer
                    time_remaining = max(0, (self.penalty_question_timeout - elapsed) / 1000)
                    timer_progress = max(0.0, min(1.0, time_remaining / (self.penalty_question_timeout / 1000)))

                    # Timer bar
                    bar_width = 300
                    bar_height = 10
                    bar_x = center_x - bar_width // 2
                    bar_y = center_y - 130

                    # Background bar
                    pygame.draw.rect(self.screen, (60, 60, 60), (bar_x, bar_y, bar_width, bar_height), border_radius=4)

                    # Color gradient: green -> yellow -> red
                    if timer_progress > 0.5:
                        # Green to yellow
                        ratio = (timer_progress - 0.5) * 2
                        bar_color = (
                            int(255 * (1 - ratio) + 255 * ratio),  # R: 255 to 255
                            int(255 * ratio + 215 * (1 - ratio)),   # G: 215 to 255
                            0
                        )
                    else:
                        # Yellow to red
                        ratio = timer_progress * 2
                        bar_color = (
                            255,
                            int(215 * ratio),  # G: 215 to 0
                            0
                        )
                    progress_width = int(bar_width * timer_progress)
                    pygame.draw.rect(self.screen, bar_color, (bar_x, bar_y, progress_width, bar_height), border_radius=4)

                    # Warning effect when time is low
                    if time_remaining <= 3 and time_remaining > 0:
                        warning_alpha = int(100 * abs(math.sin(now * 0.01)))  # Pulsing effect
                        warning_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                        warning_surf.fill((255, 0, 0, warning_alpha))
                        self.screen.blit(warning_surf, (0, 0))

                answer_box.draw(self.screen)
                submit_button.draw(self.screen)
            elif self.penalty_sub_state in ["PLAYER_SHOOTING", "PLAYER_BALL_IN_FLIGHT", "AI_BALL_IN_FLIGHT", "PLAYER_SAVING"]:
                # Draw penalty area with improved graphics
                self.screen.fill(FIELD_COLOR_DARK)
                
                # Draw penalty area markings
                penalty_area_rect = pygame.Rect(goal_pos[0] - 150, goal_pos[1] - 80, 300, 160)
                pygame.draw.rect(self.screen, LINE_COLOR, penalty_area_rect, 3)
                
                # Draw goal area
                goal_area_rect = pygame.Rect(goal_pos[0] - 80, goal_pos[1] - 60, 160, 120)
                pygame.draw.rect(self.screen, LINE_COLOR, goal_area_rect, 2)
                
                # Draw penalty spot
                penalty_spot_pos = (center_x, SCREEN_HEIGHT * 0.6)
                pygame.draw.circle(self.screen, LINE_COLOR, penalty_spot_pos, 8)
                pygame.draw.circle(self.screen, FIELD_COLOR_DARK, penalty_spot_pos, 6)
                
                # Draw improved goal post
                goal_image = create_goal_post_image(240, 100, is_left_goal=False)
                goal_pos_draw = (goal_pos[0] - 120, goal_pos[1] - 50)
                self.screen.blit(goal_image, goal_pos_draw)
                
                # Draw players and ball
                if self.penalty_sub_state in ["PLAYER_SHOOTING", "PLAYER_BALL_IN_FLIGHT"]:
                    penalty_sprites.add(player_shooter, ai_keeper)
                    penalty_sprites.remove(ai_shooter, player_keeper)
                else:
                    penalty_sprites.add(ai_shooter, player_keeper)
                    penalty_sprites.remove(player_shooter, ai_keeper)
                penalty_sprites.draw(self.screen)
                
                if self.penalty_sub_state == "PLAYER_SHOOTING":
                    prompt_surf = self.main_font_large.render("TAKE YOUR SHOT!", True, UI_FONT_COLOR)
                    self.screen.blit(prompt_surf, prompt_surf.get_rect(center=(center_x, center_y)))
                    pygame.draw.line(self.screen, (255,255,255,100), penalty_ball.pos, mouse_pos, 3)
                elif self.penalty_sub_state == "PLAYER_SAVING" or self.penalty_sub_state == "AI_BALL_IN_FLIGHT":
                    prompt_surf = self.main_font_large.render("MAKE THE SAVE!", True, UI_FONT_COLOR)
                    self.screen.blit(prompt_surf, prompt_surf.get_rect(center=(center_x, center_y)))
            else:
                msg_surf = self.main_font_large.render(self.penalty_message, True, (255,215,0)); self.screen.blit(msg_surf, msg_surf.get_rect(center=(center_x, center_y)))
            
            pygame.display.flip(); self.clock.tick(FPS)
        if self.game_state == "GAME_OVER_PENALTY": self.run_game_over_penalty()

    def update_possession(self):
        now = pygame.time.get_ticks(); current_owner_team = self.ball.owner.team_id if self.ball.owner else None
        if current_owner_team != self.possession_info['team']:
            if self.possession_info['team'] is not None:
                duration = now - self.possession_info['start_time']
                if self.possession_info['team'] == 0: self.stats['ai_possession'] += duration
                else: self.stats['player_possession'] += duration
            self.possession_info['team'] = current_owner_team; self.possession_info['start_time'] = now
    def finalize_stats(self):
        self.update_possession(); total_time = self.stats['ai_possession'] + self.stats['player_possession']
        if total_time > 0: self.stats['ai_possession'] = round((self.stats['ai_possession'] / total_time) * 100); self.stats['player_possession'] = round((self.stats['player_possession'] / total_time) * 100)
    def check_collisions(self):
        for player in self.players:
            dist_to_ball = player.pos.distance_to(self.ball.pos)
            if dist_to_ball < 25:
                if self.ball.owner is None or self.ball.owner.team_id != player.team_id: self.ball.owner = player
            if player.is_sliding and dist_to_ball < 40 and self.ball.owner and self.ball.owner.team_id != player.team_id: self.ball.kick(player.vel.normalize(), KICK_STRENGTH_DEFAULT * 0.5, player.team_id)
        player_list = list(self.players)
        for i, p1 in enumerate(player_list):
            for p2 in player_list[i+1:]:
                dist_vec = p1.pos - p2.pos
                if 0 < dist_vec.length() < 28: overlap = 28 - dist_vec.length(); p1.pos += dist_vec.normalize() * overlap / 2; p2.pos -= dist_vec.normalize() * overlap / 2
    def check_goal(self):
        scored = False
        user_scored = False
        scoring_player = None
        goal_team = None
        goal_team_color = None
        
        if self.game_state not in ["GOAL_SCORED_PAUSE", "GOAL_VERIFICATION", "GOAL_DENIED"]:
            if self.goal_a_rect.colliderect(self.ball.rect):
                scored = True
                goal_team = "B"
                goal_team_color = TEAM_B_COLOR
                if self.ball.owner == self.user_player:
                    user_scored = True
                    scoring_player = self.user_player
                else:
                    # Find the player who scored (team B player closest to ball)
                    for player in self.players:
                        if player.team_id == 1:  # Team B
                            if scoring_player is None or player.pos.distance_to(self.ball.pos) < scoring_player.pos.distance_to(self.ball.pos):
                                scoring_player = player
            elif self.goal_b_rect.colliderect(self.ball.rect):
                scored = True
                goal_team = "A"
                goal_team_color = TEAM_A_COLOR
                if self.ball.owner == self.user_player:
                    user_scored = True
                    scoring_player = self.user_player
                else:
                    # Find the player who scored (team A player closest to ball)
                    for player in self.players:
                        if player.team_id == 0:  # Team A
                            if scoring_player is None or player.pos.distance_to(self.ball.pos) < scoring_player.pos.distance_to(self.ball.pos):
                                scoring_player = player
            
            if scored:
                if user_scored:
                    # User scored - require verification
                    goal_info = {
                        'team': goal_team,
                        'team_color': goal_team_color,
                        'player': scoring_player
                    }
                    self.start_goal_verification(goal_info)
                else:
                    # AI scored - credit immediately
                    if goal_team == "A":
                        self.score["A"] += 1
                    else:
                        self.score["B"] += 1
                    
                    # Trigger celebrations for scoring team
                    if scoring_player:
                        scoring_player.start_celebration()
                        # Make teammates celebrate too
                        for player in self.players:
                            if player.team_id == scoring_player.team_id and player != scoring_player:
                                player.start_celebration()
                    
                    # Start goal animation
                    self.start_goal_animation(scoring_player)
                    
                    if self.settings['sfx_on'] and self.sounds['goal']:
                        self.sounds['goal'].play()
                    self.goal_flash_info = {'alpha': 200, 'color': goal_team_color}
                    self.game_state = "GOAL_SCORED_PAUSE"
                    self.last_goal_time = pygame.time.get_ticks()
    def draw_game_world(self, is_paused=False):
        self.draw_field()
        self.draw_secondary_indicator()
        
        # Draw trail effects for all players
        for player in self.players:
            player.draw_trail_effects(self.screen)
        
        if self.ball.owner == self.user_player and self.game_state == "PLAYING":
            self.draw_kick_indicator()
        
        keys = pygame.key.get_pressed()
        if keys[pygame.K_s] and self.ball.owner == self.user_player:
            self.draw_pass_indicator()
        
        # Enhanced sprite drawing with depth sorting
        sorted_sprites = sorted(self.all_sprites, key=lambda sprite: sprite.rect.bottom)
        for sprite in sorted_sprites:
            self.screen.blit(sprite.image, sprite.rect)
        
        # Draw player info (names and roles)
        self.draw_player_info(self.screen)
        
        self.draw_goals_front()
        self.draw_goal_splash()
        
        # Draw goal animation effects
        self.draw_goal_animation_effects()
        
        # Draw pause and ground buttons in gameplay
        if self.game_state in ["PLAYING", "KICK_OFF"]:
            self.ground_button_in_game.draw(self.screen)
            self.pause_button.draw(self.screen)
        
        if self.game_state not in ["GOAL_SCORED_PAUSE", "GOAL_VERIFICATION", "GOAL_DENIED"]:
            self.draw_game_ui()
        
        if self.game_state == "GOAL_VERIFICATION":
            self.draw_goal_verification_screen()
        elif self.game_state == "GOAL_DENIED":
            self.draw_goal_denied_screen()
        
        if not is_paused:
            pygame.display.flip()
    
    def draw_game_background(self):
        """Draw the game world background without goal verification screens"""
        self.draw_field()
        self.draw_secondary_indicator()
        
        # Draw trail effects for all players
        for player in self.players:
            player.draw_trail_effects(self.screen)
        
        if self.ball.owner == self.user_player and self.game_state == "PLAYING":
            self.draw_kick_indicator()
        
        keys = pygame.key.get_pressed()
        if keys[pygame.K_s] and self.ball.owner == self.user_player:
            self.draw_pass_indicator()
        
        # Enhanced sprite drawing with depth sorting
        sorted_sprites = sorted(self.all_sprites, key=lambda sprite: sprite.rect.bottom)
        for sprite in sorted_sprites:
            self.screen.blit(sprite.image, sprite.rect)
        
        # Draw player info (names and roles)
        self.draw_player_info(self.screen)
        
        self.draw_goals_front()
        self.draw_goal_splash()
        
        # Draw goal animation effects
        self.draw_goal_animation_effects()
        
        # Draw pause and ground buttons in gameplay
        if self.game_state in ["PLAYING", "KICK_OFF"]:
            self.ground_button_in_game.draw(self.screen)
            self.pause_button.draw(self.screen)
        
        # Draw UI only if not in goal verification states
        if self.game_state not in ["GOAL_SCORED_PAUSE", "GOAL_VERIFICATION", "GOAL_DENIED"]:
            self.draw_game_ui()
        
        # Handle goal scored pause state
        if self.game_state == "GOAL_SCORED_PAUSE":
            # Blurry, colored background based on leading team
            score_a = self.score['A']
            score_b = self.score['B']
            if score_a > score_b:
                tint_color = TEAM_A_COLOR
                strength = min(180, 80 + (score_a - score_b) * 40)
            elif score_b > score_a:
                tint_color = TEAM_B_COLOR
                strength = min(180, 80 + (score_b - score_a) * 40)
            else:
                # Blend colors if tied
                tint_color = tuple((a + b) // 2 for a, b in zip(TEAM_A_COLOR, TEAM_B_COLOR))
                strength = 100
            
            # Blurry effect: draw several translucent overlays
            for blur in range(6):
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                alpha = int(strength / (blur + 1))
                overlay.fill((*tint_color, alpha))
                self.screen.blit(overlay, (0, 0))
            
            self.draw_crowd(animate=True)
            
            # Animated score and timer in the center
            elapsed = pygame.time.get_ticks() - self.last_goal_time
            anim_time = max(0, min(1, elapsed / 1200.0))
            scale = 1.2 + 0.2 * math.sin(anim_time * math.pi)
            alpha = int(255 * (1 - 0.3 * anim_time))
            
            # Score
            score_text = f"{self.score['A']} - {self.score['B']}"
            score_surf = self.main_font_huge.render(score_text, True, UI_FONT_COLOR)
            score_surf = pygame.transform.smoothscale_by(score_surf, scale)
            score_surf.set_alpha(alpha)
            self.screen.blit(score_surf, score_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 80)))
            
            # Timer
            time_left = max(0, self.settings['match_time'] * 60 - (pygame.time.get_ticks() - self.match_start_time) / 1000)
            timer_text = f"{int(time_left // 60):02d}:{int(time_left % 60):02d}"
            timer_surf = self.main_font_large.render(timer_text, True, (255, 215, 0))
            timer_surf = pygame.transform.smoothscale_by(timer_surf, scale * 0.9)
            timer_surf.set_alpha(alpha)
            self.screen.blit(timer_surf, timer_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))
            
            # GOAL! text
            goal_surf = self.main_font_huge.render("GOAL!", True, (255, 215, 0))
            goal_scale = 1 + (2500 - (pygame.time.get_ticks() - self.last_goal_time)) / 2500.0
            scaled_surf = pygame.transform.smoothscale_by(goal_surf, goal_scale)
            self.screen.blit(scaled_surf, scaled_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 80)))
    
    def draw_game_ui(self):
        # Enhanced UI with modern design
        panel_height = 80
        ui_panel = pygame.Surface((SCREEN_WIDTH, panel_height), pygame.SRCALPHA)
        
        # Create gradient background for UI panel
        for y in range(panel_height):
            ratio = y / panel_height
            r = int(15 * (1 - ratio * 0.3))
            g = int(20 * (1 - ratio * 0.3))
            b = int(35 * (1 - ratio * 0.3))
            a = int(220 * (1 - ratio * 0.2))
            pygame.draw.line(ui_panel, (r, g, b, a), (0, y), (SCREEN_WIDTH, y))
        
        # Add subtle border
        pygame.draw.rect(ui_panel, FIFA_ACCENT_COLOR, (0, 0, SCREEN_WIDTH, panel_height), 2)
        
        # Enhanced score display with glow effect
        score_text = f"{self.score['A']} - {self.score['B']}"
        
        # Score glow effect
        glow_surf = self.main_font_huge.render(score_text, True, (0, 0, 0))
        glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH/2 + 2, panel_height/2 + 2))
        ui_panel.blit(glow_surf, glow_rect)
        
        # Main score
        score_surf = self.main_font_huge.render(score_text, True, (255, 255, 255))
        score_rect = score_surf.get_rect(center=(SCREEN_WIDTH/2, panel_height/2))
        ui_panel.blit(score_surf, score_rect)
        
        # Enhanced team sections with gradients
        # Team A section (left)
        team_a_rect = pygame.Rect(SCREEN_WIDTH/2 - 220, 5, 110, panel_height - 10)
        for y in range(team_a_rect.height):
            ratio = y / team_a_rect.height
            r = int(TEAM_A_COLOR[0] * (1 - ratio * 0.3))
            g = int(TEAM_A_COLOR[1] * (1 - ratio * 0.3))
            b = int(TEAM_A_COLOR[2] * (1 - ratio * 0.3))
            pygame.draw.line(ui_panel, (r, g, b, 200), (team_a_rect.x, team_a_rect.y + y), (team_a_rect.right, team_a_rect.y + y))
        
        # Team B section (right)
        team_b_rect = pygame.Rect(SCREEN_WIDTH/2 + 110, 5, 110, panel_height - 10)
        for y in range(team_b_rect.height):
            ratio = y / team_b_rect.height
            r = int(TEAM_B_COLOR[0] * (1 - ratio * 0.3))
            g = int(TEAM_B_COLOR[1] * (1 - ratio * 0.3))
            b = int(TEAM_B_COLOR[2] * (1 - ratio * 0.3))
            pygame.draw.line(ui_panel, (r, g, b, 200), (team_b_rect.x, team_b_rect.y + y), (team_b_rect.right, team_b_rect.y + y))
        
        # Team names with enhanced styling
        red_team_surf = self.main_font_medium.render("RED", True, (255, 255, 255))
        red_team_rect = red_team_surf.get_rect(center=(SCREEN_WIDTH/2 - 165, panel_height/2))
        ui_panel.blit(red_team_surf, red_team_rect)
        
        player_team_surf = self.main_font_medium.render(self.settings['player_name'].upper(), True, (255, 255, 255))
        player_team_rect = player_team_surf.get_rect(center=(SCREEN_WIDTH/2 + 165, panel_height/2))
        ui_panel.blit(player_team_surf, player_team_rect)
        
        # Enhanced logo display with glow effects
        if self.settings.get("logos"):
            # AI logo with glow
            ai_logo_idx = self.settings["logos"]["ai"][0]
            ai_logo_img = pygame.image.load(LOGO_FILES[ai_logo_idx]).convert_alpha()
            ai_logo_img = pygame.transform.smoothscale(ai_logo_img, (42, 42))
            
            # AI logo glow
            glow_surf = pygame.Surface((46, 46), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (0, 0, 0, 100), (23, 23), 23)
            ai_logo_rect = ai_logo_img.get_rect(midright=(SCREEN_WIDTH/2 - 200, panel_height/2))
            ui_panel.blit(glow_surf, (ai_logo_rect.x - 2, ai_logo_rect.y - 2))
            ui_panel.blit(ai_logo_img, ai_logo_rect)
            
            # User logo with glow
            user_logo_idx = self.settings["logos"]["user"]
            logo_img = pygame.image.load(LOGO_FILES[user_logo_idx]).convert_alpha()
            logo_img = pygame.transform.smoothscale(logo_img, (42, 42))
            
            # User logo glow
            glow_surf = pygame.Surface((46, 46), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (0, 0, 0, 100), (23, 23), 23)
            logo_rect = logo_img.get_rect(midleft=(SCREEN_WIDTH/2 + 200, panel_height/2))
            ui_panel.blit(glow_surf, (logo_rect.x - 2, logo_rect.y - 2))
            ui_panel.blit(logo_img, logo_rect)
        
        # Enhanced timer with background
        time_left = max(0, self.settings['match_time'] * 60 - (pygame.time.get_ticks() - self.match_start_time) / 1000)
        timer_text = f"{int(time_left // 60):02d}:{int(time_left % 60):02d}"
        
        # Timer background
        timer_bg_rect = pygame.Rect(SCREEN_WIDTH - 120, panel_height/2 - 20, 100, 40)
        pygame.draw.rect(ui_panel, (0, 0, 0, 100), timer_bg_rect, border_radius=8)
        pygame.draw.rect(ui_panel, FIFA_ACCENT_COLOR, timer_bg_rect, 2, border_radius=8)
        
        timer_surf = self.main_font_medium.render(timer_text, True, (255, 255, 255))
        timer_rect = timer_surf.get_rect(center=timer_bg_rect.center)
        ui_panel.blit(timer_surf, timer_rect)
        
        # Enhanced stamina bar with gradient and glow
        if self.user_player:
            bar_width = 220
            bar_height = 18
            bar_x = 25
            bar_y = panel_height/2 - bar_height/2
            
            # Stamina bar background with gradient
            bar_bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
            for y in range(bar_height):
                ratio = y / bar_height
                r = int(30 * (1 - ratio * 0.5))
                g = int(30 * (1 - ratio * 0.5))
                b = int(30 * (1 - ratio * 0.5))
                pygame.draw.line(ui_panel, (r, g, b, 200), (bar_x, bar_y + y), (bar_x + bar_width, bar_y + y))
            
            # Stamina bar border
            pygame.draw.rect(ui_panel, FIFA_ACCENT_COLOR, bar_bg_rect, 2, border_radius=9)
            
            # Stamina fill with gradient
            stamina_ratio = self.user_player.stamina / self.user_player.stamina_max
            fill_width = int(bar_width * stamina_ratio)
            
            if fill_width > 0:
                fill_rect = pygame.Rect(bar_x + 2, bar_y + 2, fill_width - 4, bar_height - 4)
                for y in range(fill_rect.height):
                    ratio = y / fill_rect.height
                    # Color gradient from green to yellow to red
                    if stamina_ratio > 0.6:
                        r = int(255 * (1 - ratio * 0.3))
                        g = int(215 * (1 - ratio * 0.3))
                        b = int(0 * (1 - ratio * 0.3))
                    elif stamina_ratio > 0.3:
                        r = int(255 * (1 - ratio * 0.2))
                        g = int(165 * (1 - ratio * 0.2))
                        b = int(0 * (1 - ratio * 0.2))
                    else:
                        r = int(255 * (1 - ratio * 0.1))
                        g = int(50 * (1 - ratio * 0.1))
                        b = int(50 * (1 - ratio * 0.1))
                    pygame.draw.line(ui_panel, (r, g, b, 255), (fill_rect.x, fill_rect.y + y), (fill_rect.right, fill_rect.y + y))
            
            # Stamina label
            stamina_label = self.main_font_small.render("STAMINA", True, (200, 200, 200))
            ui_panel.blit(stamina_label, (bar_x, bar_y - 20))
        
        # Add subtle animated elements
        time_pulse = abs(math.sin(pygame.time.get_ticks() * 0.003))
        if time_left < 60:  # Warning when less than 1 minute
            warning_alpha = int(100 + 155 * time_pulse)
            warning_surf = pygame.Surface((SCREEN_WIDTH, 5), pygame.SRCALPHA)
            pygame.draw.rect(warning_surf, (255, 100, 100, warning_alpha), (0, 0, SCREEN_WIDTH, 5))
            ui_panel.blit(warning_surf, (0, panel_height - 5))
        
        self.screen.blit(ui_panel, (0, 0))
    def run_game_over_stats(self):
        if self.settings["music_on"] and self.music_available: pygame.mixer.music.fadeout(1000)
        if self.score['A'] == self.score['B']:
            self.run_penalty_intro_animation()
            self.game_state = "PENALTY_SHOOTOUT"; self.run_penalty_shootout(); return
        
        if self.score['B'] > self.score['A']: 
            winner_text = f"{self.settings['player_name']} WINS!"
            winner_color = TEAM_B_COLOR
        else: 
            winner_text = "RED TEAM WINS!"
            winner_color = TEAM_A_COLOR
            
        restart_button = Button(SCREEN_WIDTH/2 - 100, 680, 200, 50, "NEW GAME", self.main_font_medium, on_click=self.start_new_game, style="fifa", game=self)
        
        while self.game_state == "GAME_OVER":
            for event in pygame.event.get():
                if event.type == pygame.QUIT: pygame.quit(); sys.exit()
                restart_button.handle_event(event)
            
            # Draw FIFA-style background
            self.draw_fifa_background()
            
            # Draw title
            title_surf = self.main_font_huge.render("FULL TIME!", True, FIFA_TEXT_COLOR)
            self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH/2, 80)))
            
            # Draw final score
            score_surf = self.main_font_huge.render(f"{self.score['A']} - {self.score['B']}", True, FIFA_TEXT_COLOR)
            self.screen.blit(score_surf, score_surf.get_rect(center=(SCREEN_WIDTH/2, 160)))
            
            # Draw winner with team color
            winner_surf = self.main_font_large.render(winner_text, True, winner_color)
            self.screen.blit(winner_surf, winner_surf.get_rect(center=(SCREEN_WIDTH/2, 240)))
            

            
            # Panel title
            stats_title = self.main_font_large.render("MATCH STATS", True, FIFA_ACCENT_COLOR)
            self.screen.blit(stats_title, stats_title.get_rect(center=(SCREEN_WIDTH/2, 340)))
            
            # Stats content with better formatting
            stats_y = 420
            
            # Team labels
            red_team_label = self.main_font_medium.render("RED TEAM", True, TEAM_A_COLOR)
            player_team_label = self.main_font_medium.render(self.settings['player_name'].upper(), True, TEAM_B_COLOR)
            
            # Position labels
            self.screen.blit(red_team_label, red_team_label.get_rect(center=(SCREEN_WIDTH/2 - 200, stats_y - 20)))
            self.screen.blit(player_team_label, player_team_label.get_rect(center=(SCREEN_WIDTH/2 + 200, stats_y - 20)))
            
            # Possession stats with better layout
            poss_ai = self.main_font_large.render(f"{self.stats['ai_possession']}%", True, TEAM_A_COLOR)
            poss_player = self.main_font_large.render(f"{self.stats['player_possession']}%", True, TEAM_B_COLOR)
            poss_label = self.main_font_medium.render("POSSESSION", True, FIFA_ACCENT_COLOR)
            
            self.screen.blit(poss_ai, poss_ai.get_rect(center=(SCREEN_WIDTH/2 - 200, stats_y + 20)))
            self.screen.blit(poss_label, poss_label.get_rect(center=(SCREEN_WIDTH/2, stats_y + 20)))
            self.screen.blit(poss_player, poss_player.get_rect(center=(SCREEN_WIDTH/2 + 200, stats_y + 20)))
            
            # Shots stats with better layout
            shots_ai = self.main_font_large.render(str(self.stats['ai_shots']), True, TEAM_A_COLOR)
            shots_player = self.main_font_large.render(str(self.stats['player_shots']), True, TEAM_B_COLOR)
            shots_label = self.main_font_medium.render("SHOTS", True, FIFA_ACCENT_COLOR)
            
            self.screen.blit(shots_ai, shots_ai.get_rect(center=(SCREEN_WIDTH/2 - 200, stats_y + 80)))
            self.screen.blit(shots_label, shots_label.get_rect(center=(SCREEN_WIDTH/2, stats_y + 80)))
            self.screen.blit(shots_player, shots_player.get_rect(center=(SCREEN_WIDTH/2 + 200, stats_y + 80)))
            
            # Add decorative separator lines
            pygame.draw.line(self.screen, FIFA_ACCENT_COLOR, (SCREEN_WIDTH/2 - 250, stats_y + 50), (SCREEN_WIDTH/2 + 250, stats_y + 50), 2)
            pygame.draw.line(self.screen, FIFA_ACCENT_COLOR, (SCREEN_WIDTH/2 - 250, stats_y + 110), (SCREEN_WIDTH/2 + 250, stats_y + 110), 2)
            
            restart_button.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(FPS)
    def load_leaderboard(self):
        try:
            with open(LEADERBOARD_FILE, 'r') as f: return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError): return []
    def save_leaderboard(self):
        self.leaderboard.sort(key=lambda x: x[1], reverse=True);
        with open(LEADERBOARD_FILE, 'w') as f: json.dump(self.leaderboard[:10], f)
    def add_score_to_leaderboard(self):
        score_diff = self.score['B'] - self.score['A']
        if score_diff > 0: self.leaderboard.append([self.settings['player_name'], score_diff]); self.save_leaderboard()
    def run_leaderboard_screen(self):
        back_button = Button(SCREEN_WIDTH/2 - 100, SCREEN_HEIGHT - 80, 200, 50, "BACK TO GAME", self.main_font_medium, on_click=self.back_to_game_from_leaderboard, style="fifa", game=self)
        
        while self.game_state == "LEADERBOARD":
            for event in pygame.event.get():
                if event.type == pygame.QUIT: pygame.quit(); sys.exit()
                back_button.handle_event(event)
            
            # Draw FIFA-style background
            self.draw_fifa_background()
            
            # Draw title
            title_surf = self.main_font_huge.render("LEADERBOARD", True, FIFA_TEXT_COLOR)
            self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH/2, 100)))
            
            # Draw subtitle
            subtitle_surf = self.main_font_medium.render("HALL OF FAME", True, FIFA_ACCENT_COLOR)
            self.screen.blit(subtitle_surf, subtitle_surf.get_rect(center=(SCREEN_WIDTH/2, 150)))
            
            # Draw leaderboard entries with individual boxes
            y_pos = 200
            for i, (name, score_diff) in enumerate(self.leaderboard[:10]):
                # Color based on rank
                if i == 0:
                    color = (255, 215, 0)  # GOLD
                    icon = "1st"
                elif i == 1:
                    color = (192, 192, 192)  # SILVER
                    icon = "2nd"
                elif i == 2:
                    color = (205, 127, 50)  # BRONZE
                    icon = "3rd"
                else:
                    color = FIFA_ACCENT_COLOR
                    icon = f"#{i+1}"
                
                # Create individual box for each entry - full width
                box_rect = pygame.Rect(100, y_pos, SCREEN_WIDTH - 200, 40)
                pygame.draw.rect(self.screen, FIFA_SECONDARY_COLOR, box_rect, border_radius=10)
                
                # Rank with icon
                rank_surf = self.main_font_medium.render(icon, True, color)
                self.screen.blit(rank_surf, (120, y_pos + 8))
                
                # Player name
                name_surf = self.main_font_medium.render(name, True, FIFA_TEXT_COLOR)
                self.screen.blit(name_surf, (200, y_pos + 8))
                
                # Score
                score_surf = self.main_font_medium.render(f"+{score_diff}", True, FIFA_ACCENT_COLOR)
                self.screen.blit(score_surf, (SCREEN_WIDTH - 200, y_pos + 8))
                
                y_pos += 50  # Increased gap between boxes
            
            # Show message if no entries
            if not self.leaderboard:
                no_data_surf = self.main_font_medium.render("NO RECORDS YET", True, FIFA_SUBTEXT_COLOR)
                self.screen.blit(no_data_surf, no_data_surf.get_rect(center=(SCREEN_WIDTH//2, 320)))
                
                no_data_sub = self.main_font_small.render("PLAY A GAME TO GET STARTED!", True, FIFA_SUBTEXT_COLOR)
                self.screen.blit(no_data_sub, no_data_sub.get_rect(center=(SCREEN_WIDTH//2, 350)))
            
            back_button.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(FPS)
    def run_loading_screen(self):
        LOADING_DURATION = 3000  # Increased to 3 seconds for better UX
        start_time = pygame.time.get_ticks()
        
        # Loading tips for better user engagement
        loading_tips = [
            "Tip: Use WASD to move your player",
            "Tip: Press SPACE to kick the ball",
            "Tip: Press TAB to switch players",
            "Tip: Answer quiz questions to score goals",
            "Tip: Use slide tackle with SHIFT key",
            "Tip: Press ESC to pause the game",
            "Tip: Choose your team logo carefully",
            "Tip: Win the coin toss to choose your side"
        ]
        current_tip = random.choice(loading_tips)
        tip_start_time = start_time
        tip_duration = 2000  # Show each tip for 2 seconds
        
        # Loading stages for better progress indication
        loading_stages = [
            "Initializing game engine...",
            "Loading assets and graphics...",
            "Preparing match environment...",
            "Setting up teams and players...",
            "Ready to play!"
        ]
        current_stage = 0
        stage_progress = 0
        
        while pygame.time.get_ticks() - start_time < LOADING_DURATION:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
            
            elapsed = pygame.time.get_ticks() - start_time
            progress = elapsed / LOADING_DURATION
            
            # Update loading stage
            stage_progress = progress * len(loading_stages)
            current_stage = min(int(stage_progress), len(loading_stages) - 1)
            
            # Update tip every 2 seconds
            if elapsed - tip_start_time > tip_duration:
                current_tip = random.choice(loading_tips)
                tip_start_time = elapsed
            
            # Enhanced gradient background with animated colors
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                # Animate background colors
                time_factor = math.sin(elapsed * 0.001) * 0.1
                r = int((15 + time_factor * 10) * (1 - ratio * 0.5))
                g = int((20 + time_factor * 15) * (1 - ratio * 0.5))
                b = int((40 + time_factor * 20) * (1 - ratio * 0.5))
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
            
            # Enhanced loading bar with multiple segments
            bar_width = 500
            bar_height = 25
            bar_x = SCREEN_WIDTH // 2 - bar_width // 2
            bar_y = SCREEN_HEIGHT // 2 + 30
            
            # Bar background with enhanced styling
            pygame.draw.rect(self.screen, (30, 30, 50), (bar_x, bar_y, bar_width, bar_height), border_radius=12)
            pygame.draw.rect(self.screen, (60, 60, 80), (bar_x, bar_y, bar_width, bar_height), 2, border_radius=12)
            
            # Progress fill with animated gradient and segments
            fill_width = int(bar_width * progress)
            if fill_width > 0:
                segment_count = 8
                segment_width = bar_width // segment_count
                
                for seg in range(segment_count):
                    seg_x = bar_x + seg * segment_width
                    seg_fill = min(segment_width, max(0, fill_width - seg * segment_width))
                    
                    if seg_fill > 0:
                        # Animated gradient for each segment
                        for y_offset in range(bar_height - 4):
                            ratio = y_offset / (bar_height - 4)
                            # Different colors for different segments
                            if seg % 3 == 0:
                                r = int(0 * (1 - ratio * 0.3))
                                g = int(200 * (1 - ratio * 0.3))
                                b = int(255 * (1 - ratio * 0.3))
                            elif seg % 3 == 1:
                                r = int(255 * (1 - ratio * 0.3))
                                g = int(215 * (1 - ratio * 0.3))
                                b = int(0 * (1 - ratio * 0.3))
                            else:
                                r = int(255 * (1 - ratio * 0.3))
                                g = int(100 * (1 - ratio * 0.3))
                                b = int(100 * (1 - ratio * 0.3))
                            
                            # Add pulsing effect
                            pulse = 1.0 + 0.1 * abs(math.sin(elapsed * 0.01 + seg))
                            r = min(255, int(r * pulse))
                            g = min(255, int(g * pulse))
                            b = min(255, int(b * pulse))
                            
                            pygame.draw.line(self.screen, (r, g, b), 
                                           (seg_x + 2, bar_y + 2 + y_offset), 
                                           (seg_x + 2 + seg_fill, bar_y + 2 + y_offset))
            
            # Enhanced loading text with stage information
            loading_text = "LOADING"
            dots_count = int((elapsed) / 200) % 4
            dots = "." * dots_count
            full_text = loading_text + dots
            
            # Text glow effect with enhanced styling
            glow_surf = self.main_font_huge.render(full_text, True, (0, 0, 0))
            glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH // 2 + 3, SCREEN_HEIGHT // 2 - 80 + 3))
            self.screen.blit(glow_surf, glow_rect)
            
            # Main text with color animation
            text_color = (
                int(0 + 50 * abs(math.sin(elapsed * 0.005))),
                int(200 + 55 * abs(math.sin(elapsed * 0.005 + 1))),
                int(255 + 0 * abs(math.sin(elapsed * 0.005 + 2)))
            )
            text_surf = self.main_font_huge.render(full_text, True, text_color)
            text_rect = text_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 80))
            self.screen.blit(text_surf, text_rect)
            
            # Current stage text
            stage_text = loading_stages[current_stage]
            stage_alpha = int(200 + 55 * abs(math.sin(elapsed * 0.003)))
            stage_surf = self.main_font_medium.render(stage_text, True, (200, 200, 220))
            stage_surf.set_alpha(stage_alpha)
            stage_rect = stage_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80))
            self.screen.blit(stage_surf, stage_rect)
            
            # Progress percentage
            percent_text = f"{int(progress * 100)}%"
            percent_surf = self.main_font_medium.render(percent_text, True, (255, 255, 255))
            percent_rect = percent_surf.get_rect(center=(SCREEN_WIDTH // 2, bar_y + bar_height + 30))
            self.screen.blit(percent_surf, percent_rect)
            
            # Enhanced wave/ripple background animation
            wave_count = 6
            
            for wave in range(wave_count):
                # Create expanding circles/waves with enhanced effects
                wave_radius = (elapsed * 0.25 + wave * 80) % 500
                wave_alpha = max(0, min(255, 255 - (wave_radius / 500) * 255))  # Ensure alpha is between 0-255
                
                if wave_alpha > 15:
                    wave_surf = pygame.Surface((wave_radius * 2, wave_radius * 2), pygame.SRCALPHA)
                    # Use blue and yellow colors for waves
                    if wave % 2 == 0:
                        wave_color = (0, 150, 255)  # Blue
                    else:
                        wave_color = (255, 215, 0)  # Yellow
                    alpha_value = int(wave_alpha * 0.4)
                    alpha_value = max(0, min(255, alpha_value))  # Ensure alpha is valid
                    pygame.draw.circle(wave_surf, (*wave_color, alpha_value), 
                                     (wave_radius, wave_radius), wave_radius, 4)
                    
                    wave_x = SCREEN_WIDTH // 2 - wave_radius
                    wave_y = SCREEN_HEIGHT // 2 - wave_radius
                    self.screen.blit(wave_surf, (wave_x, wave_y))
            
            # Enhanced floating geometric shapes with better variety
            shape_count = 12
            for i in range(shape_count):
                angle = (elapsed * 0.0008 + i * 0.6) % (2 * math.pi)
                distance = 180 + 70 * math.sin(elapsed * 0.0015 + i)
                x = SCREEN_WIDTH // 2 + distance * math.cos(angle)
                y = SCREEN_HEIGHT // 2 + distance * math.sin(angle)
                
                # Different shapes based on index with enhanced variety
                shape_type = i % 4
                size = 10 + 6 * math.sin(elapsed * 0.002 + i)
                alpha = int(60 + 140 * abs(math.sin(elapsed * 0.003 + i)))
                
                shape_surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                
                # Different colors for different shapes
                if shape_type == 0:  # Circle
                    color = (0, 200, 255, alpha)
                    pygame.draw.circle(shape_surf, color, (size, size), size)
                elif shape_type == 1:  # Square
                    color = (255, 215, 0, alpha)
                    pygame.draw.rect(shape_surf, color, (0, 0, size * 2, size * 2))
                elif shape_type == 2:  # Triangle
                    color = (255, 100, 100, alpha)
                    points = [(size, 0), (0, size * 2), (size * 2, size * 2)]
                    pygame.draw.polygon(shape_surf, color, points)
                else:  # Diamond
                    color = (100, 255, 100, alpha)
                    points = [(size, 0), (size * 2, size), (size, size * 2), (0, size)]
                    pygame.draw.polygon(shape_surf, color, points)
                
                self.screen.blit(shape_surf, (x - size, y - size))
            
            # Loading tip display
            tip_alpha = int(150 + 105 * abs(math.sin(elapsed * 0.002)))
            tip_surf = self.main_font_small.render(current_tip, True, (180, 200, 255))
            tip_surf.set_alpha(tip_alpha)
            tip_rect = tip_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 30))
            self.screen.blit(tip_surf, tip_rect)
            
            # Animated loading indicator dots
            indicator_y = SCREEN_HEIGHT - 10
            for i in range(3):
                dot_x = SCREEN_WIDTH // 2 - 30 + i * 20
                dot_alpha = int(100 + 155 * abs(math.sin(elapsed * 0.005 + i)))
                dot_surf = pygame.Surface((8, 8), pygame.SRCALPHA)
                pygame.draw.circle(dot_surf, (255, 255, 255, dot_alpha), (4, 4), 4)
                self.screen.blit(dot_surf, (dot_x - 4, indicator_y - 4))
            
            pygame.display.flip()
            self.clock.tick(FPS)

    def run_transition(self):
        # Enhanced transition with smooth fade effects
        self.run_loading_screen()
        
        # Smooth fade transition
        self.run_smooth_transition()
        
        # Ensure logo selection happens before start_game
        if self.settings["logos"] is None:
            self.run_logo_selection_screen()
        self.start_game()

    def run_smooth_transition(self):
        """Run a smooth transition effect between screens"""
        transition_duration = 800  # milliseconds
        start_time = pygame.time.get_ticks()
        
        while pygame.time.get_ticks() - start_time < transition_duration:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
            
            elapsed = pygame.time.get_ticks() - start_time
            progress = elapsed / transition_duration
            
            # Create fade effect
            alpha = int(255 * (1 - progress))
            
            # Create transition overlay
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, alpha))
            self.screen.blit(overlay, (0, 0))
            
            # Add subtle transition particles
            particle_count = 8
            for i in range(particle_count):
                angle = (elapsed * 0.001 + i * 0.8) % (2 * math.pi)
                radius = 100 + 50 * math.sin(elapsed * 0.002 + i)
                x = SCREEN_WIDTH // 2 + radius * math.cos(angle)
                y = SCREEN_HEIGHT // 2 + radius * math.sin(angle)
                
                particle_alpha = int(100 * (1 - progress))
                particle_surf = pygame.Surface((6, 6), pygame.SRCALPHA)
                pygame.draw.circle(particle_surf, (255, 255, 255, particle_alpha), (3, 3), 3)
                self.screen.blit(particle_surf, (x - 3, y - 3))
            
            pygame.display.flip()
            self.clock.tick(FPS)

    def run_toss_screen(self):
        """Run the coin toss screen where player chooses heads or tails"""
        # Initialize toss
        self.toss_result = random.choice(["heads", "tails"])
        self.player_choice = None
        self.player_won_toss = False
        self.player_chose_side = None
        
        # Create toss buttons with enhanced styling
        heads_button = Button(SCREEN_WIDTH//2 - 220, SCREEN_HEIGHT//2 + 80, 160, 65, "HEADS", self.main_font_medium, style="fifa", game=self)
        tails_button = Button(SCREEN_WIDTH//2 + 60, SCREEN_HEIGHT//2 + 80, 160, 65, "TAILS", self.main_font_medium, style="fifa", game=self)
        
        toss_state = "CHOOSING"  # CHOOSING, SHOWING_RESULT, CHOOSING_SIDE
        result_start_time = 0
        
        # Enhanced animation variables
        toss_start_time = pygame.time.get_ticks()
        coin_flip_start = 0
        coin_flipping = False
        
        while toss_state != "FINISHED":
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                if toss_state == "CHOOSING":
                    if heads_button.handle_event(event):
                        self.player_choice = "heads"
                        toss_state = "SHOWING_RESULT"
                        result_start_time = pygame.time.get_ticks()
                    elif tails_button.handle_event(event):
                        self.player_choice = "tails"
                        toss_state = "SHOWING_RESULT"
                        result_start_time = pygame.time.get_ticks()
                
                elif toss_state == "CHOOSING_SIDE":
                    # Handle side selection
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_1:
                            self.player_chose_side = "left"
                            toss_state = "FINISHED"
                        elif event.key == pygame.K_2:
                            self.player_chose_side = "right"
                            toss_state = "FINISHED"
            
            # Enhanced toss screen background
            elapsed = pygame.time.get_ticks() - toss_start_time
            
            # Enhanced gradient background with subtle animation
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                # Animate background colors slightly
                time_factor = math.sin(elapsed * 0.0005) * 0.1
                r = int((20 + time_factor * 10) * (1 - ratio * 0.6))
                g = int((30 + time_factor * 15) * (1 - ratio * 0.6))
                b = int((50 + time_factor * 20) * (1 - ratio * 0.6))
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
            
            # Animated background particles
            particle_count = 15
            for i in range(particle_count):
                angle = (elapsed * 0.0003 + i * 0.4) % (2 * math.pi)
                radius = 200 + 80 * math.sin(elapsed * 0.001 + i)
                x = SCREEN_WIDTH // 2 + radius * math.cos(angle)
                y = SCREEN_HEIGHT // 2 + radius * math.sin(angle)
                
                alpha = int(40 + 60 * abs(math.sin(elapsed * 0.002 + i)))
                particle_surf = pygame.Surface((3, 3), pygame.SRCALPHA)
                pygame.draw.circle(particle_surf, (255, 255, 255, alpha), (1, 1), 1)
                self.screen.blit(particle_surf, (x - 1, y - 1))
            
            # Enhanced title with animated glow
            title_text = "COIN TOSS"
            title_alpha = int(255 * min(1, elapsed / 500))
            
            # Animated glow effect
            glow_intensity = 1.0 + 0.2 * abs(math.sin(elapsed * 0.003))
            glow_surf = self.main_font_large.render(title_text, True, (0, 0, 0))
            glow_surf = pygame.transform.scale(glow_surf, 
                (int(glow_surf.get_width() * glow_intensity), int(glow_surf.get_height() * glow_intensity)))
            glow_surf.set_alpha(int(80 * title_alpha / 255))
            glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH//2 + 3, 150 + 3))
            self.screen.blit(glow_surf, glow_rect)
            
            title_surf = self.main_font_large.render(title_text, True, FIFA_ACCENT_COLOR)
            title_surf.set_alpha(title_alpha)
            title_rect = title_surf.get_rect(center=(SCREEN_WIDTH//2, 150))
            self.screen.blit(title_surf, title_rect)
            
            if toss_state == "CHOOSING":
                # Enhanced instruction with animation
                instruction_alpha = int(200 + 55 * abs(math.sin(elapsed * 0.002)))
                instruction_surf = self.main_font_medium.render("Choose Heads or Tails", True, FIFA_TEXT_COLOR)
                instruction_surf.set_alpha(instruction_alpha)
                instruction_rect = instruction_surf.get_rect(center=(SCREEN_WIDTH//2, 250))
                self.screen.blit(instruction_surf, instruction_rect)
                
                # Enhanced coin animation with 3D effect
                coin_angle = (elapsed * 0.008) % (2 * math.pi)
                coin_scale = 1.0 + 0.15 * abs(math.sin(elapsed * 0.004))
                coin_y_offset = 8 * math.sin(elapsed * 0.006)
                
                # Create 3D coin effect
                coin_size = 120
                coin_surf = pygame.Surface((coin_size, coin_size), pygame.SRCALPHA)
                
                # Coin shadow
                shadow_surf = pygame.Surface((coin_size, coin_size), pygame.SRCALPHA)
                pygame.draw.ellipse(shadow_surf, (0, 0, 0, 60), (5, 5, coin_size-10, coin_size-10))
                self.screen.blit(shadow_surf, (SCREEN_WIDTH//2 - coin_size//2 + 3, SCREEN_HEIGHT//2 - coin_size//2 + 3 + coin_y_offset))
                
                # Main coin with gradient effect
                for i in range(coin_size//2):
                    ratio = i / (coin_size//2)
                    color_intensity = 0.7 + 0.3 * ratio
                    color = (
                        int(255 * color_intensity),
                        int(215 * color_intensity),
                        int(0 * color_intensity)
                    )
                    pygame.draw.circle(coin_surf, color, (coin_size//2, coin_size//2), coin_size//2 - i)
                
                # Coin edge for 3D effect
                pygame.draw.circle(coin_surf, (200, 150, 0), (coin_size//2, coin_size//2), coin_size//2, 3)
                
                # Add coin details (H for heads, T for tails)
                detail_color = (150, 100, 0)
                if coin_angle < math.pi:
                    # Show H (heads)
                    detail_surf = self.main_font_medium.render("H", True, detail_color)
                else:
                    # Show T (tails)
                    detail_surf = self.main_font_medium.render("T", True, detail_color)
                detail_rect = detail_surf.get_rect(center=(coin_size//2, coin_size//2))
                coin_surf.blit(detail_surf, detail_rect)
                
                # Apply rotation and scaling
                scaled_coin = pygame.transform.scale(coin_surf, 
                    (int(coin_size * coin_scale), int(coin_size * coin_scale)))
                coin_rect = scaled_coin.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + coin_y_offset))
                self.screen.blit(scaled_coin, coin_rect)
                
                # Enhanced button drawing with glow effect
                heads_button.draw(self.screen)
                tails_button.draw(self.screen)
                
                # Add subtle hint text
                hint_text = "The winner gets to choose their side"
                hint_alpha = int(120 + 40 * abs(math.sin(elapsed * 0.0015)))
                hint_surf = self.main_font_small.render(hint_text, True, (150, 170, 190))
                hint_surf.set_alpha(hint_alpha)
                hint_rect = hint_surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT - 80))
                self.screen.blit(hint_surf, hint_rect)
            
            elif toss_state == "SHOWING_RESULT":
                # Enhanced toss result display
                self.player_won_toss = (self.player_choice == self.toss_result)
                result_elapsed = pygame.time.get_ticks() - result_start_time
                
                # Animated result text
                result_text = "YOU WON!" if self.player_won_toss else "YOU LOST!"
                result_color = (0, 255, 0) if self.player_won_toss else (255, 100, 100)
                
                # Pulsing effect for result
                pulse_scale = 1.0 + 0.1 * abs(math.sin(result_elapsed * 0.01))
                result_surf = self.main_font_large.render(result_text, True, result_color)
                result_surf = pygame.transform.scale(result_surf, 
                    (int(result_surf.get_width() * pulse_scale), int(result_surf.get_height() * pulse_scale)))
                result_rect = result_surf.get_rect(center=(SCREEN_WIDTH//2, 250))
                self.screen.blit(result_surf, result_rect)
                
                # Enhanced detail text with animation
                detail_text = f"Toss: {self.toss_result.upper()}, Your choice: {self.player_choice.upper()}"
                detail_alpha = int(200 + 55 * abs(math.sin(result_elapsed * 0.003)))
                detail_surf = self.main_font_medium.render(detail_text, True, FIFA_TEXT_COLOR)
                detail_surf.set_alpha(detail_alpha)
                detail_rect = detail_surf.get_rect(center=(SCREEN_WIDTH//2, 320))
                self.screen.blit(detail_surf, detail_rect)
                
                # Show animated coin with result
                coin_scale = 1.0 + 0.05 * abs(math.sin(result_elapsed * 0.005))
                coin_size = 100
                coin_surf = pygame.Surface((coin_size, coin_size), pygame.SRCALPHA)
                
                # Result-specific coin color
                if self.player_won_toss:
                    coin_color = (0, 255, 0, 200)  # Green for win
                else:
                    coin_color = (255, 100, 100, 200)  # Red for loss
                
                pygame.draw.circle(coin_surf, coin_color, (coin_size//2, coin_size//2), coin_size//2)
                pygame.draw.circle(coin_surf, (255, 255, 255, 100), (coin_size//2, coin_size//2), coin_size//2, 3)
                
                # Show result on coin
                result_letter = "H" if self.toss_result == "heads" else "T"
                letter_surf = self.main_font_medium.render(result_letter, True, (255, 255, 255))
                letter_rect = letter_surf.get_rect(center=(coin_size//2, coin_size//2))
                coin_surf.blit(letter_surf, letter_rect)
                
                scaled_coin = pygame.transform.scale(coin_surf, 
                    (int(coin_size * coin_scale), int(coin_size * coin_scale)))
                coin_rect = scaled_coin.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
                self.screen.blit(scaled_coin, coin_rect)
                
                # Enhanced countdown or next action text
                if result_elapsed > 2000:  # After 2 seconds
                    if self.player_won_toss:
                        next_text = "Choose your side..."
                        next_alpha = int(150 + 105 * abs(math.sin(result_elapsed * 0.005)))
                        next_surf = self.main_font_medium.render(next_text, True, (255, 255, 255))
                        next_surf.set_alpha(next_alpha)
                        next_rect = next_surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT - 100))
                        self.screen.blit(next_surf, next_rect)
                
                # Wait a bit then move to side selection if won
                if result_elapsed > 3500:  # After 3.5 seconds
                    if self.player_won_toss:
                        toss_state = "CHOOSING_SIDE"
                    else:
                        # AI chooses side
                        self.player_chose_side = random.choice(["left", "right"])
                        toss_state = "FINISHED"
            
            elif toss_state == "CHOOSING_SIDE":
                # Show side selection
                side_title_surf = self.main_font_large.render("CHOOSE YOUR SIDE", True, FIFA_ACCENT_COLOR)
                side_title_rect = side_title_surf.get_rect(center=(SCREEN_WIDTH//2, 200))
                self.screen.blit(side_title_surf, side_title_rect)
                
                left_text = "1. LEFT SIDE"
                right_text = "2. RIGHT SIDE"
                
                left_surf = self.main_font_medium.render(left_text, True, FIFA_TEXT_COLOR)
                right_surf = self.main_font_medium.render(right_text, True, FIFA_TEXT_COLOR)
                
                left_rect = left_surf.get_rect(center=(SCREEN_WIDTH//2, 300))
                right_rect = right_surf.get_rect(center=(SCREEN_WIDTH//2, 350))
                
                self.screen.blit(left_surf, left_rect)
                self.screen.blit(right_surf, right_rect)
                
                instruction_surf = self.main_font_small.render("Press 1 or 2 to select", True, FIFA_SUBTEXT_COLOR)
                instruction_rect = instruction_surf.get_rect(center=(SCREEN_WIDTH//2, 420))
                self.screen.blit(instruction_surf, instruction_rect)
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        # Apply side selection to game setup
        self.apply_side_selection()
        
        # Show side selection result
        self.show_side_selection_result()
    
    def apply_side_selection(self):
        """Apply the side selection to the game setup"""
        if self.player_chose_side == "left":
            # Player plays on left side (Team A positions)
            # Keep current setup as is
            pass
        elif self.player_chose_side == "right":
            # Player plays on right side (Team B positions)
            # Swap player positions and update game references
            for player in self.players:
                if player.is_user:
                    # Move user player to right side positions
                    if player.role == "ATTACKER":
                        player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.65, SCREEN_HEIGHT * 0.5)
                    elif player.role == "DEFENDER":
                        player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.8, SCREEN_HEIGHT * 0.3)
                    else:
                        player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.8, SCREEN_HEIGHT * 0.7)
                else:
                    # Move AI players to left side positions
                    if player.role == "ATTACKER":
                        player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.35, SCREEN_HEIGHT * 0.5)
                    elif player.role == "DEFENDER":
                        player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.2, SCREEN_HEIGHT * 0.3)
                    else:
                        player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.2, SCREEN_HEIGHT * 0.7)
                
                # Update player rectangles
                player.rect.center = player.pos
            
            # Update user player reference
            for player in self.players:
                if player.is_user:
                    self.user_player = player
                    break
            
            # Update secondary player reference
            self.update_secondary_indicator()
            
            # Reset ball position
            self.ball.reset()
        else:
            # AI chose the side - apply AI's choice
            ai_side = random.choice(["left", "right"])
            if ai_side == "right":
                # AI chose right side, so player gets left side
                pass  # Keep current setup
            else:
                # AI chose left side, so player gets right side
                for player in self.players:
                    if player.is_user:
                        # Move user player to right side positions
                        if player.role == "ATTACKER":
                            player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.65, SCREEN_HEIGHT * 0.5)
                        elif player.role == "DEFENDER":
                            player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.8, SCREEN_HEIGHT * 0.3)
                        else:
                            player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.8, SCREEN_HEIGHT * 0.7)
                    else:
                        # Move AI players to left side positions
                        if player.role == "ATTACKER":
                            player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.35, SCREEN_HEIGHT * 0.5)
                        elif player.role == "DEFENDER":
                            player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.2, SCREEN_HEIGHT * 0.3)
                        else:
                            player.pos = pygame.math.Vector2(SCREEN_WIDTH * 0.2, SCREEN_HEIGHT * 0.7)
                    
                    # Update player rectangles
                    player.rect.center = player.pos
                
                # Update user player reference
                for player in self.players:
                    if player.is_user:
                        self.user_player = player
                        break
                
                # Update secondary player reference
                self.update_secondary_indicator()
                
                # Reset ball position
                self.ball.reset()
        
    
    def show_side_selection_result(self):
        """Show the result of side selection with animation"""
        duration = 2000  # 2 seconds
        start_time = pygame.time.get_ticks()
        
        while pygame.time.get_ticks() - start_time < duration:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
            
            elapsed = pygame.time.get_ticks() - start_time
            progress = elapsed / duration
            
            # Draw FIFA-style background
            self.draw_fifa_background()
            
            # Animated title
            title_alpha = int(255 * min(1, progress * 3))
            title_surf = self.main_font_large.render("SIDE SELECTED!", True, FIFA_ACCENT_COLOR)
            title_surf.set_alpha(title_alpha)
            title_rect = title_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 100))
            self.screen.blit(title_surf, title_rect)
            
            # Show selected side with animation
            if self.player_chose_side:
                side_text = f"You chose: {self.player_chose_side.upper()} SIDE"
            else:
                side_text = "AI chose the side"
            side_alpha = int(255 * min(1, (progress - 0.3) * 3))
            side_surf = self.main_font_medium.render(side_text, True, FIFA_TEXT_COLOR)
            side_surf.set_alpha(side_alpha)
            side_rect = side_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
            self.screen.blit(side_surf, side_rect)
            
            # Show field preview
            if progress > 0.5:
                preview_alpha = int(255 * min(1, (progress - 0.5) * 4))
                
                # Draw mini field preview
                field_width = 400
                field_height = 200
                field_x = (SCREEN_WIDTH - field_width) // 2
                field_y = SCREEN_HEIGHT // 2 + 20
                
                # Field background
                field_surf = pygame.Surface((field_width, field_height), pygame.SRCALPHA)
                field_surf.fill((60, 180, 100, preview_alpha))
                
                # Field lines
                line_color = (255, 255, 255, preview_alpha)
                pygame.draw.rect(field_surf, line_color, (0, 0, field_width, field_height), 3)
                pygame.draw.line(field_surf, line_color, (field_width // 2, 0), (field_width // 2, field_height), 3)
                pygame.draw.circle(field_surf, line_color, (field_width // 2, field_height // 2), 30, 3)
                
                # Player positions
                if self.player_chose_side == "left":
                    # User on left (red), AI on right (blue)
                    pygame.draw.circle(field_surf, (255, 0, 0, preview_alpha), (field_width // 4, field_height // 2), 8)
                    pygame.draw.circle(field_surf, (0, 0, 255, preview_alpha), (3 * field_width // 4, field_height // 2), 8)
                elif self.player_chose_side == "right":
                    # User on right (red), AI on left (blue)
                    pygame.draw.circle(field_surf, (0, 0, 255, preview_alpha), (field_width // 4, field_height // 2), 8)
                    pygame.draw.circle(field_surf, (255, 0, 0, preview_alpha), (3 * field_width // 4, field_height // 2), 8)
                else:
                    # AI chose - show default positions
                    pygame.draw.circle(field_surf, (0, 0, 255, preview_alpha), (field_width // 4, field_height // 2), 8)
                    pygame.draw.circle(field_surf, (255, 0, 0, preview_alpha), (3 * field_width // 4, field_height // 2), 8)
                
                self.screen.blit(field_surf, (field_x, field_y))
                
                # Position labels
                label_alpha = int(200 * min(1, (progress - 0.6) * 5))
                if self.player_chose_side == "left":
                    left_label = "YOU"
                    right_label = "AI"
                elif self.player_chose_side == "right":
                    left_label = "AI"
                    right_label = "YOU"
                else:
                    left_label = "AI"
                    right_label = "YOU"
                
                left_surf = self.main_font_small.render(left_label, True, FIFA_TEXT_COLOR)
                left_surf.set_alpha(label_alpha)
                left_rect = left_surf.get_rect(center=(field_x + field_width // 4, field_y + field_height + 20))
                self.screen.blit(left_surf, left_rect)
                
                right_surf = self.main_font_small.render(right_label, True, FIFA_TEXT_COLOR)
                right_surf.set_alpha(label_alpha)
                right_rect = right_surf.get_rect(center=(field_x + 3 * field_width // 4, field_y + field_height + 20))
                self.screen.blit(right_surf, right_rect)
            
            # Animated particles
            particle_count = 10
            for i in range(particle_count):
                angle = (elapsed * 0.001 + i * 36) % 360
                radius = 100 + 30 * abs(math.sin(elapsed * 0.002 + i))
                x = SCREEN_WIDTH // 2 + radius * math.cos(math.radians(angle))
                y = SCREEN_HEIGHT // 2 + radius * math.sin(math.radians(angle))
                
                particle_alpha = int(100 + 155 * abs(math.sin(elapsed * 0.003 + i)))
                particle_surf = pygame.Surface((4, 4), pygame.SRCALPHA)
                pygame.draw.circle(particle_surf, (255, 215, 0, particle_alpha), (2, 2), 2)
                self.screen.blit(particle_surf, (x - 2, y - 2))
            
            pygame.display.flip()
            self.clock.tick(FPS)
    
    def run_faceoff_screen(self):
        # Enhanced faceoff screen with dramatic effects
        team_a_name = "RED"
        team_b_name = self.settings.get("player_name", "PLAYER").upper()
        duration = 4000  # 4 seconds for more dramatic effect
        start_time = pygame.time.get_ticks()
        center_y = SCREEN_HEIGHT // 2
        
        # Enhanced animation variables
        team_a_entered = False
        team_b_entered = False
        vs_entered = False
        
        while pygame.time.get_ticks() - start_time < duration:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
            
            elapsed = pygame.time.get_ticks() - start_time
            t = min(1, elapsed / 1000)
            
            # Enhanced gradient background with animated colors (same as loading screen)
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                # Animate background colors
                time_factor = math.sin(elapsed * 0.001) * 0.1
                r = int((15 + time_factor * 10) * (1 - ratio * 0.5))
                g = int((20 + time_factor * 15) * (1 - ratio * 0.5))
                b = int((40 + time_factor * 20) * (1 - ratio * 0.5))
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
            
            # Enhanced wave/ripple background animation (same as loading screen)
            wave_count = 6
            for wave in range(wave_count):
                # Create expanding circles/waves with enhanced effects
                wave_radius = (elapsed * 0.25 + wave * 80) % 500
                wave_alpha = max(0, min(255, 255 - (wave_radius / 500) * 255))
                
                if wave_alpha > 15:
                    wave_surf = pygame.Surface((wave_radius * 2, wave_radius * 2), pygame.SRCALPHA)
                    # Use blue and yellow colors for waves
                    if wave % 2 == 0:
                        wave_color = (0, 150, 255)  # Blue
                    else:
                        wave_color = (255, 215, 0)  # Yellow
                    alpha_value = int(wave_alpha * 0.4)
                    alpha_value = max(0, min(255, alpha_value))
                    pygame.draw.circle(wave_surf, (*wave_color, alpha_value), 
                                     (wave_radius, wave_radius), wave_radius, 4)
                    
                    wave_x = SCREEN_WIDTH // 2 - wave_radius
                    wave_y = SCREEN_HEIGHT // 2 - wave_radius
                    self.screen.blit(wave_surf, (wave_x, wave_y))
            
            # Enhanced floating geometric shapes (same as loading screen)
            shape_count = 12
            for i in range(shape_count):
                angle = (elapsed * 0.0008 + i * 0.6) % (2 * math.pi)
                distance = 180 + 70 * math.sin(elapsed * 0.0015 + i)
                x = SCREEN_WIDTH // 2 + distance * math.cos(angle)
                y = SCREEN_HEIGHT // 2 + distance * math.sin(angle)
                
                # Different shapes based on index with enhanced variety
                shape_type = i % 4
                size = 10 + 6 * math.sin(elapsed * 0.002 + i)
                alpha = int(60 + 140 * abs(math.sin(elapsed * 0.003 + i)))
                
                shape_surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                
                # Different colors for different shapes
                if shape_type == 0:  # Circle
                    color = (0, 200, 255, alpha)
                    pygame.draw.circle(shape_surf, color, (size, size), size)
                elif shape_type == 1:  # Square
                    color = (255, 215, 0, alpha)
                    pygame.draw.rect(shape_surf, color, (0, 0, size * 2, size * 2))
                elif shape_type == 2:  # Triangle
                    color = (255, 100, 100, alpha)
                    points = [(size, 0), (0, size * 2), (size * 2, size * 2)]
                    pygame.draw.polygon(shape_surf, color, points)
                else:  # Diamond
                    color = (100, 255, 100, alpha)
                    points = [(size, 0), (size * 2, size), (size, size * 2), (0, size)]
                    pygame.draw.polygon(shape_surf, color, points)
                
                self.screen.blit(shape_surf, (x - size, y - size))
            
            # Team A (left side) with enhanced animations
            team_a_t = min(1, (elapsed - 500) / 800)  # Team A enters after 0.5 seconds
            if team_a_t > 0:
                team_a_entered = True
                name_a_alpha = int(255 * team_a_t)
                name_a_scale = 1.0 + 0.15 * abs(math.sin(elapsed * 0.004))
                
                # Enhanced Team A logo with glow
                if self.settings.get("logos"):
                    ai_logo_idx = self.settings["logos"]["ai"][0]
                    ai_logo_img = pygame.image.load(LOGO_FILES[ai_logo_idx]).convert_alpha()
                    ai_logo_img = pygame.transform.smoothscale(ai_logo_img, (90, 90))
                    ai_logo_rect = ai_logo_img.get_rect(center=(SCREEN_WIDTH//2 - 220, center_y + 30))
                    ai_logo_img.set_alpha(name_a_alpha)
                    
                    # Logo glow effect
                    if name_a_alpha > 100:
                        glow_size = 40
                        glow_surf = pygame.Surface((ai_logo_img.get_width() + glow_size, ai_logo_img.get_height() + glow_size), pygame.SRCALPHA)
                        pygame.draw.ellipse(glow_surf, (255, 100, 100, int(name_a_alpha * 0.3)), glow_surf.get_rect())
                        glow_rect = glow_surf.get_rect(center=ai_logo_rect.center)
                        self.screen.blit(glow_surf, glow_rect)
                    
                    self.screen.blit(ai_logo_img, ai_logo_rect)
                
                # Enhanced Team A name with dramatic effect
                name_a_surf = self.main_font_large.render(team_a_name, True, TEAM_A_COLOR)
                name_a_surf = pygame.transform.scale(name_a_surf, 
                    (int(name_a_surf.get_width() * name_a_scale), int(name_a_surf.get_height() * name_a_scale)))
                name_a_surf.set_alpha(name_a_alpha)
                name_a_rect = name_a_surf.get_rect(center=(SCREEN_WIDTH//2 - 220, center_y - 50))
                
                # Enhanced glow effect
                if name_a_alpha > 100:
                    glow_surf = pygame.transform.scale(name_a_surf, 
                            (int(name_a_surf.get_width() * 1.2), int(name_a_surf.get_height() * 1.2)))
                    glow_surf.fill((0, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
                    glow_surf.set_alpha(int(80 * name_a_alpha / 255))
                    glow_rect = glow_surf.get_rect(center=name_a_rect.center)
                    self.screen.blit(glow_surf, glow_rect)
                
                self.screen.blit(name_a_surf, name_a_rect)
                
                # Team B (right side) with enhanced animations
                team_b_t = min(1, (elapsed - 1300) / 800)  # Team B enters after 1.3 seconds
                if team_b_t > 0:
                    team_b_entered = True
                    name_b_alpha = int(255 * team_b_t)
                    name_b_scale = 1.0 + 0.15 * abs(math.sin(elapsed * 0.004 + 1))
                    
                    # Enhanced Team B logo with glow
                    if self.settings.get("logos"):
                        user_logo_idx = self.settings["logos"]["user"]
                        user_logo_img = pygame.image.load(LOGO_FILES[user_logo_idx]).convert_alpha()
                        user_logo_img = pygame.transform.smoothscale(user_logo_img, (90, 90))
                        user_logo_rect = user_logo_img.get_rect(center=(SCREEN_WIDTH//2 + 220, center_y + 30))
                        user_logo_img.set_alpha(name_b_alpha)
                        
                        # Logo glow effect
                        if name_b_alpha > 100:
                            glow_size = 40
                            glow_surf = pygame.Surface((user_logo_img.get_width() + glow_size, user_logo_img.get_height() + glow_size), pygame.SRCALPHA)
                            pygame.draw.ellipse(glow_surf, (100, 100, 255, int(name_b_alpha * 0.3)), glow_surf.get_rect())
                            glow_rect = glow_surf.get_rect(center=user_logo_rect.center)
                            self.screen.blit(glow_surf, glow_rect)
                        
                        self.screen.blit(user_logo_img, user_logo_rect)
                    
                    # Enhanced Team B name with dramatic effect
                    name_b_surf = self.main_font_large.render(team_b_name, True, TEAM_B_COLOR)
                    name_b_surf = pygame.transform.scale(name_b_surf, 
                        (int(name_b_surf.get_width() * name_b_scale), int(name_b_surf.get_height() * name_b_scale)))
                    name_b_surf.set_alpha(name_b_alpha)
                    name_b_rect = name_b_surf.get_rect(center=(SCREEN_WIDTH//2 + 220, center_y - 50))
                    
                    # Enhanced glow effect
                    if name_b_alpha > 100:
                        glow_surf = pygame.transform.scale(name_b_surf, 
                                (int(name_b_surf.get_width() * 1.2), int(name_b_surf.get_height() * 1.2)))
                        glow_surf.fill((0, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
                        glow_surf.set_alpha(int(80 * name_b_alpha / 255))
                        glow_rect = glow_surf.get_rect(center=name_b_rect.center)
                        self.screen.blit(glow_surf, glow_rect)
                    
                    self.screen.blit(name_b_surf, name_b_rect)
            
            # Enhanced VS text with dramatic animation
            vs_t = min(1, (elapsed - 2100) / 600)  # VS appears after both teams are shown
            if vs_t > 0 and team_a_entered and team_b_entered:
                vs_entered = True
                vs_alpha = int(255 * vs_t)
                vs_pulse = 1.0 + 0.25 * abs(math.sin(elapsed * 0.012))
                vs_glow = 1.0 + 0.4 * abs(math.sin(elapsed * 0.01))
                
                # Enhanced VS glow effect
                vs_glow_surf = self.main_font_huge.render("VS", True, (255, 255, 255))
                vs_glow_surf = pygame.transform.scale(vs_glow_surf, 
                    (int(vs_glow_surf.get_width() * vs_glow), int(vs_glow_surf.get_height() * vs_glow)))
                vs_glow_surf.set_alpha(int(vs_alpha * 0.4))
                vs_glow_rect = vs_glow_surf.get_rect(center=(SCREEN_WIDTH//2, center_y))
                self.screen.blit(vs_glow_surf, vs_glow_rect)
                
                # Main VS text with simple, safe color
                vs_color = (255, 215, 0)  # Simple gold color
                vs_surf = self.main_font_huge.render("VS", True, vs_color)
                vs_surf = pygame.transform.scale(vs_surf, 
                    (int(vs_surf.get_width() * vs_pulse), int(vs_surf.get_height() * vs_pulse)))
                vs_surf.set_alpha(vs_alpha)
                vs_rect = vs_surf.get_rect(center=(SCREEN_WIDTH//2, center_y))
                self.screen.blit(vs_surf, vs_rect)
            
            # Enhanced animated separator lines
            if vs_entered:
                line_alpha = int(120 + 135 * abs(math.sin(elapsed * 0.004)))
                line_length = 180 + 70 * abs(math.sin(elapsed * 0.003))
                line_thickness = 4
                
                # Left line with team A color
                left_line_surf = pygame.Surface((line_length, line_thickness), pygame.SRCALPHA)
                pygame.draw.line(left_line_surf, (255, 100, 100, line_alpha), (0, line_thickness//2), (line_length, line_thickness//2), line_thickness)
                self.screen.blit(left_line_surf, (SCREEN_WIDTH//2 - line_length - 60, center_y + 100))
                
                # Right line with team B color
                right_line_surf = pygame.Surface((line_length, line_thickness), pygame.SRCALPHA)
                pygame.draw.line(right_line_surf, (100, 100, 255, line_alpha), (0, line_thickness//2), (line_length, line_thickness//2), line_thickness)
                self.screen.blit(right_line_surf, (SCREEN_WIDTH//2 + 60, center_y + 100))
            
            pygame.display.flip()
            self.clock.tick(FPS)

    def start_game(self):
        self.setup_field()
        self.run_toss_screen()
        self.run_faceoff_screen()
        # Game loop is now handled in the run() method

    def run_pause_menu(self):
        if self.settings["music_on"] and self.music_available: pygame.mixer.music.pause()
        is_paused = True
        while is_paused:
            for event in pygame.event.get():
                if event.type == pygame.QUIT: pygame.quit(); sys.exit()
                # Handle ESC key to resume
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if self.pause_start_time is not None:
                        paused_duration = pygame.time.get_ticks() - self.pause_start_time
                        self.total_paused_duration += paused_duration
                        self.match_start_time += paused_duration
                        self.pause_start_time = None
                    if self.settings["music_on"] and self.music_available: pygame.mixer.music.unpause()
                    is_paused = False; self.game_state = "PLAYING"
                # Handle name box events in player settings (no longer used)
                # Handle buttons based on current menu state
                if self.pause_menu_state == "main":
                    all_buttons = self.pause_buttons
                elif self.pause_menu_state == "game":
                    all_buttons = self.game_settings_buttons
                elif self.pause_menu_state == "audio":
                    all_buttons = self.audio_settings_buttons
                else:
                    all_buttons = self.pause_buttons
                for btn in all_buttons:
                    if btn.handle_event(event):
                        # Resume immediately if RESUME GAME is clicked
                        if self.pause_menu_state == "main" and btn.text == "RESUME GAME":
                            if self.pause_start_time is not None:
                                paused_duration = pygame.time.get_ticks() - self.pause_start_time
                                self.total_paused_duration += paused_duration
                                self.match_start_time += paused_duration
                                self.pause_start_time = None
                            if self.settings["music_on"] and self.music_available:
                                pygame.mixer.music.unpause()
                            is_paused = False
                            self.game_state = "PLAYING"
                        # Go to controls screen if HOW TO PLAY is clicked
                        if self.pause_menu_state == "main" and btn.text == "HOW TO PLAY":
                            self.game_state = "CONTROLS"
                            is_paused = False
            # Draw the game world in background
            self.draw_game_world(is_paused=True)
            # Draw FIFA-style overlay
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((*FIFA_BG_COLOR, 180))
            self.screen.blit(overlay, (0, 0))
            # Draw pause menu content
            self.draw_pause_menu()
            pygame.display.flip()
            self.clock.tick(FPS)
    def switch_player(self):
        if self.next_player_to_control and self.next_player_to_control != self.user_player:
            self.user_player.set_control(False); self.next_player_to_control.set_control(True); self.user_player = self.next_player_to_control; self.next_player_to_control = None
    def update_secondary_indicator(self):
        closest_teammate = None; min_dist = float('inf')
        for player in self.players:
            if player.team_id == self.user_player.team_id and not player.is_user:
                dist = player.pos.distance_to(self.ball.pos)
                if dist < min_dist: min_dist = dist; closest_teammate = player
        self.next_player_to_control = closest_teammate
    def pass_ball(self):
        closest_teammate = None; min_dist = float('inf')
        for player in self.players:
            if player.team_id == self.user_player.team_id and not player.is_user:
                dist = self.user_player.pos.distance_to(player.pos)
                if dist < min_dist and dist > 30: min_dist = dist; closest_teammate = player
        if closest_teammate:
            lead_pos = closest_teammate.pos + closest_teammate.vel * 5; direction = lead_pos - self.user_player.pos
            self.ball.kick(direction, PASS_STRENGTH, self.user_player.team_id)
            if self.settings['sfx_on'] and self.sounds['kick']: self.sounds['kick'].play()
    def check_timer(self):
        if self.game_state in ["PLAYING", "KICK_OFF"]:
            if (pygame.time.get_ticks() - self.match_start_time) / 1000 >= self.settings['match_time'] * 60:
                if self.settings['sfx_on'] and self.sounds['whistle']: self.sounds['whistle'].play()
                self.game_state = "GAME_OVER"
    def draw_pass_indicator(self):
        closest_teammate = None; min_dist = float('inf')
        for player in self.players:
            if player.team_id == self.user_player.team_id and not player.is_user:
                dist = self.user_player.pos.distance_to(player.pos)
                if dist < min_dist and dist > 30: min_dist = dist; closest_teammate = player
        if closest_teammate: pygame.draw.line(self.screen, (255, 255, 255, 150), self.user_player.pos, closest_teammate.pos, 3)
    def draw_secondary_indicator(self):
        if self.next_player_to_control:
            indicator_surface = pygame.Surface((32, 32), pygame.SRCALPHA); pygame.draw.circle(indicator_surface, (200, 200, 200, 100), (16, 16), 16)
            self.screen.blit(indicator_surface, (self.next_player_to_control.pos.x - 16, self.next_player_to_control.pos.y - 12))
    def draw_field(self):
        ground = self.settings.get("ground", "Classic")
        
        # Enhanced background with gradient - More visible field
        if ground == "Night":
            # Night gradient - Brighter for visibility
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                r = int(40 * (1 - ratio * 0.2))  # Brighter
                g = int(80 * (1 - ratio * 0.2))  # Brighter
                b = int(100 * (1 - ratio * 0.2))  # Brighter
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        elif ground == "Rainy":
            # Rainy gradient - More visible
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                r = int(80 * (1 - ratio * 0.1))  # Brighter
                g = int(120 * (1 - ratio * 0.1))  # Brighter
                b = int(120 * (1 - ratio * 0.1))  # Brighter
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        elif ground == "Retro":
            # Retro gradient - More vibrant
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                r = int(140 * (1 - ratio * 0.05))  # More vibrant
                g = int(200 * (1 - ratio * 0.05))  # More vibrant
                b = int(140 * (1 - ratio * 0.05))  # More vibrant
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        else:
            # Classic gradient - Much more visible
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                r = int(60 * (1 - ratio * 0.1))   # Brighter
                g = int(180 * (1 - ratio * 0.1))  # Brighter
                b = int(100 * (1 - ratio * 0.1))  # Brighter
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        
        # Enhanced vertical stripes with glow - More visible
        for i in range(0, SCREEN_WIDTH, 100):
            if ground == "Retro":
                color = (160, 220, 160) if (i // 100) % 2 == 0 else (140, 200, 140)  # Brighter
            else:
                color = (80, 200, 120)  # Much brighter than FIELD_COLOR_LIGHT
            
            # Add glow effect
            glow_surface = pygame.Surface((60, SCREEN_HEIGHT), pygame.SRCALPHA)
            for glow in range(3):
                alpha = 50 - glow * 15  # More visible glow
                glow_color = (*color, alpha)
                pygame.draw.rect(glow_surface, glow_color, (glow, glow, 54 - glow * 2, SCREEN_HEIGHT - glow * 2))
            self.screen.blit(glow_surface, (i - 5, 0))
            
            pygame.draw.rect(self.screen, color, (i, 0, 50, SCREEN_HEIGHT))
        
        # Enhanced diagonal grass pattern with animation - More visible
        if ground == "Night":
            grass_color = (80, 160, 160, 60)  # Brighter for night
        elif ground == "Rainy":
            grass_color = (100, 180, 140, 70)  # Brighter for rainy
        elif ground == "Retro":
            grass_color = (160, 220, 160, 80)  # Brighter for retro
        else:
            grass_color = (80, 200, 120, 70)  # Much brighter for classic
        
        grass_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        # Animated grass lines - More visible
        t = pygame.time.get_ticks() * 0.001
        for x in range(-SCREEN_HEIGHT, SCREEN_WIDTH, 20):  # Closer spacing
            offset = math.sin(t + x * 0.01) * 2
            pygame.draw.line(grass_surface, grass_color, (x + offset, 0), (x + SCREEN_HEIGHT + offset, SCREEN_HEIGHT), 4)  # Thicker lines
        
        self.screen.blit(grass_surface, (0, 0))
        
        # Enhanced field lines with glow - Much more visible
        line_glow_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        
        # Brighter line color
        bright_line_color = (255, 255, 255)  # Bright white lines
        
        # Glow for main field rectangle
        for glow in range(6):
            alpha = 60 - glow * 8  # More visible glow
            glow_color = (*bright_line_color, alpha)
            pygame.draw.rect(line_glow_surface, glow_color, (50 - glow, 50 - glow, SCREEN_WIDTH - 100 + glow * 2, SCREEN_HEIGHT - 100 + glow * 2), 4)  # Thicker lines
        
        # Glow for center line
        for glow in range(4):
            alpha = 50 - glow * 10  # More visible glow
            glow_color = (*bright_line_color, alpha)
            pygame.draw.line(line_glow_surface, glow_color, (SCREEN_WIDTH // 2 - glow, 50), (SCREEN_WIDTH // 2 - glow, SCREEN_HEIGHT - 50), 4)  # Thicker lines
            pygame.draw.line(line_glow_surface, glow_color, (SCREEN_WIDTH // 2 + glow, 50), (SCREEN_WIDTH // 2 + glow, SCREEN_HEIGHT - 50), 4)  # Thicker lines
        
        # Glow for center circle
        for glow in range(5):
            alpha = 40 - glow * 6  # More visible glow
            glow_color = (*bright_line_color, alpha)
            pygame.draw.circle(line_glow_surface, glow_color, (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2), 80 + glow, 4)  # Thicker lines
        
        self.screen.blit(line_glow_surface, (0, 0))
        
        # Main field lines - Much thicker and brighter
        pygame.draw.rect(self.screen, bright_line_color, (50, 50, SCREEN_WIDTH - 100, SCREEN_HEIGHT - 100), 5)  # Thicker
        pygame.draw.line(self.screen, bright_line_color, (SCREEN_WIDTH // 2, 50), (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50), 5)  # Thicker
        pygame.draw.circle(self.screen, bright_line_color, (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2), 80, 5)  # Thicker

        # --- Realistic Penalty Area, 6-yard Box, D, and Spots ---
        penalty_box_w = 120
        penalty_box_h = 320
        goal_area_w = 50
        goal_area_h = 140
        d_radius = 60
        spot_radius = 4
        # Left penalty area (Team A)
        penalty_box_left = pygame.Rect(50, SCREEN_HEIGHT//2 - penalty_box_h//2, penalty_box_w, penalty_box_h)
        goal_area_left = pygame.Rect(50, SCREEN_HEIGHT//2 - goal_area_h//2, goal_area_w, goal_area_h)
        pygame.draw.rect(self.screen, LINE_COLOR, penalty_box_left, 3)
        pygame.draw.rect(self.screen, LINE_COLOR, goal_area_left, 3)
        # Penalty spot (left)
        penalty_spot_left = (50 + 12, SCREEN_HEIGHT//2)
        pygame.draw.circle(self.screen, LINE_COLOR, penalty_spot_left, spot_radius)
        # D arc (left)
        d_center_left = (50 + penalty_box_w + 1, SCREEN_HEIGHT//2)
        pygame.draw.arc(self.screen, LINE_COLOR, (d_center_left[0] - d_radius, d_center_left[1] - d_radius, d_radius*2, d_radius*2), math.radians(225), math.radians(135), 3)
        # Right penalty area (Team B)
        penalty_box_right = pygame.Rect(SCREEN_WIDTH - 50 - penalty_box_w, SCREEN_HEIGHT//2 - penalty_box_h//2, penalty_box_w, penalty_box_h)
        goal_area_right = pygame.Rect(SCREEN_WIDTH - 50 - goal_area_w, SCREEN_HEIGHT//2 - goal_area_h//2, goal_area_w, goal_area_h)
        pygame.draw.rect(self.screen, LINE_COLOR, penalty_box_right, 3)
        pygame.draw.rect(self.screen, LINE_COLOR, goal_area_right, 3)
        # Penalty spot (right)
        penalty_spot_right = (SCREEN_WIDTH - 50 - 12, SCREEN_HEIGHT//2)
        pygame.draw.circle(self.screen, LINE_COLOR, penalty_spot_right, spot_radius)
        # D arc (right)
        d_center_right = (SCREEN_WIDTH - 50 - penalty_box_w - 1, SCREEN_HEIGHT//2)
        pygame.draw.arc(self.screen, LINE_COLOR, (d_center_right[0] - d_radius, d_center_right[1] - d_radius, d_radius*2, d_radius*2), math.radians(45), math.radians(-45), 3)
        # Center spot
        pygame.draw.circle(self.screen, LINE_COLOR, (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2), spot_radius)

        # Enhanced animated corner flags with glow
        flag_height = 38
        flag_pole_color = (180, 180, 180)
        flag_color = (255, 215, 0)
        t = pygame.time.get_ticks() / 400.0
        for (x, y, dx, dy) in [
            (50, 50, 1, 1),
            (SCREEN_WIDTH - 50, 50, -1, 1),
            (50, SCREEN_HEIGHT - 50, 1, -1),
            (SCREEN_WIDTH - 50, SCREEN_HEIGHT - 50, -1, -1)
        ]:
            # Draw pole with shadow
            pygame.draw.line(self.screen, (100, 100, 100), (x + 1, y + 1), (x + 1, y + flag_height * dy + 1), 4)
            pygame.draw.line(self.screen, flag_pole_color, (x, y), (x, y + flag_height * dy), 4)
            
            # Animate flag tip with enhanced wave
            wave = 8 * math.sin(t + x + y)
            flag_tip = (x + dx * (18 + wave), y + dy * 12)
            flag_base = (x, y + dy * 10)
            flag_mid = (x + dx * 10, y + dy * 6)
            
            # Flag glow effect
            flag_glow_surface = pygame.Surface((40, 20), pygame.SRCALPHA)
            pygame.draw.polygon(flag_glow_surface, (*flag_color, 50), [flag_base, flag_mid, flag_tip])
            self.screen.blit(flag_glow_surface, (x - 20, y - 10))
            
            # Main flag
            pygame.draw.polygon(self.screen, flag_color, [flag_base, flag_mid, flag_tip])
            
            # Flag highlight
            highlight_tip = (x + dx * (16 + wave), y + dy * 10)
            highlight_base = (x + dx * 2, y + dy * 8)
            highlight_mid = (x + dx * 8, y + dy * 4)
            pygame.draw.polygon(self.screen, (255, 255, 200), [highlight_base, highlight_mid, highlight_tip])
        
        # Dynamic lighting effects based on ground type
        if ground == "Night":
            # Night lighting with stars
            star_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            for star in range(20):
                star_x = (star * 12345) % SCREEN_WIDTH
                star_y = (star * 6789) % 100
                star_alpha = int(100 + 155 * abs(math.sin(t * 2 + star)))
                pygame.draw.circle(star_surface, (255, 255, 255, star_alpha), (star_x, star_y), 1)
            self.screen.blit(star_surface, (0, 0))
            
            # Moon glow
            moon_surface = pygame.Surface((100, 100), pygame.SRCALPHA)
            for glow in range(5):
                alpha = 20 - glow * 4
                pygame.draw.circle(moon_surface, (255, 255, 255, alpha), (50, 50), 30 + glow * 5)
            self.screen.blit(moon_surface, (SCREEN_WIDTH - 120, 20))
        
        elif ground == "Rainy":
            # Rain effect
            rain_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            for drop in range(50):
                drop_x = (drop * 23456) % SCREEN_WIDTH
                drop_y = (drop * 789 + t * 200) % SCREEN_HEIGHT
                drop_length = 8 + 4 * abs(math.sin(t + drop))
                pygame.draw.line(rain_surface, (150, 200, 255, 100), 
                               (drop_x, drop_y), (drop_x - 2, drop_y + drop_length), 2)
            self.screen.blit(rain_surface, (0, 0))
            
            # Cloud effects
            cloud_surface = pygame.Surface((SCREEN_WIDTH, 100), pygame.SRCALPHA)
            for cloud in range(3):
                cloud_x = (cloud * 300 + t * 20) % (SCREEN_WIDTH + 200) - 100
                cloud_y = 20 + cloud * 20
                for puff in range(5):
                    puff_x = cloud_x + puff * 15
                    puff_y = cloud_y + abs(math.sin(t + puff) * 5)
                    pygame.draw.circle(cloud_surface, (200, 200, 200, 80), (puff_x, puff_y), 15)
            self.screen.blit(cloud_surface, (0, 0))
    def draw_kick_indicator(self):
        mouse_pos = pygame.math.Vector2(pygame.mouse.get_pos())
        direction = mouse_pos - self.user_player.pos
        
        if direction.length() > 10:
            strength_ratio = min(1, direction.length() / 250)
            end_pos = self.user_player.pos + direction.normalize() * (30 + strength_ratio * 60)
            
            # Enhanced kick indicator with glow effect
            indicator_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            
            # Color gradient based on strength
            base_color = pygame.Color(173, 216, 230)
            max_color = pygame.Color(255, 255, 255)
            color = base_color.lerp(max_color, strength_ratio)
            
            # Convert pygame.Color to RGB tuple
            color_rgb = (color.r, color.g, color.b)
            
            # Outer glow effect
            for glow in range(4):
                glow_alpha = 80 - glow * 15
                # Create glow surface for this layer
                glow_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                glow_color = (*color_rgb, glow_alpha)
                glow_start = self.user_player.pos + direction * (glow * 2)
                glow_end = end_pos + direction * (glow * 2)
                pygame.draw.line(glow_surface, glow_color, glow_start, glow_end, int(7 + strength_ratio * 8 - glow * 2))
                indicator_surface.blit(glow_surface, (0, 0))
            
            # Main indicator line
            line_width = int(3 + strength_ratio * 6)
            main_line_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.line(main_line_surface, (*color_rgb, 200), self.user_player.pos, end_pos, line_width)
            indicator_surface.blit(main_line_surface, (0, 0))
            
            # Animated arrow tip
            arrow_tip = end_pos
            arrow_size = 10 + 4 * abs(math.sin(pygame.time.get_ticks() * 0.01))
            
            # Arrow perpendicular to direction
            perp = pygame.math.Vector2(-direction.y, direction.x)
            arrow_left = arrow_tip - direction * arrow_size + perp * arrow_size
            arrow_right = arrow_tip - direction * arrow_size - perp * arrow_size
            
            # Draw arrow with glow
            for glow in range(2):
                glow_alpha = 150 - glow * 50
                glow_color = (*color_rgb, glow_alpha)
                pygame.draw.polygon(indicator_surface, glow_color, [arrow_tip, arrow_left, arrow_right])
            
            pygame.draw.polygon(indicator_surface, (*color_rgb, 200), [arrow_tip, arrow_left, arrow_right])
            
            self.screen.blit(indicator_surface, (0, 0))
    def draw_goals_front(self):
        """Draw the improved goal posts with realistic graphics, aligned with the field edge"""
        # Draw left goal (Team A)
        goal_a_pos = (self.goal_a_rect.x - 15, self.goal_a_rect.y - 15)
        self.screen.blit(self.goal_a_image, goal_a_pos)
        
        # Draw right goal (Team B)
        goal_b_pos = (self.goal_b_rect.x - 15, self.goal_b_rect.y - 15)
        self.screen.blit(self.goal_b_image, goal_b_pos)
    def draw_goal_splash(self):
        if self.goal_flash_info['alpha'] > 0:
            self.goal_flash_info['alpha'] -= 10; flash_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            flash_surface.fill((*self.goal_flash_info['color'], self.goal_flash_info['alpha'])); self.screen.blit(flash_surface, (0,0))
    def run_game_over_penalty(self):
        if self.penalty_score['player'] > self.penalty_score['ai']: 
            winner_text = f"{self.settings['player_name']} WINS!"
            winner_color = TEAM_B_COLOR
        elif self.penalty_score['player'] < self.penalty_score['ai']: 
            winner_text = "AI WINS!"
            winner_color = TEAM_A_COLOR
        else: 
            winner_text = "SHOOTOUT IS A DRAW!"
            winner_color = FIFA_ACCENT_COLOR
            
        restart_button = Button(SCREEN_WIDTH/2 - 100, 500, 200, 50, "NEW GAME", self.main_font_medium, on_click=self.start_new_game, style="fifa", game=self)
        leaderboard_button = Button(SCREEN_WIDTH/2 - 100, 570, 200, 50, "LEADERBOARD", self.main_font_medium, on_click=self.go_to_leaderboard, style="fifa", game=self)
        
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT: pygame.quit(); sys.exit()
                if restart_button.handle_event(event):
                    if self.settings["music_on"] and self.music_available: pygame.mixer.music.play(-1)
                    self.game_state = "PRE_GAME_TRANSITION"; return
                if leaderboard_button.handle_event(event):
                    self.game_state = "LEADERBOARD"; return
            
            # Draw FIFA-style background
            self.draw_fifa_background()
            
            # Draw title
            title_surf = self.main_font_huge.render("SHOOTOUT OVER!", True, FIFA_TEXT_COLOR)
            self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH/2, 100)))
            
            # Draw final score
            score_text = f"{self.penalty_score['player']} - {self.penalty_score['ai']}"
            score_surf = self.main_font_huge.render(score_text, True, FIFA_TEXT_COLOR)
            self.screen.blit(score_surf, score_surf.get_rect(center=(SCREEN_WIDTH/2, 200)))
            
            # Draw winner
            winner_surf = self.main_font_large.render(winner_text, True, winner_color)
            self.screen.blit(winner_surf, winner_surf.get_rect(center=(SCREEN_WIDTH/2, 300)))
            
            # Draw subtitle
            subtitle_surf = self.main_font_medium.render("PENALTY SHOOTOUT COMPLETE", True, FIFA_ACCENT_COLOR)
            self.screen.blit(subtitle_surf, subtitle_surf.get_rect(center=(SCREEN_WIDTH/2, 380)))
            
            restart_button.draw(self.screen)
            leaderboard_button.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(FPS)
    def run_penalty_intro_animation(self):
        DURATION = 2500  # milliseconds
        start_time = pygame.time.get_ticks()
        
        while pygame.time.get_ticks() - start_time < DURATION:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
            
            t = (pygame.time.get_ticks() - start_time) / DURATION
            elapsed = pygame.time.get_ticks() - start_time
            
            # Enhanced flashing background with gradient
            flash_intensity = abs(math.sin(t * 8))
            bg_r = int(20 + 80 * flash_intensity)
            bg_g = int(10 + 40 * abs(math.cos(t * 6)))
            bg_b = int(40 + 100 * abs(math.sin(t * 4)))
            
            # Gradient background
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                r = int(bg_r * (1 - ratio * 0.3))
                g = int(bg_g * (1 - ratio * 0.3))
                b = int(bg_b * (1 - ratio * 0.3))
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
            
            # Animated lightning effects
            lightning_count = 5
            for i in range(lightning_count):
                lightning_alpha = int(100 * abs(math.sin(elapsed * 0.01 + i)))
                if lightning_alpha > 20:
                    lightning_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                    lightning_points = [
                        (random.randint(0, SCREEN_WIDTH), 0),
                        (random.randint(0, SCREEN_WIDTH), SCREEN_HEIGHT)
                    ]
                    pygame.draw.line(lightning_surf, (255, 255, 255, lightning_alpha), 
                                   lightning_points[0], lightning_points[1], 3)
                    self.screen.blit(lightning_surf, (0, 0))
            
            # Enhanced text with multiple effects
            text_scale = 1.0 + 0.8 * abs(math.sin(t * math.pi * 2))
            text_alpha = int(255 * (1 - t * 0.2))
            
            # Text glow effect
            glow_surf = self.main_font_huge.render("PENALTY SHOOTOUT!", True, (255, 255, 255))
            glow_surf = pygame.transform.smoothscale_by(glow_surf, text_scale * 1.2)
            glow_surf.set_alpha(int(text_alpha * 0.3))
            glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH // 2 + 3, SCREEN_HEIGHT // 2 + 3))
            self.screen.blit(glow_surf, glow_rect)
            
            # Main text
            text_surf = self.main_font_huge.render("PENALTY SHOOTOUT!", True, (255, 215, 0))
            text_surf = pygame.transform.smoothscale_by(text_surf, text_scale)
            text_surf.set_alpha(text_alpha)
            text_rect = text_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            self.screen.blit(text_surf, text_rect)
            
            # Animated particles around text
            particle_count = 15
            for i in range(particle_count):
                angle = (elapsed * 0.002 + i * 0.4) % (2 * math.pi)
                radius = 150 + 50 * abs(math.sin(elapsed * 0.003 + i))
                x = SCREEN_WIDTH // 2 + radius * math.cos(angle)
                y = SCREEN_HEIGHT // 2 + radius * math.sin(angle)
                
                particle_alpha = int(150 + 105 * abs(math.sin(elapsed * 0.005 + i)))
                particle_surf = pygame.Surface((4, 4), pygame.SRCALPHA)
                pygame.draw.circle(particle_surf, (255, 215, 0, particle_alpha), (2, 2), 2)
                self.screen.blit(particle_surf, (x - 2, y - 2))
            
            # Pulsing border effect
            border_alpha = int(100 + 155 * abs(math.sin(elapsed * 0.008)))
            border_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(border_surf, (255, 215, 0, border_alpha), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT), 8)
            self.screen.blit(border_surf, (0, 0))
            
            pygame.display.flip()
            self.clock.tick(FPS)
    def run_logo_presentation(self):
        # Load logo image
        logo_path = "creditor academy logo.png"
        if not os.path.exists(logo_path):
            self.game_state = "PRE_GAME_TRANSITION"
            return
        logo_img = pygame.image.load(logo_path).convert_alpha()
        # Scale logo to fit nicely
        logo_width = 400
        logo_height = int(logo_img.get_height() * (logo_width / logo_img.get_width()))
        logo_img = pygame.transform.smoothscale(logo_img, (logo_width, logo_height))
        center_x = SCREEN_WIDTH // 2
        center_y = SCREEN_HEIGHT // 2 - 40
        fade_in_duration = 1200
        display_duration = 1000
        total_duration = fade_in_duration + display_duration
        start_time = pygame.time.get_ticks()
        font = self.main_font_large if hasattr(self, 'main_font_large') else pygame.font.SysFont("Arial", 48)
        sub_font = self.main_font_medium if hasattr(self, 'main_font_medium') else pygame.font.SysFont("Arial", 32)
        presented_text = "presented by"
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
            now = pygame.time.get_ticks()
            t = now - start_time
            if t > total_duration:
                running = False
                break
            # Fade in
            alpha = min(255, int(255 * (t / fade_in_duration))) if t < fade_in_duration else 255
            self.screen.fill((245, 247, 250))
            # Draw logo
            logo_surf = logo_img.copy()
            logo_surf.set_alpha(alpha)
            self.screen.blit(logo_surf, logo_surf.get_rect(center=(center_x, center_y)))
            # Draw 'presented by' text
            text_surf = sub_font.render(presented_text, True, (80, 120, 180))
            text_surf.set_alpha(alpha)
            self.screen.blit(text_surf, text_surf.get_rect(center=(center_x, center_y + logo_height // 2 + 40)))
            pygame.display.flip()
            self.clock.tick(FPS)
        self.game_state = "PRE_GAME_TRANSITION"

    def run(self):
        while True:
            if self.game_state == "LOGO_PRESENTATION":
                self.run_logo_presentation()
            elif self.game_state == "CONTROLS":
                self.run_controls_screen()
            elif self.game_state == "LEADERBOARD":
                self.run_leaderboard_screen()
            elif self.game_state == "PRE_GAME_TRANSITION":
                self.run_transition()
                # After transition, if logo not selected, show logo selection
                if self.settings["logos"] is None:
                    self.run_logo_selection_screen()
            elif self.game_state == "PENALTY_SHOOTOUT":
                self.run_penalty_shootout()
            elif self.game_state in ["PLAYING", "KICK_OFF", "GOAL_SCORED_PAUSE", "GOAL_VERIFICATION", "GOAL_DENIED"]:
                # Handle game loop for all game states
                self.handle_input()
                self.update_game_state()
                self.draw_game_world()
                self.clock.tick(FPS)
                
                # Check for game over
                if self.game_state == "GAME_OVER":
                    self.finalize_stats()
                    if self.score['B'] > self.score['A']: 
                        self.add_score_to_leaderboard()
                    self.run_game_over_stats()
            else:
                # If logo not selected, show logo selection before starting game
                if self.settings["logos"] is None:
                    self.run_logo_selection_screen()
                self.start_game()
    
    def draw_crowd(self, animate=False):
        # Draw simple 2D crowd visuals above and below the field with 3D parallax effect
        crowd_rows = 3
        crowd_cols = 28
        base_head_radius = 12
        base_body_height = 18
        y_offset_top = 18
        y_offset_bottom = SCREEN_HEIGHT - 50 + 18
        base_colors = [
            (220, 50, 50), (50, 50, 220), (255, 215, 0), (40, 180, 99), (255, 255, 255), (180, 80, 180)
        ]
        for row in range(crowd_rows):
            # 3D effect: back rows are smaller/darker, front rows are larger/brighter
            depth = (row + 1) / crowd_rows  # 0.33, 0.66, 1.0
            head_radius = int(base_head_radius * (0.7 + 0.5 * depth))
            body_height = int(base_body_height * (0.7 + 0.5 * depth))
            brightness = 0.6 + 0.4 * depth
            for col in range(crowd_cols):
                x_base = 50 + col * ((SCREEN_WIDTH - 100) // crowd_cols) + 10 * (row % 2)
                # Parallax/wave animation
                if animate:
                    wave = 8 * math.sin(pygame.time.get_ticks() / 220.0 + col + row)
                    x = int(x_base + wave * depth)
                else:
                    x = int(x_base)
                # Color with brightness for 3D effect
                base_color = base_colors[(col + row) % len(base_colors)]
                color = tuple(min(255, int(c * brightness)) for c in base_color)
                # Top crowd
                head_center = (x, int(y_offset_top + row * 22))
                pygame.draw.circle(self.screen, color, head_center, head_radius)
                pygame.draw.rect(self.screen, color, (head_center[0] - int(head_radius * 0.7), head_center[1] + head_radius, int(head_radius * 1.4), body_height))
                # Bottom crowd
                head_center_b = (x, int(y_offset_bottom + row * 22))
                pygame.draw.circle(self.screen, color, head_center_b, head_radius)
                pygame.draw.rect(self.screen, color, (head_center_b[0] - int(head_radius * 0.7), head_center_b[1] + head_radius, int(head_radius * 1.4), body_height))

    def ask_multiple_choice_question(self):
        # Pick a random question
        question = random.choice(self.quiz_questions)
        correct_answer = question['a']
        # Generate options (correct + 2 random wrong)
        all_answers = [q['a'] for q in self.quiz_questions if q['a'] != correct_answer]
        options = random.sample(all_answers, min(3, len(all_answers)))
        options.append(correct_answer)
        random.shuffle(options)
        # UI setup
        font = self.main_font_medium
        question_surf = font.render(question['q'], True, (255, 255, 255))
        option_buttons = []
        start_y = SCREEN_HEIGHT // 2 - 60
        for i, opt in enumerate(options):
            btn = Button(SCREEN_WIDTH // 2 - 150, start_y + i * 60, 300, 50, opt.capitalize(), font)
            option_buttons.append(btn)
        selected = None
        while selected is None:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                for btn in option_buttons:
                    if btn.handle_event(event):
                        selected = btn.text.lower().strip()
            self.screen.fill((20, 20, 40))
            self.screen.blit(question_surf, question_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 120)))
            for btn in option_buttons:
                btn.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(FPS)
        # Optionally, show feedback
        is_correct = (selected == correct_answer.lower().strip())
        feedback = "Correct!" if is_correct else f"Wrong! Answer: {correct_answer.capitalize()}"
        feedback_surf = font.render(feedback, True, (0,255,0) if is_correct else (255,0,0))
        self.screen.blit(feedback_surf, feedback_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 120)))
        pygame.display.flip()
        pygame.time.delay(1200)
        # Resume play

    def run_logo_selection_screen(self):
        # --- Enhanced Team Name Entry Section ---
        team_name = self.settings.get('player_name', '')
        font = self.main_font_large
        input_box = TextBox(SCREEN_WIDTH//2 - 200, SCREEN_HEIGHT//2 - 120, 400, 60, self.main_font_medium, style="fifa")
        input_box.text = team_name
        input_box.placeholder = "Enter your team name..."
        continue_button = Button(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT//2 - 40, 200, 55, "CONTINUE", self.main_font_medium, style="fifa")
        entering_name = True
        
        # Enhanced animation variables
        fade_in_start = pygame.time.get_ticks()
        fade_duration = 800
        
        while entering_name:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                input_box.handle_event(event)
                if continue_button.handle_event(event):
                    if input_box.text.strip():
                        team_name = input_box.text.strip()
                        entering_name = False
            
            elapsed = pygame.time.get_ticks() - fade_in_start
            fade_progress = min(1.0, elapsed / fade_duration)
            
            # Enhanced gradient background with animated colors (same as loading screen)
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                # Animate background colors
                time_factor = math.sin(pygame.time.get_ticks() * 0.001) * 0.1
                r = int((15 + time_factor * 10) * (1 - ratio * 0.5))
                g = int((20 + time_factor * 15) * (1 - ratio * 0.5))
                b = int((40 + time_factor * 20) * (1 - ratio * 0.5))
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
            
            # Enhanced wave/ripple background animation (same as loading screen)
            wave_count = 6
            for wave in range(wave_count):
                # Create expanding circles/waves with enhanced effects
                wave_radius = (pygame.time.get_ticks() * 0.25 + wave * 80) % 500
                wave_alpha = max(0, min(255, 255 - (wave_radius / 500) * 255))
                
                if wave_alpha > 15:
                    wave_surf = pygame.Surface((wave_radius * 2, wave_radius * 2), pygame.SRCALPHA)
                    # Use blue and yellow colors for waves
                    if wave % 2 == 0:
                        wave_color = (0, 150, 255)  # Blue
                    else:
                        wave_color = (255, 215, 0)  # Yellow
                    alpha_value = int(wave_alpha * 0.4)
                    alpha_value = max(0, min(255, alpha_value))
                    pygame.draw.circle(wave_surf, (*wave_color, alpha_value), 
                                     (wave_radius, wave_radius), wave_radius, 4)
                    
                    wave_x = SCREEN_WIDTH // 2 - wave_radius
                    wave_y = SCREEN_HEIGHT // 2 - wave_radius
                    self.screen.blit(wave_surf, (wave_x, wave_y))
            
            # Enhanced floating geometric shapes (same as loading screen)
            shape_count = 12
            for i in range(shape_count):
                angle = (pygame.time.get_ticks() * 0.0008 + i * 0.6) % (2 * math.pi)
                distance = 180 + 70 * math.sin(pygame.time.get_ticks() * 0.0015 + i)
                x = SCREEN_WIDTH // 2 + distance * math.cos(angle)
                y = SCREEN_HEIGHT // 2 + distance * math.sin(angle)
                
                # Different shapes based on index with enhanced variety
                shape_type = i % 4
                size = 10 + 6 * math.sin(pygame.time.get_ticks() * 0.002 + i)
                alpha = int(60 + 140 * abs(math.sin(pygame.time.get_ticks() * 0.003 + i)))
                
                shape_surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                
                # Different colors for different shapes
                if shape_type == 0:  # Circle
                    color = (0, 200, 255, alpha)
                    pygame.draw.circle(shape_surf, color, (size, size), size)
                elif shape_type == 1:  # Square
                    color = (255, 215, 0, alpha)
                    pygame.draw.rect(shape_surf, color, (0, 0, size * 2, size * 2))
                elif shape_type == 2:  # Triangle
                    color = (255, 100, 100, alpha)
                    points = [(size, 0), (0, size * 2), (size * 2, size * 2)]
                    pygame.draw.polygon(shape_surf, color, points)
                else:  # Diamond
                    color = (100, 255, 100, alpha)
                    points = [(size, 0), (size * 2, size), (size, size * 2), (0, size)]
                    pygame.draw.polygon(shape_surf, color, points)
                
                self.screen.blit(shape_surf, (x - size, y - size))
            
            # Enhanced title with animated glow
            title_text = "Create Your Team Name"
            title_alpha = int(255 * fade_progress)
            
            # Animated glow effect
            glow_intensity = 1.0 + 0.2 * abs(math.sin(pygame.time.get_ticks() * 0.003))
            glow_surf = font.render(title_text, True, (0, 0, 0))
            glow_surf = pygame.transform.scale(glow_surf, 
                (int(glow_surf.get_width() * glow_intensity), int(glow_surf.get_height() * glow_intensity)))
            glow_surf.set_alpha(int(50 * fade_progress))
            glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH//2 + 3, SCREEN_HEIGHT//2 - 180 + 3))
            self.screen.blit(glow_surf, glow_rect)
            
            title = font.render(title_text, True, (255, 255, 255))  # White color
            title.set_alpha(title_alpha)
            self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 180)))
            
            # Enhanced input box and button with fade-in
            input_box.draw(self.screen)
            continue_button.draw(self.screen)
            
            # Add subtle instruction text
            if fade_progress > 0.5:
                instruction_alpha = int(150 * (fade_progress - 0.5) * 2)
                instruction_surf = self.main_font_small.render("Choose a memorable name for your team!", True, (100, 120, 150))
                instruction_surf.set_alpha(instruction_alpha)
                instruction_rect = instruction_surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 80))
                self.screen.blit(instruction_surf, instruction_rect)
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        self.settings['player_name'] = team_name

        # --- Enhanced Logo Selection Section ---
        logo_imgs = [pygame.image.load(f).convert_alpha() for f in LOGO_FILES]
        logo_rects = []
        scale_base = 1.0
        scale_hover = 1.4  # Increased hover scale for better feedback
        logo_display_size = 220  # Larger logo size
        selected = None
        running = True
        
        # Logo selection animation variables
        logo_fade_start = pygame.time.get_ticks()
        logo_fade_duration = 1000
        
        while running:
            mouse_pos = pygame.mouse.get_pos()
            elapsed = pygame.time.get_ticks() - logo_fade_start
            fade_progress = min(1.0, elapsed / logo_fade_duration)
            
            # Enhanced gradient background with animated colors (same as loading screen)
            for y in range(SCREEN_HEIGHT):
                ratio = y / SCREEN_HEIGHT
                # Animate background colors
                time_factor = math.sin(pygame.time.get_ticks() * 0.001) * 0.1
                r = int((15 + time_factor * 10) * (1 - ratio * 0.5))
                g = int((20 + time_factor * 15) * (1 - ratio * 0.5))
                b = int((40 + time_factor * 20) * (1 - ratio * 0.5))
                pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
            
            # Enhanced wave/ripple background animation (same as loading screen)
            wave_count = 6
            for wave in range(wave_count):
                # Create expanding circles/waves with enhanced effects
                wave_radius = (pygame.time.get_ticks() * 0.25 + wave * 80) % 500
                wave_alpha = max(0, min(255, 255 - (wave_radius / 500) * 255))
                
                if wave_alpha > 15:
                    wave_surf = pygame.Surface((wave_radius * 2, wave_radius * 2), pygame.SRCALPHA)
                    # Use blue and yellow colors for waves
                    if wave % 2 == 0:
                        wave_color = (0, 150, 255)  # Blue
                    else:
                        wave_color = (255, 215, 0)  # Yellow
                    alpha_value = int(wave_alpha * 0.4)
                    alpha_value = max(0, min(255, alpha_value))
                    pygame.draw.circle(wave_surf, (*wave_color, alpha_value), 
                                     (wave_radius, wave_radius), wave_radius, 4)
                    
                    wave_x = SCREEN_WIDTH // 2 - wave_radius
                    wave_y = SCREEN_HEIGHT // 2 - wave_radius
                    self.screen.blit(wave_surf, (wave_x, wave_y))
            
            # Enhanced floating geometric shapes (same as loading screen)
            shape_count = 12
            for i in range(shape_count):
                angle = (pygame.time.get_ticks() * 0.0008 + i * 0.6) % (2 * math.pi)
                distance = 180 + 70 * math.sin(pygame.time.get_ticks() * 0.0015 + i)
                x = SCREEN_WIDTH // 2 + distance * math.cos(angle)
                y = SCREEN_HEIGHT // 2 + distance * math.sin(angle)
                
                # Different shapes based on index with enhanced variety
                shape_type = i % 4
                size = 10 + 6 * math.sin(pygame.time.get_ticks() * 0.002 + i)
                alpha = int(60 + 140 * abs(math.sin(pygame.time.get_ticks() * 0.003 + i)))
                
                shape_surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                
                # Different colors for different shapes
                if shape_type == 0:  # Circle
                    color = (0, 200, 255, alpha)
                    pygame.draw.circle(shape_surf, color, (size, size), size)
                elif shape_type == 1:  # Square
                    color = (255, 215, 0, alpha)
                    pygame.draw.rect(shape_surf, color, (0, 0, size * 2, size * 2))
                elif shape_type == 2:  # Triangle
                    color = (255, 100, 100, alpha)
                    points = [(size, 0), (0, size * 2), (size * 2, size * 2)]
                    pygame.draw.polygon(shape_surf, color, points)
                else:  # Diamond
                    color = (100, 255, 100, alpha)
                    points = [(size, 0), (size * 2, size), (size, size * 2), (0, size)]
                    pygame.draw.polygon(shape_surf, color, points)
                
                self.screen.blit(shape_surf, (x - size, y - size))
            
            # Enhanced title with animated glow
            title_text = "Select Your Team Logo"
            title_alpha = int(255 * fade_progress)
            
            # Animated glow effect
            glow_intensity = 1.0 + 0.15 * abs(math.sin(pygame.time.get_ticks() * 0.002))
            glow_surf = self.main_font_huge.render(title_text, True, (0, 0, 0))
            glow_surf = pygame.transform.scale(glow_surf, 
                (int(glow_surf.get_width() * glow_intensity), int(glow_surf.get_height() * glow_intensity)))
            glow_surf.set_alpha(int(60 * fade_progress))
            glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH//2 + 4, 80 + 4))
            self.screen.blit(glow_surf, glow_rect)
            
            title = self.main_font_huge.render(title_text, True, (255, 255, 255))  # White color
            title.set_alpha(title_alpha)
            self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH//2, 80)))
            
            # Draw logos with enhanced effects
            logo_rects.clear()
            total_width = 4 * logo_display_size + 3 * 90  # 4 logos, 90px gap for better spacing
            start_x = SCREEN_WIDTH//2 - total_width//2
            
            for i, img in enumerate(logo_imgs):
                x = start_x + i * (logo_display_size + 90)
                y = SCREEN_HEIGHT//2 - logo_display_size//2
                rect = pygame.Rect(x, y, logo_display_size, logo_display_size)
                hovered = rect.collidepoint(mouse_pos)
                scale = scale_hover if hovered else scale_base
                
                # Enhanced animation for all logos
                base_scale = scale_base + 0.02 * abs(math.sin(pygame.time.get_ticks() * 0.005 + i))
                if hovered:
                    scale = scale_hover + 0.08 * abs(math.sin(pygame.time.get_ticks() * 0.008))
                    # Add floating effect
                    y_offset = 5 * math.sin(pygame.time.get_ticks() * 0.01)
                else:
                    scale = base_scale
                    y_offset = 0
                
                scaled_img = pygame.transform.smoothscale(img, (int(logo_display_size*scale), int(logo_display_size*scale)))
                draw_rect = scaled_img.get_rect(center=(rect.centerx, rect.centery + y_offset))
                
                # Enhanced glow effect with different colors
                if hovered or (selected == i):
                    if hovered:
                        glow_size = 60
                        glow_alpha = 140
                        glow_color = (0, 200, 255, glow_alpha)
                    else:
                        glow_size = 45
                        glow_alpha = 100
                        glow_color = (255, 215, 0, glow_alpha)
                    
                    glow = pygame.Surface((draw_rect.width + glow_size, draw_rect.height + glow_size), pygame.SRCALPHA)
                    pygame.draw.ellipse(glow, glow_color, glow.get_rect())
                    self.screen.blit(glow, (draw_rect.x - glow_size//2, draw_rect.y - glow_size//2))
                    
                    # Additional selection indicator with animation
                    if selected == i:
                        ring_alpha = int(150 + 105 * abs(math.sin(pygame.time.get_ticks() * 0.005)))
                        selection_ring = pygame.Surface((draw_rect.width + 70, draw_rect.height + 70), pygame.SRCALPHA)
                        pygame.draw.ellipse(selection_ring, (255, 215, 0, ring_alpha), selection_ring.get_rect(), 5)
                        self.screen.blit(selection_ring, (draw_rect.x - 35, draw_rect.y - 35))
                
                # Enhanced logo shadow with depth
                shadow_surf = scaled_img.copy()
                shadow_surf.fill((0, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
                shadow_surf.set_alpha(60)
                self.screen.blit(shadow_surf, (draw_rect.x + 4, draw_rect.y + 4))
                
                # Add subtle border for better definition
                if hovered:
                    border_surf = pygame.Surface((draw_rect.width + 8, draw_rect.height + 8), pygame.SRCALPHA)
                    pygame.draw.ellipse(border_surf, (255, 255, 255, 80), border_surf.get_rect(), 3)
                    self.screen.blit(border_surf, (draw_rect.x - 4, draw_rect.y - 4))
                
                self.screen.blit(scaled_img, draw_rect)
                logo_rects.append(draw_rect)
            
            # Enhanced instructions with animation and better positioning
            instr_text = "Click a logo to select your team"
            instr_alpha = int(180 + 75 * abs(math.sin(pygame.time.get_ticks() * 0.002)))
            instr_surf = self.main_font_medium.render(instr_text, True, (100, 140, 200))
            instr_surf.set_alpha(instr_alpha)
            self.screen.blit(instr_surf, instr_surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + logo_display_size//2 + 100)))
            
            # Add subtle hint text
            hint_text = "Your choice will represent your team throughout the match"
            hint_alpha = int(100 + 50 * abs(math.sin(pygame.time.get_ticks() * 0.0015)))
            hint_surf = self.main_font_small.render(hint_text, True, (120, 140, 160))
            hint_surf.set_alpha(hint_alpha)
            self.screen.blit(hint_surf, hint_surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + logo_display_size//2 + 140)))
            
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for i, rect in enumerate(logo_rects):
                        if rect.collidepoint(event.pos):
                            selected = i
                            # Enhanced selection animation
                            for s in range(12):
                                self.screen.fill((245, 247, 250))
                                
                                # Redraw background
                                for y in range(SCREEN_HEIGHT):
                                    ratio = y / SCREEN_HEIGHT
                                    r = int(245 * (1 - ratio * 0.1))
                                    g = int(247 * (1 - ratio * 0.1))
                                    b = int(250 * (1 - ratio * 0.1))
                                    pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
                                
                                # Redraw title
                                title = self.main_font_huge.render(title_text, True, (30, 45, 70))
                                self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH//2, 80)))
                                
                                for j, img in enumerate(logo_imgs):
                                    scale = scale_hover if j == i else scale_base
                                    scale += 0.1 * s if j == i else 0
                                    scaled_img = pygame.transform.smoothscale(img, (int(logo_display_size*scale), int(logo_display_size*scale)))
                                    draw_rect = scaled_img.get_rect(center=logo_rects[j].center)
                                    
                                    if j == i:
                                        # Enhanced selection glow
                                        glow_size = 60 + s * 2
                                        glow_alpha = 150 + s * 5
                                        glow = pygame.Surface((draw_rect.width + glow_size, draw_rect.height + glow_size), pygame.SRCALPHA)
                                        pygame.draw.ellipse(glow, (0, 200, 255, glow_alpha), glow.get_rect())
                                        self.screen.blit(glow, (draw_rect.x - glow_size//2, draw_rect.y - glow_size//2))
                                    
                                    self.screen.blit(scaled_img, draw_rect)
                                
                                pygame.display.flip()
                                pygame.time.delay(20)
                            running = False
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        # Assign logos
        ai_choices = [j for j in range(4) if j != selected]
        random.shuffle(ai_choices)
        self.settings["logos"] = {"user": selected, "ai": ai_choices}

    def draw_player_info(self, surface):
        """Draw player names and role indicators above players"""
        for player in self.players:
            # Only show info for user player or when close to ball
            if player.is_user or player.pos.distance_to(self.ball.pos) < 100:
                # Player name
                if player.is_user:
                    name = self.settings.get('player_name', 'Player')
                    color = (255, 215, 0)  # Gold for user
                else:
                    # Generate AI player names based on role
                    if player.role == "ATTACKER":
                        names = ["Striker", "Forward", "Winger", "Attacker"]
                    elif player.role == "DEFENDER":
                        names = ["Defender", "Back", "Guard", "Shield"]
                    else:
                        names = ["Player", "Teammate", "AI"]
                    name = random.choice(names)
                    color = player.team_color
                
                # Create name surface
                try:
                    name_font = pygame.font.Font(FONT_FILE, 14)
                except:
                    name_font = pygame.font.SysFont("Arial", 14)
                
                name_surf = name_font.render(name, True, color)
                name_rect = name_surf.get_rect(center=(player.pos.x, player.pos.y - 35))
                
                # Add background for better readability
                bg_rect = name_rect.inflate(10, 4)
                bg_surf = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
                pygame.draw.rect(bg_surf, (0, 0, 0, 120), bg_surf.get_rect(), border_radius=3)
                surface.blit(bg_surf, bg_rect)
                surface.blit(name_surf, name_rect)
                
                # Role indicator
                role_surf = name_font.render(player.role, True, (200, 200, 200))
                role_rect = role_surf.get_rect(center=(player.pos.x, player.pos.y - 50))
                
                # Role background
                role_bg_rect = role_rect.inflate(8, 2)
                role_bg_surf = pygame.Surface(role_bg_rect.size, pygame.SRCALPHA)
                pygame.draw.rect(role_bg_surf, (0, 0, 0, 100), role_bg_surf.get_rect(), border_radius=2)
                surface.blit(role_bg_surf, role_bg_rect)
                surface.blit(role_surf, role_rect)

    def generate_goal_verification_question(self):
        """Generate a random MCQ question for goal verification"""
        # Get a random question from the quiz questions
        question_data = random.choice(self.quiz_questions)
        self.goal_verification_question = question_data['q']
        self.goal_verification_correct_answer = question_data['a'].lower().strip()
        
        # Generate 4 options (correct + 3 wrong)
        all_answers = [q['a'] for q in self.quiz_questions if q['a'] != self.goal_verification_correct_answer]
        wrong_answers = random.sample(all_answers, min(3, len(all_answers)))
        
        self.goal_verification_options = wrong_answers + [self.goal_verification_correct_answer]
        random.shuffle(self.goal_verification_options)
        
        # Reset selection
        self.goal_verification_selected_answer = None
        self.goal_verification_timeout = pygame.time.get_ticks() + self.goal_verification_duration
    
    def start_goal_verification(self, goal_info):
        """Start the goal verification process"""
        self.pending_goal_verification = True
        self.pending_goal_info = goal_info
        self.generate_goal_verification_question()
        self.game_state = "GOAL_VERIFICATION"
    
    def handle_goal_verification_input(self, event):
        """Handle input during goal verification"""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                self.goal_verification_selected_answer = self.goal_verification_options[0]
            elif event.key == pygame.K_2:
                self.goal_verification_selected_answer = self.goal_verification_options[1]
            elif event.key == pygame.K_3:
                self.goal_verification_selected_answer = self.goal_verification_options[2]
            elif event.key == pygame.K_4:
                self.goal_verification_selected_answer = self.goal_verification_options[3]
            elif event.key == pygame.K_RETURN and self.goal_verification_selected_answer:
                self.complete_goal_verification()
    
    def complete_goal_verification(self):
        """Complete the goal verification process"""
        # Check if user selected an answer (not timeout)
        if self.goal_verification_selected_answer is None:
            # Timeout - treat as incorrect
            is_correct = False
        else:
            is_correct = (self.goal_verification_selected_answer.lower().strip() == self.goal_verification_correct_answer)
        
        if is_correct:
            # Credit the goal
            goal_info = self.pending_goal_info
            if goal_info['team'] == 'A':
                self.score['A'] += 1
            else:
                self.score['B'] += 1
            
            # Start enhanced goal animation with longer duration
            self.start_goal_animation(goal_info['player'])
            self.goal_animation_duration = 4000  # 4 seconds for more celebration
            
            # Make all teammates celebrate
            for player in self.players:
                if player.team_id == goal_info['player'].team_id:
                    player.start_celebration()
            
            # Play enhanced goal sounds with crowd cheering
            if self.settings['sfx_on']:
                # Play crowd cheering sound
                if self.sounds['goal']:
                    self.sounds['goal'].play()
                
                # Play additional crowd sounds if available
                if self.sounds.get('commentary_goal_user'):
                    try:
                        self.sounds['commentary_goal_user'].play(start=0.8)
                    except TypeError:
                        self.sounds['commentary_goal_user'].play()
                
                # Play additional celebration sounds
                if self.sounds.get('messi_goal'):
                    self.sounds['messi_goal'].play()
                elif self.sounds.get('ronaldo_goal'):
                    self.sounds['ronaldo_goal'].play()
            
            # Set enhanced goal flash with more intensity
            self.goal_flash_info = {'alpha': 250, 'color': goal_info['team_color']}
            self.game_state = "GOAL_SCORED_PAUSE"
            self.last_goal_time = pygame.time.get_ticks()
        else:
            # Goal not credited - show message and continue
            self.game_state = "GOAL_DENIED"
            self.goal_denied_timer = pygame.time.get_ticks() + 2000  # Show for 2 seconds
            
            # Reset player and ball positions to initial positions
            self.reset_positions_after_goal_denied()
        
        # Reset verification state
        self.pending_goal_verification = False
        self.pending_goal_info = None
        self.goal_verification_question = None
        self.goal_verification_options = []
        self.goal_verification_correct_answer = None
        self.goal_verification_selected_answer = None
    
    def reset_positions_after_goal_denied(self):
        """Reset player and ball positions to initial positions after goal is denied"""
        # Reset ball to center
        self.ball.reset()
        
        # Reset all players to their initial positions
        for player in self.players:
            player.reset()
        
        # Set game state to kick off
        self.game_state = "KICK_OFF"
    
    def start_goal_animation(self, player):
        """Start goal celebration animation for the scoring player"""
        self.goal_animation_active = True
        self.goal_animation_start_time = pygame.time.get_ticks()
        self.goal_animation_player = player
        
        # Make the scoring player celebrate
        if player:
            player.start_celebration()
    
    def update_goal_animation(self):
        """Update goal animation"""
        if self.goal_animation_active:
            elapsed = pygame.time.get_ticks() - self.goal_animation_start_time
            if elapsed > self.goal_animation_duration:
                self.goal_animation_active = False
                self.goal_animation_player = None
    
    def draw_goal_verification_screen(self):
        """Draw the goal verification MCQ screen"""
        # Draw background overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        # Draw the game world in background (without goal verification screen)
        self.draw_game_background()
        
        # Draw verification panel
        panel_width = 800
        panel_height = 550
        panel_x = (SCREEN_WIDTH - panel_width) // 2
        panel_y = (SCREEN_HEIGHT - panel_height) // 2
        
        # Panel background
        panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, FIFA_PANEL_BG, (0, 0, panel_width, panel_height), border_radius=15)
        pygame.draw.rect(panel_surface, FIFA_ACCENT_COLOR, (0, 0, panel_width, panel_height), 3, border_radius=15)
        self.screen.blit(panel_surface, (panel_x, panel_y))
        
        # Title
        title_surf = self.main_font_large.render("GOAL VERIFICATION!", True, FIFA_ACCENT_COLOR)
        title_rect = title_surf.get_rect(center=(SCREEN_WIDTH // 2, panel_y + 70))
        self.screen.blit(title_surf, title_rect)
        
        # Question
        question_surf = self.main_font_medium.render(self.goal_verification_question, True, FIFA_TEXT_COLOR)
        question_rect = question_surf.get_rect(center=(SCREEN_WIDTH // 2, panel_y + 160))
        self.screen.blit(question_surf, question_rect)
        
        # Options
        option_y = panel_y + 240
        for i, option in enumerate(self.goal_verification_options):
            option_color = FIFA_ACCENT_COLOR if self.goal_verification_selected_answer == option else FIFA_TEXT_COLOR
            option_text = f"{i+1}. {option}"
            option_surf = self.main_font_medium.render(option_text, True, option_color)
            option_rect = option_surf.get_rect(center=(SCREEN_WIDTH // 2, option_y + i * 60))
            self.screen.blit(option_surf, option_rect)
        
        # Instructions
        instruction_surf = self.main_font_small.render("Press 1-4 to select, ENTER to confirm", True, FIFA_SUBTEXT_COLOR)
        instruction_rect = instruction_surf.get_rect(center=(SCREEN_WIDTH // 2, panel_y + 480))
        self.screen.blit(instruction_surf, instruction_rect)
        
        # Timer
        time_left = max(0, (self.goal_verification_timeout - pygame.time.get_ticks()) // 1000)
        timer_surf = self.main_font_small.render(f"Time: {time_left}s", True, FIFA_ACCENT_COLOR)
        timer_rect = timer_surf.get_rect(center=(SCREEN_WIDTH // 2, panel_y + 520))
        self.screen.blit(timer_surf, timer_rect)
        
        # Check for timeout
        if pygame.time.get_ticks() > self.goal_verification_timeout:
            self.complete_goal_verification()
    
    def draw_goal_denied_screen(self):
        """Draw enhanced goal denied animation"""
        # Draw background overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        # Draw the game world in background
        self.draw_game_background()
        
        # Calculate animation progress
        elapsed = pygame.time.get_ticks() - (self.goal_denied_timer - 2000)
        progress = elapsed / 2000  # 2 seconds duration
        
        if progress < 0:
            progress = 0
        
        if progress > 1.0:
            self.game_state = "PLAYING"
            return
        
        # Enhanced denied message with animation
        text_scale = 1.0 + 0.3 * abs(math.sin(progress * 10))  # Pulsing effect
        denied_surf = self.main_font_huge.render("GOAL DENIED!", True, (255, 50, 50))
        scaled_surf = pygame.transform.smoothscale_by(denied_surf, text_scale)
        denied_alpha = int(255 * (1 - progress * 0.3))  # Fade out slowly
        scaled_surf.set_alpha(denied_alpha)
        denied_rect = scaled_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 80))
        self.screen.blit(scaled_surf, denied_rect)
        
        # Animated X symbol
        x_alpha = int(200 * (1 - progress * 0.5))
        x_size = 60 + 20 * abs(math.sin(progress * 8))
        x_surf = pygame.Surface((x_size * 2, x_size * 2), pygame.SRCALPHA)
        x_color = (255, 0, 0, x_alpha)
        pygame.draw.line(x_surf, x_color, (0, 0), (x_size * 2, x_size * 2), 8)
        pygame.draw.line(x_surf, x_color, (x_size * 2, 0), (0, x_size * 2), 8)
        x_rect = x_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(x_surf, x_rect)
        
        # Reason text with glow
        reason_alpha = int(200 * (1 - progress * 0.7))
        reason_surf = self.main_font_medium.render("Wrong answer - Goal not counted", True, FIFA_SUBTEXT_COLOR)
        
        # Reason glow effect
        reason_glow_surf = self.main_font_medium.render("Wrong answer - Goal not counted", True, (255, 255, 255, reason_alpha // 2))
        for glow in range(3):
            reason_glow_rect = reason_glow_surf.get_rect(center=(SCREEN_WIDTH // 2 + glow, SCREEN_HEIGHT // 2 + 60 + glow))
            self.screen.blit(reason_glow_surf, reason_glow_rect)
        
        reason_surf.set_alpha(reason_alpha)
        reason_rect = reason_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60))
        self.screen.blit(reason_surf, reason_rect)
        
        # Animated particles (red for denied)
        if progress < 0.6:
            particle_count = 15
            for i in range(particle_count):
                angle = (elapsed * 0.01 + i * 24) % 360
                radius = 80 + 40 * progress
                x = SCREEN_WIDTH // 2 + radius * math.cos(math.radians(angle))
                y = SCREEN_HEIGHT // 2 + radius * math.sin(math.radians(angle))
                
                particle_alpha = int(150 * (1 - progress * 1.5))
                particle_size = 3 + 2 * abs(math.sin(elapsed * 0.02 + i))
                
                particle_surf = pygame.Surface((particle_size * 2, particle_size * 2), pygame.SRCALPHA)
                pygame.draw.circle(particle_surf, (255, 0, 0, particle_alpha), (particle_size, particle_size), particle_size)
                self.screen.blit(particle_surf, (x - particle_size, y - particle_size))
        
        # Screen shake effect
        if progress < 0.3:
            shake_intensity = int(5 * (1 - progress / 0.3))
            shake_x = random.randint(-shake_intensity, shake_intensity)
            shake_y = random.randint(-shake_intensity, shake_intensity)
            
            # Apply shake to the entire screen
            shake_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            shake_surface.fill((255, 0, 0, 30))  # Red tint
            self.screen.blit(shake_surface, (shake_x, shake_y))

    def draw_goal_animation_effects(self):
        """Draw enhanced goal animation effects with wow factor"""
        if not self.goal_animation_active:
            return
        
        elapsed = pygame.time.get_ticks() - self.goal_animation_start_time
        progress = elapsed / self.goal_animation_duration
        
        if progress > 1.0:
            return
        
        # Draw animated crowd cheering
        self.draw_crowd(animate=True)
        
        # Enhanced celebration particles with team colors and glow
        particle_count = 40  # Even more particles
        for i in range(particle_count):
            angle = (elapsed * 0.015 + i * 9) % 360  # Faster rotation
            radius = 150 + 100 * progress  # Larger radius
            x = SCREEN_WIDTH // 2 + radius * math.cos(math.radians(angle))
            y = SCREEN_HEIGHT // 2 + radius * math.sin(math.radians(angle))
            
            # Enhanced particle colors based on team
            if self.goal_animation_player and self.goal_animation_player.team_id == 1:
                particle_colors = [(255, 0, 0), (255, 100, 100), (255, 150, 150)]
            else:
                particle_colors = [(0, 0, 255), (100, 100, 255), (150, 150, 255)]
            
            color = particle_colors[i % len(particle_colors)]
            size = 5 + 4 * abs(math.sin(elapsed * 0.02 + i))  # Larger particles
            alpha = int(255 * (1 - progress * 0.7))  # Longer lasting
            
            # Create particle with glow effect
            particle_surf = pygame.Surface((size * 4, size * 4), pygame.SRCALPHA)
            
            # Outer glow
            for glow in range(3):
                glow_alpha = alpha // (glow + 1)
                glow_color = (*color, glow_alpha)
                pygame.draw.circle(particle_surf, glow_color, (size * 2, size * 2), size + glow)
            
            # Main particle
            pygame.draw.circle(particle_surf, (*color, alpha), (size * 2, size * 2), size)
            
            # Inner highlight
            highlight_color = (255, 255, 255, alpha // 2)
            pygame.draw.circle(particle_surf, highlight_color, (size * 2, size * 2), size // 2)
            
            self.screen.blit(particle_surf, (x - size * 2, y - size * 2))
        
        # Enhanced screen flash effect with multiple colors
        if progress < 0.3:
            flash_alpha = int(200 * (1 - progress / 0.3))
            flash_colors = [(255, 255, 255), (255, 215, 0), (255, 255, 255)]
            flash_index = int(progress * 15) % len(flash_colors)
            flash_color = flash_colors[flash_index]
            
            flash_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(flash_surf, (*flash_color, flash_alpha), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
            self.screen.blit(flash_surf, (0, 0))
        
        # Enhanced celebration text with dramatic scaling and glow
        celebration_scale = 1.0 + 0.4 * abs(math.sin(elapsed * 0.015))  # More dramatic pulsing
        celebration_surf = self.main_font_huge.render("GOAL!", True, (255, 215, 0))
        scaled_surf = pygame.transform.smoothscale_by(celebration_surf, celebration_scale)
        celebration_alpha = int(255 * (1 - progress * 0.2))  # Longer lasting
        
        # Text glow effect
        glow_surf = self.main_font_huge.render("GOAL!", True, (255, 255, 255, celebration_alpha // 3))
        for glow in range(5):
            glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH // 2 + glow * 2, SCREEN_HEIGHT // 2 - 120 + glow * 2))
            self.screen.blit(glow_surf, glow_rect)
        
        scaled_surf.set_alpha(celebration_alpha)
        celebration_rect = scaled_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 120))
        self.screen.blit(scaled_surf, celebration_rect)
        
        # Enhanced "CORRECT ANSWER!" text with glow
        correct_alpha = int(200 * (1 - progress * 0.5))
        correct_surf = self.main_font_medium.render("CORRECT ANSWER!", True, (0, 255, 0))
        
        # Correct answer glow
        correct_glow_surf = self.main_font_medium.render("CORRECT ANSWER!", True, (255, 255, 255, correct_alpha // 2))
        for glow in range(3):
            correct_glow_rect = correct_glow_surf.get_rect(center=(SCREEN_WIDTH // 2 + glow, SCREEN_HEIGHT // 2 - 60 + glow))
            self.screen.blit(correct_glow_surf, correct_glow_rect)
        
        correct_surf.set_alpha(correct_alpha)
        correct_rect = correct_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 60))
        self.screen.blit(correct_surf, correct_rect)
        
        # Enhanced player name display
        if self.goal_animation_player:
            player_name = self.settings.get('player_name', 'Player') if self.goal_animation_player.is_user else "AI Player"
            name_alpha = int(200 * (1 - progress * 0.6))
            name_surf = self.main_font_medium.render(f"Scored by {player_name}!", True, (255, 255, 255))
            
            # Name glow
            name_glow_surf = self.main_font_medium.render(f"Scored by {player_name}!", True, (255, 215, 0, name_alpha // 2))
            for glow in range(2):
                name_glow_rect = name_glow_surf.get_rect(center=(SCREEN_WIDTH // 2 + glow, SCREEN_HEIGHT // 2 + glow))
                self.screen.blit(name_glow_surf, name_glow_rect)
            
            name_surf.set_alpha(name_alpha)
            name_rect = name_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            self.screen.blit(name_surf, name_rect)
        
        # Enhanced confetti effects with more variety
        if progress < 0.7:  # Extended confetti duration
            confetti_count = 25
            for i in range(confetti_count):
                confetti_x = SCREEN_WIDTH // 2 + (i - confetti_count//2) * 30
                confetti_y = SCREEN_HEIGHT // 2 - 250 + elapsed * 0.15 + i * 8
                
                # Enhanced confetti colors
                confetti_colors = [
                    (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), 
                    (255, 0, 255), (0, 255, 255), (255, 165, 0), (255, 20, 147)
                ]
                confetti_color = confetti_colors[i % len(confetti_colors)]
                confetti_alpha = int(255 * (1 - progress * 1.2))
                
                # Animated confetti size
                confetti_size = 8 + 3 * abs(math.sin(elapsed * 0.02 + i))
                
                confetti_surf = pygame.Surface((confetti_size * 2, confetti_size * 2), pygame.SRCALPHA)
                
                # Confetti glow
                for glow in range(2):
                    glow_alpha = confetti_alpha // (glow + 1)
                    glow_color = (*confetti_color, glow_alpha)
                    pygame.draw.rect(confetti_surf, glow_color, (glow, glow, confetti_size * 2 - glow * 2, confetti_size * 2 - glow * 2))
                
                pygame.draw.rect(confetti_surf, (*confetti_color, confetti_alpha), (0, 0, confetti_size * 2, confetti_size * 2))
                self.screen.blit(confetti_surf, (confetti_x, confetti_y))
        
        # Add sparkle effects
        if progress < 0.8:
            sparkle_count = 20
            for i in range(sparkle_count):
                sparkle_x = SCREEN_WIDTH // 2 + (i * 40 - sparkle_count * 20) + math.sin(elapsed * 0.01 + i) * 30
                sparkle_y = SCREEN_HEIGHT // 2 - 150 + math.cos(elapsed * 0.01 + i) * 30
                sparkle_alpha = int(255 * (1 - progress / 0.8))
                
                # Create sparkle shape
                sparkle_surf = pygame.Surface((16, 16), pygame.SRCALPHA)
                sparkle_color = (255, 255, 255, sparkle_alpha)
                
                # Draw cross-shaped sparkle with glow
                for glow in range(2):
                    glow_alpha = sparkle_alpha // (glow + 1)
                    glow_color = (255, 255, 255, glow_alpha)
                    pygame.draw.line(sparkle_surf, glow_color, (8, 0 + glow), (8, 16 - glow), 3 - glow)
                    pygame.draw.line(sparkle_surf, glow_color, (0 + glow, 8), (16 - glow, 8), 3 - glow)
                
                self.screen.blit(sparkle_surf, (sparkle_x - 8, sparkle_y - 8))

if __name__ == "__main__":
    game = Game()
    game.run()