import pygame
import random
import sys
import os

# ----------------------------------------------------------------------
# CONFIGURATION
# ----------------------------------------------------------------------
SCREEN_W = 600
SCREEN_H = 800
FPS = 60

# Colors
BLACK = (10, 10, 10)
PLATFORM_RED = (150, 20, 20)
LADDER_BLUE = (50, 150, 255)
BARREL_ORANGE = (200, 100, 0)
GOAL_GOLD = (255, 215, 0)
PLAYER_COLOR = (255, 200, 0)
BRIGHT_GREEN = (0, 255, 0)
WHITE = (255, 255, 255)

# Physics
GRAVITY = 0.5
WALK_SPEED = 5
CLIMB_SPEED = 4
JUMP_FORCE = -11
FLOOR_HEIGHT = 160
TOTAL_FLOORS = 40

# ----------------------------------------------------------------------
# CAMERA SYSTEM
# ----------------------------------------------------------------------
class Camera:
    def __init__(self, width, height):
        self.camera = pygame.Rect(0, 0, width, height)
        self.width = width
        self.height = height

    def apply(self, rect):
        return rect.move(self.camera.topleft)

    def update(self, target_rect):
        x = 0
        y = -target_rect.centery + int(SCREEN_H / 2)
        y = max(-200, y) 
        self.camera = pygame.Rect(x, y, self.width, self.height)

# ----------------------------------------------------------------------
# ENTITIES
# ----------------------------------------------------------------------
class Entity(pygame.sprite.Sprite):
    def __init__(self, x, y, w, h, color):
        super().__init__()
        self.image = pygame.Surface((w, h)).convert_alpha()
        self.image.fill(color)
        self.rect = self.image.get_rect(topleft=(x, y))
        self.vx = 0
        self.vy = 0

class Player(Entity):
    def __init__(self, game):
        super().__init__(SCREEN_W//2, SCREEN_H - 100, 24, 32, (0,0,0,0))
        self.game = game
        self.on_ground = False
        self.climbing = False
        self.won = False
        self.facing_right = True
        self.render_mario() 

    def render_mario(self):
        self.image.fill((0,0,0,0))
        RED = (220, 20, 20)
        BLUE = (20, 20, 180)
        SKIN = (255, 200, 150)
        BROWN = (90, 50, 10)
        
        def px(col, row, color, w=1, h=1):
            draw_x = (col * 4) if self.facing_right else (24 - (col * 4) - (w * 4))
            draw_y = row * 4
            pygame.draw.rect(self.image, color, (draw_x, draw_y, w*4, h*4))

        px(1, 0, RED, 4, 1); px(0, 1, RED, 6, 1) # Hat
        px(0, 2, BROWN, 2, 2); px(2, 2, SKIN, 3, 2); px(5, 2, SKIN, 1, 1) # Head
        px(2, 4, BLUE, 2, 3); px(0, 4, RED, 2, 2); px(4, 4, RED, 2, 2) # Body
        px(0, 7, BLUE, 2, 1); px(3, 7, BLUE, 2, 1); px(0, 8, BROWN, 3, 1); px(3, 8, BROWN, 3, 1) # Legs

    def get_input(self):
        keys = pygame.key.get_pressed()
        self.vx = 0
        
        on_ladder = False
        for ladder in self.game.ladders:
            if self.rect.centerx > ladder.rect.left and self.rect.centerx < ladder.rect.right:
                if self.rect.colliderect(ladder.rect):
                    on_ladder = True
        
        if on_ladder:
            if keys[pygame.K_UP]: 
                self.climbing = True
                self.vy = -CLIMB_SPEED
            elif keys[pygame.K_DOWN]: 
                self.climbing = True
                self.vy = CLIMB_SPEED
            elif self.climbing:
                self.vy = 0
        else:
            self.climbing = False

        if not self.climbing:
            if keys[pygame.K_LEFT]: 
                self.vx = -WALK_SPEED
                if self.facing_right:
                    self.facing_right = False
                    self.render_mario()
            if keys[pygame.K_RIGHT]: 
                self.vx = WALK_SPEED
                if not self.facing_right:
                    self.facing_right = True
                    self.render_mario()
            
            if keys[pygame.K_SPACE] and self.on_ground:
                self.vy = JUMP_FORCE
                self.on_ground = False

    def update(self):
        self.get_input()
        if not self.climbing: self.vy += GRAVITY

        self.rect.x += self.vx
        self.check_collisions('x')
        self.rect.y += self.vy
        self.check_collisions('y')

        if self.rect.left < 0: self.rect.left = 0
        if self.rect.right > SCREEN_W: self.rect.right = SCREEN_W
        
        if self.rect.colliderect(self.game.win_plat.rect):
            self.won = True

        screen_y = self.rect.y + self.game.camera.camera.y
        if screen_y > SCREEN_H + 50:
            print("FELL OFF!")
            self.game.reset()

    def check_collisions(self, axis):
        if not self.climbing:
            for p in self.game.platforms:
                if self.rect.colliderect(p.rect):
                    if axis == 'y':
                        if self.vy > 0: 
                            self.rect.bottom = p.rect.top
                            self.vy = 0
                            self.on_ground = True
                        elif self.vy < 0:
                            self.rect.top = p.rect.bottom
                            self.vy = 0

class Barrel(Entity):
    def __init__(self, x, y):
        super().__init__(x, y, 20, 20, BARREL_ORANGE)
        self.speed = random.randint(3, 8)
        self.vx = self.speed * random.choice([-1, 1])
        self.image.fill((0,0,0,0))
        pygame.draw.circle(self.image, (255,150,50), (10,10), 10)

    def update(self, platforms):
        self.vy += GRAVITY
        self.rect.x += self.vx
        self.rect.y += self.vy
        
        if self.rect.right > SCREEN_W:
            self.rect.right = SCREEN_W
            self.vx = -self.speed
        elif self.rect.left < 0:
            self.rect.left = 0
            self.vx = self.speed
            
        for p in platforms:
            if self.rect.colliderect(p.rect):
                # Only check if falling downwards
                if self.vy > 0 and self.rect.bottom < p.rect.bottom:
                    self.rect.bottom = p.rect.top
                    
                    # BOUNCE LOGIC
                    # If falling fast (>3), bounce back up with 50% energy
                    if self.vy > 3:
                        self.vy = -self.vy * 0.5
                    else:
                        self.vy = 0 # Stop bouncing when slow enough

# ----------------------------------------------------------------------
# GAME ENGINE
# ----------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("Donkey Kong Tower: Speedrun")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 40, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 24)
        
        self.high_score = self.load_highscore()
        self.reset()
        self.run()

    def load_highscore(self):
        if os.path.exists("highscore.txt"):
            try:
                with open("highscore.txt", "r") as f:
                    return float(f.read())
            except:
                return None
        return None

    def save_highscore(self, time):
        with open("highscore.txt", "w") as f:
            f.write(str(time))
        self.high_score = time

    def reset(self):
        random.seed(42)
        self.camera = Camera(SCREEN_W, SCREEN_H)
        self.platforms = pygame.sprite.Group()
        self.ladders = pygame.sprite.Group()
        self.barrels = pygame.sprite.Group()
        self.all_sprites = pygame.sprite.Group()
        self.generate_tower()
        self.player = Player(self)
        self.all_sprites.add(self.player)
        self.barrel_timer = 0
        self.game_over = False
        self.start_time = pygame.time.get_ticks() 
        self.final_time = 0
        self.new_record = False

    def generate_tower(self):
        p = Entity(0, SCREEN_H - 40, SCREEN_W, 40, PLATFORM_RED)
        self.platforms.add(p)
        self.all_sprites.add(p)

        for i in range(TOTAL_FLOORS):
            y = SCREEN_H - 100 - (i * FLOOR_HEIGHT)
            gap_type = random.choice(['left', 'right', 'center'])
            
            if gap_type == 'left':
                self.create_platform(150, y, SCREEN_W - 150)
            elif gap_type == 'right':
                self.create_platform(0, y, SCREEN_W - 150)
            elif gap_type == 'center':
                self.create_platform(0, y, 200)
                self.create_platform(SCREEN_W - 200, y, 200)
            
            lx = random.randint(50, SCREEN_W - 50)
            ladder = Entity(lx, y, 30, FLOOR_HEIGHT + 20, LADDER_BLUE)
            ladder.image.fill((0,0,0,0))
            pygame.draw.line(ladder.image, LADDER_BLUE, (0,0), (0, FLOOR_HEIGHT+20), 4)
            pygame.draw.line(ladder.image, LADDER_BLUE, (28,0), (28, FLOOR_HEIGHT+20), 4)
            for r in range(0, FLOOR_HEIGHT+20, 20):
                pygame.draw.line(ladder.image, LADDER_BLUE, (0,r), (30,r), 2)
            self.ladders.add(ladder)
            self.all_sprites.add(ladder)

        self.win_y = SCREEN_H - 100 - (TOTAL_FLOORS * FLOOR_HEIGHT)
        self.win_plat = Entity(SCREEN_W//2 - 100, self.win_y, 200, 40, GOAL_GOLD)
        self.platforms.add(self.win_plat)
        self.all_sprites.add(self.win_plat)

    def create_platform(self, x, y, w):
        p = Entity(x, y, w, 20, PLATFORM_RED)
        self.platforms.add(p)
        self.all_sprites.add(p)

    def run(self):
        while True:
            self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT: sys.exit()
                if event.type == pygame.KEYDOWN and self.game_over:
                    self.reset()

            if not self.game_over:
                self.update()
            self.draw()

    def update(self):
        self.player.update()
        self.camera.update(self.player.rect)
        
        self.barrel_timer += 1
        if self.barrel_timer > 90: 
            self.barrel_timer = 0
            bx = random.randint(50, SCREEN_W-50)
            b = Barrel(bx, self.win_y - 50)
            self.barrels.add(b)
            self.all_sprites.add(b)
        
        for b in self.barrels:
            b.update(self.platforms)
            if b.rect.colliderect(self.player.rect):
                print("HIT BY BARREL!")
                self.reset()
            if b.rect.y > self.camera.camera.y + SCREEN_H + 200:
                b.kill()
        
        if self.player.won:
            self.final_time = (pygame.time.get_ticks() - self.start_time) / 1000.0
            if self.high_score is None or self.final_time < self.high_score:
                self.save_highscore(self.final_time)
                self.new_record = True
            self.game_over = True

    def draw(self):
        self.screen.fill(BLACK)
        for sprite in self.all_sprites:
            self.screen.blit(sprite.image, self.camera.apply(sprite.rect))

        if not self.game_over:
            current_time = (pygame.time.get_ticks() - self.start_time) / 1000.0
            time_text = self.font.render(f"{current_time:.2f}", True, WHITE)
        else:
            time_text = self.font.render(f"{self.final_time:.2f}", True, WHITE)
        self.screen.blit(time_text, (20, 20))

        if self.game_over and self.player.won:
            win_txt = self.font.render("YOU WIN!", True, BRIGHT_GREEN)
            win_rect = win_txt.get_rect(center=(SCREEN_W//2, SCREEN_H//2 - 50))
            self.screen.blit(win_txt, win_rect)
            
            if self.new_record:
                rec_txt = self.font.render("NEW RECORD!", True, GOAL_GOLD)
            else:
                best = f"{self.high_score:.2f}" if self.high_score else "--"
                rec_txt = self.small_font.render(f"Best Time: {best}", True, WHITE)
            rec_rect = rec_txt.get_rect(center=(SCREEN_W//2, SCREEN_H//2 + 20))
            self.screen.blit(rec_txt, rec_rect)
            
            hint_txt = self.small_font.render("Press any key to restart", True, (150, 150, 150))
            self.screen.blit(hint_txt, (SCREEN_W//2 - hint_txt.get_width()//2, SCREEN_H//2 + 60))
            
        pygame.display.flip()

if __name__ == "__main__":
    Game()