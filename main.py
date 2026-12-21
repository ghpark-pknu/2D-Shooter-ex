"""종스크롤 슈팅 게임. 실행: python main.py"""
import sys

import pygame

from settings import (
    WIDTH, HEIGHT, FPS, TITLE, HIGHSCORE_FILE,
    ENEMY_SPAWN_MS, START_LIVES, SCORE_PER_ENEMY,
    WHITE, YELLOW, RED, HUD_SHADE, GAME_OVER_SHADE,
    BOMB_COUNT,
)
from entities import Background, Player, Enemy

def load_high_score():
    try:
        with open(HIGHSCORE_FILE, "r") as file:
            return int(file.read().strip())
    except (FileNotFoundError, ValueError):
        return 0


def save_high_score(score):
    with open(HIGHSCORE_FILE, "w") as file:
        file.write(str(score))


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.big_font = pygame.font.Font(None, 72)
        self.background = Background()
        self.hud_shade = pygame.Surface((WIDTH, 44), pygame.SRCALPHA)
        self.hud_shade.fill(HUD_SHADE)
        self.dark_shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.dark_shade.fill(GAME_OVER_SHADE)
        self.high_score = load_high_score()
        self.running = True
        self.on_title = True
        self.reset()

    def reset(self):
        self.all_sprites = pygame.sprite.Group()
        self.bullets = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        self.player = Player()
        self.all_sprites.add(self.player)
        self.score = 0
        self.lives = START_LIVES
        self.game_over = False
        self.bombs = BOMB_COUNT # 남은 폭탄 수 
        self.paused = False  # True 면 일시정지 중
        self.play_time = 0  # 게임 시간(ms). 일시정지·게임 오버·시작 화면에서는 흐르지 않음
        self.next_spawn_time = ENEMY_SPAWN_MS  # 다음 적이 나올 게임 시간

    # ---------------- 입력 ----------------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif self.on_title:
                self.handle_title_event(event)
            elif event.type == pygame.KEYDOWN:
                
                if event.key == pygame.K_ESCAPE:
                    self.running = False

                elif event.key == pygame.K_p and not self.game_over:
                    self.paused = not self.paused  # P 키로 일시정지·해제

                elif event.key == pygame.K_SPACE and not self.game_over and not self.paused:
                    bullet = self.player.shoot()
                    self.bullets.add(bullet)
                    self.all_sprites.add(bullet)

                elif event.key == pygame.K_r and self.game_over:
                    self.reset()

                elif event.key == pygame.K_b and not self.game_over and not self.paused:
                    self.use_bomb()

    def handle_title_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.on_title = False
                self.reset()
            elif event.key == pygame.K_ESCAPE:
                self.running = False

    def lose_life(self, amount=1):
        """생명을 amount 만큼 줄인다. max(0, ...) 로 처음부터 0 아래로 내려가지 않게 한다."""
        self.lives = max(0, self.lives - amount)

    # ---------------- 갱신 ----------------
    def update(self):
        if self.game_over or self.paused:
            return  # 게임 오버·일시정지면 화면(배경 포함)을 멈춤

        self.background.update()
        if self.on_title:
            return

        self.play_time += self.clock.get_time()  # 실제로 플레이 중인 프레임만 시간이 흐름
        while self.play_time >= self.next_spawn_time:
            self.spawn_enemy()
            self.next_spawn_time += ENEMY_SPAWN_MS

        self.player.update(pygame.key.get_pressed())
        self.bullets.update()
        self.enemies.update()

        kill_enemies_dict = pygame.sprite.groupcollide(self.bullets, self.enemies, True, True)
        kill_enemies_set = set()
        for i in kill_enemies_dict.values():
            kill_enemies_set.update(i)

        self.score= self.score+len(kill_enemies_set)*SCORE_PER_ENEMY

        collided_enemies = pygame.sprite.spritecollide(self.player, self.enemies, True)
        self.lose_life(len(collided_enemies))

        for enemy in list(self.enemies):
            if enemy.rect.top > HEIGHT:
                enemy.kill()
                self.lose_life()

        if self.lives <= 0:
            self.end_game()

    def game_time(self):
        """일시정지 중에는 멈추는 게임 시간(ms)을 돌려준다.

        일정 시간마다 동작하는 기능(적 생성, 공격 간격 등)은 pygame.time.get_ticks() 대신
        이 값을 기준으로 시간을 재야 일시정지 중에 시간이 흐르지 않는다.
        """
        return self.play_time

    def spawn_enemy(self):
        """적을 하나 만들어 그룹에 넣는다."""
        enemy = Enemy()
        self.enemies.add(enemy)
        self.all_sprites.add(enemy)

    def end_game(self):
        self.game_over = True
        if self.score > self.high_score:
            self.high_score = self.score
            save_high_score(self.high_score)

    def use_bomb(self):
        """폭탄: 화면에 들어온 적을 모두 없애고, 없앤 적 하나당 SCORE_PER_ENEMY 점을 더한다."""
        if self.bombs <= 0:
            return
        self.bombs -= 1
        for enemy in list(self.enemies):
            if enemy.rect.bottom > 0 and enemy.rect.top < HEIGHT:  # 화면에 조금이라도 보이는 적만
                enemy.kill()
                self.score += SCORE_PER_ENEMY

    # ---------------- 그리기 ----------------
    def draw_text(self, text, font, color, **position):
        surface = font.render(text, True, color)
        self.screen.blit(surface, surface.get_rect(**position))

    def draw(self):
        self.background.draw(self.screen)
        if self.on_title:
            self.draw_title()
            pygame.display.flip()
            return
        self.all_sprites.draw(self.screen)
        if self.game_over:
            self.screen.blit(self.dark_shade, (0, 0))
        self.screen.blit(self.hud_shade, (0, 0))
        self.draw_text(f"LIVES: {self.lives}", self.font, WHITE, topright=(WIDTH - 10, 10))
        self.draw_text(f"BOMB: {self.bombs}", self.font, WHITE, midtop=(WIDTH // 2, 10))
        self.draw_text(f"SCORE: {self.score}", self.font, WHITE, topleft=(10, 10))
        if self.game_over:
            self.draw_game_over()
        elif self.paused:
            self.draw_paused()
        pygame.display.flip()

    def draw_title(self):
        cx = WIDTH // 2
        self.screen.blit(self.dark_shade, (0, 0))
        self.draw_text(TITLE, self.big_font, YELLOW, center=(cx, 150))
        self.screen.blit(self.player.image, self.player.image.get_rect(center=(cx, 270)))
        controls = ("LEFT / RIGHT : Move", "SPACE : Shoot", "P : Pause", "B : Bomb", "R : Restart", "ESC : Quit")
        for i, line in enumerate(controls):
            self.draw_text(line, self.font, WHITE, center=(cx, 370 + i * 34))
        if pygame.time.get_ticks() // 500 % 2 == 0:
            self.draw_text("Press SPACE to start", self.font, YELLOW, center=(cx, 590))

    def draw_game_over(self):
        cx = WIDTH // 2
        self.draw_text("GAME OVER", self.big_font, YELLOW, center=(cx, 150))
        self.draw_text(f"SCORE: {self.score}", self.font, WHITE, center=(cx, 350))
        self.draw_text(f"HIGH SCORE: {self.high_score}", self.font, WHITE, center=(cx, 400))
        if pygame.time.get_ticks() // 500 % 2 == 0:
            self.draw_text("Press R to restart", self.font, YELLOW, center=(cx, 540))

    def draw_paused(self):
        """일시정지 화면. self.paused 가 True 일 때 draw() 가 부른다."""
        self.screen.blit(self.dark_shade, (0, 0))
        self.draw_text("PAUSED", self.big_font, YELLOW, center=(WIDTH // 2, HEIGHT // 2 - 20))
        self.draw_text("Press P to resume", self.font, WHITE, center=(WIDTH // 2, HEIGHT // 2 + 40))

    # ---------------- 게임 루프 ----------------
    def step(self):
        self.handle_events()
        self.update()
        self.draw()

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.step()
        pygame.quit()

if __name__ == "__main__":
    Game().run()
    sys.exit()
