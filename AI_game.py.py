import pygame
import random
import sys
import time
import math

# ================================================
#   NEON PING PONG  —  Elegant Dark Edition
#   Win condition : first to 15 points
# ================================================

pygame.init()

# ─────────────────── SCREEN ───────────────────
WIDTH, HEIGHT = 1000, 660
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("NEON PING PONG")
clock = pygame.time.Clock()

# ─────────────────── COLOURS ──────────────────
BG            = (6,  8, 16)
HEADER_BG     = (10, 12, 26)
DIVIDER       = (22, 26, 50)
PLAYER_COL    = (60, 160, 255)   # cool blue
AI_COL        = (255,  80, 110)  # warm red-pink
MIDLINE_COL   = (28,  34,  62)
SCORE_SHADOW  = (0,   0,   0)
WHITE         = (230, 235, 255)
DIM_WHITE     = (100, 110, 140)

BALL_PALETTE  = [
    (100, 200, 255),
    (255, 110, 150),
    (150, 120, 255),
    (80,  220, 180),
    (255, 200,  90),
]

# ─────────────────── FONTS ────────────────────
try:
    title_font   = pygame.font.SysFont("consolas",  30, bold=True)
    score_font   = pygame.font.SysFont("consolas",  56, bold=True)
    winner_font  = pygame.font.SysFont("consolas",  66, bold=True)
    sub_font     = pygame.font.SysFont("consolas",  26)
    label_font   = pygame.font.SysFont("consolas",  18)
except Exception:
    title_font   = pygame.font.Font(None, 34)
    score_font   = pygame.font.Font(None, 60)
    winner_font  = pygame.font.Font(None, 70)
    sub_font     = pygame.font.Font(None, 28)
    label_font   = pygame.font.Font(None, 22)

# ─────────────────── CONSTANTS ────────────────
WIN_SCORE      = 15
HEADER_H       = 110          # tall header area for title + scores
ARENA_TOP      = HEADER_H
ARENA_H        = HEIGHT - HEADER_H

PAD_W, PAD_H   = 14, 120
BALL_SIZE       = 22
BALL_HALF       = BALL_SIZE // 2

PLAYER_X       = 44
AI_X           = WIDTH - 44 - PAD_W

PLAYER_SPEED   = 8
AI_BASE_SPEED  = 6.4          # intentionally below-perfect

# ─────────────────── STATE ────────────────────
player_score   = 0
ai_score       = 0
game_over      = False
winner_text    = ""

player   = pygame.Rect(PLAYER_X,  HEIGHT//2 - PAD_H//2,  PAD_W, PAD_H)
ai_rect  = pygame.Rect(AI_X,      HEIGHT//2 - PAD_H//2,  PAD_W, PAD_H)

ball_x   = float(WIDTH  // 2)
ball_y   = float(HEIGHT // 2)
ball_vx  = 0.0
ball_vy  = 0.0

color_index       = 0
current_ball_col  = BALL_PALETTE[0]
last_color_time   = time.time()

# AI imperfection state
ai_error_offset   = 0.0
ai_lazy_timer     = 0.0          # counts down to restore tracking
ai_drift_phase    = random.uniform(0, math.pi * 2)

# ─────────────────── HELPERS ──────────────────

def reset_ball():
    global ball_x, ball_y, ball_vx, ball_vy
    ball_x = WIDTH  / 2
    ball_y = ARENA_TOP + ARENA_H / 2
    angle  = random.uniform(-0.45, 0.45)         # avoid near-vertical serve
    speed  = 7.0
    ball_vx = math.cos(angle) * speed * random.choice((1, -1))
    ball_vy = math.sin(angle) * speed * random.choice((1, -1))


def clamp_paddle(rect):
    rect.y = max(ARENA_TOP, min(ARENA_TOP + ARENA_H - rect.height, rect.y))


def draw_glow(surface, rect, color, radius=14, alpha=40):
    """Draw a soft rectangular glow behind an object."""
    gw = rect.width  + radius * 2
    gh = rect.height + radius * 2
    surf = pygame.Surface((gw, gh), pygame.SRCALPHA)
    pygame.draw.rect(surf, (*color, alpha), surf.get_rect(), border_radius=radius)
    surface.blit(surf, (rect.x - radius, rect.y - radius))


def draw_ball_glow(surface, cx, cy, color, radius=22, alpha=45):
    surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (*color, alpha), surf.get_rect())
    surface.blit(surf, (cx - radius, cy - radius))


def shadow_text(surface, font, text, color, x, y, offset=3):
    shadow = font.render(text, True, (0, 0, 0))
    surface.blit(shadow, (x + offset, y + offset))
    rendered = font.render(text, True, color)
    surface.blit(rendered, (x, y))


def draw_background():
    screen.fill(BG)

    # header panel
    pygame.draw.rect(screen, HEADER_BG, (0, 0, WIDTH, HEADER_H))
    pygame.draw.line(screen, DIVIDER, (0, HEADER_H), (WIDTH, HEADER_H), 2)

    # dotted centre divider
    for y in range(ARENA_TOP + 20, HEIGHT - 10, 40):
        pygame.draw.rect(screen, MIDLINE_COL,
                         (WIDTH//2 - 3, y, 6, 22), border_radius=3)


def draw_header():
    # Title
    title_surf = title_font.render("NEON PING PONG", True, DIM_WHITE)
    screen.blit(title_surf, (WIDTH//2 - title_surf.get_width()//2, 12))

    # Player label
    pl = label_font.render("PLAYER", True, PLAYER_COL)
    screen.blit(pl, (WIDTH//2 - 180 - pl.get_width()//2, 14))

    # AI label
    al = label_font.render("AI", True, AI_COL)
    screen.blit(al, (WIDTH//2 + 180 - al.get_width()//2, 14))

    # Scores
    p_surf = score_font.render(str(player_score), True, PLAYER_COL)
    a_surf = score_font.render(str(ai_score),     True, AI_COL)

    shadow_text(screen, score_font, str(player_score), PLAYER_COL,
                WIDTH//2 - 150 - p_surf.get_width()//2,
                40)
    shadow_text(screen, score_font, str(ai_score),     AI_COL,
                WIDTH//2 + 150 - a_surf.get_width()//2,
                40)

    # Win target hint
    hint = label_font.render(f"First to {WIN_SCORE}", True, (44, 50, 82))
    screen.blit(hint, (WIDTH//2 - hint.get_width()//2, 84))


def draw_game_objects():
    ball_rect = pygame.Rect(int(ball_x) - BALL_HALF,
                            int(ball_y) - BALL_HALF,
                            BALL_SIZE, BALL_SIZE)
    # glows
    draw_glow(screen, player,   PLAYER_COL, radius=16, alpha=38)
    draw_glow(screen, ai_rect,  AI_COL,     radius=16, alpha=38)
    draw_ball_glow(screen, int(ball_x), int(ball_y),
                   current_ball_col, radius=28, alpha=38)

    # paddles
    pygame.draw.rect(screen, PLAYER_COL, player,  border_radius=8)
    pygame.draw.rect(screen, AI_COL,     ai_rect, border_radius=8)

    # ball
    pygame.draw.ellipse(screen, current_ball_col, ball_rect)
    # bright specular dot
    spec = pygame.Rect(int(ball_x) - 5, int(ball_y) - 5, 7, 7)
    pygame.draw.ellipse(screen, (255, 255, 255), spec)


def draw_game_over():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 175))
    screen.blit(overlay, (0, 0))

    # Determine colours based on winner
    if "PLAYER" in winner_text:
        wc = PLAYER_COL
    else:
        wc = AI_COL

    # Trophy emoji substitute  — a simple star polygon
    draw_star(screen, WIDTH//2, HEIGHT//2 - 130, 36, wc)

    w_surf = winner_font.render(winner_text, True, wc)
    shadow_text(screen, winner_font, winner_text, wc,
                WIDTH//2 - w_surf.get_width()//2,
                HEIGHT//2 - 80)

    # Score summary
    summary = sub_font.render(
        f"{player_score}  —  {ai_score}", True, WHITE)
    screen.blit(summary, (WIDTH//2 - summary.get_width()//2, HEIGHT//2 + 12))

    # Restart prompt — blink
    if int(time.time() * 2) % 2 == 0:
        r_surf = sub_font.render("Press  R  to play again", True, DIM_WHITE)
        screen.blit(r_surf, (WIDTH//2 - r_surf.get_width()//2, HEIGHT//2 + 68))


def draw_star(surface, cx, cy, r, color):
    """Draw a simple 5-pointed star."""
    pts = []
    for i in range(10):
        angle = math.pi / 2 + i * math.pi / 5
        radius = r if i % 2 == 0 else r * 0.42
        pts.append((cx + math.cos(angle) * radius,
                    cy - math.sin(angle) * radius))
    pygame.draw.polygon(surface, color, pts)


# ─────────────────── AI BRAIN ─────────────────

def move_ai():
    global ai_error_offset, ai_lazy_timer, ai_drift_phase

    # Only chase the ball when it's heading toward the AI side
    if ball_vx > 0:
        # Predict rough landing y (simple linear extrapolation, no bounce calc)
        time_to_reach = max(1, (AI_X - ball_x) / max(abs(ball_vx), 1))
        predicted_y   = ball_y + ball_vy * time_to_reach * 0.55  # under-predict

        # Random lazy period  — AI loses track occasionally
        if random.random() < 0.012:
            ai_lazy_timer     = random.uniform(0.4, 1.1)
            ai_error_offset   = random.uniform(-55, 55)

        if ai_lazy_timer > 0:
            ai_lazy_timer -= clock.get_time() / 1000.0
            target_y = ai_rect.centery + ai_error_offset
        else:
            # Smooth sinusoidal drift adds organic imperfection
            ai_drift_phase += 0.04
            drift  = math.sin(ai_drift_phase) * 18
            target_y = predicted_y + drift + random.uniform(-12, 12)
    else:
        # Ball moving away — drift toward centre lazily
        target_y = ARENA_TOP + ARENA_H // 2

    # Lerp toward target  — feels smooth
    diff = target_y - ai_rect.centery
    step = min(abs(diff), AI_BASE_SPEED) * (1 if diff > 0 else -1)
    ai_rect.y += step
    clamp_paddle(ai_rect)


# ─────────────────── INIT ─────────────────────
reset_ball()

# ─────────────────── MAIN LOOP ────────────────
running = True
while running:
    dt = clock.tick(60)

    # ── Events ──────────────────────────────
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    keys = pygame.key.get_pressed()

    # ── Restart ─────────────────────────────
    if game_over and keys[pygame.K_r]:
        player_score  = 0
        ai_score      = 0
        game_over     = False
        winner_text   = ""
        player.y      = HEIGHT//2 - PAD_H//2
        ai_rect.y     = HEIGHT//2 - PAD_H//2
        reset_ball()

    # ── Player movement ─────────────────────
    if not game_over:
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            player.y -= PLAYER_SPEED
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            player.y += PLAYER_SPEED
        clamp_paddle(player)

        # ── AI movement ─────────────────────
        move_ai()

        # ── Ball movement ───────────────────
        ball_x += ball_vx
        ball_y += ball_vy

        # Wall bounce (top / bottom of arena)
        if ball_y - BALL_HALF <= ARENA_TOP:
            ball_y  = ARENA_TOP + BALL_HALF
            ball_vy = abs(ball_vy)
        if ball_y + BALL_HALF >= HEIGHT:
            ball_y  = HEIGHT - BALL_HALF
            ball_vy = -abs(ball_vy)

        # ── Paddle collisions ───────────────
        ball_rect = pygame.Rect(int(ball_x) - BALL_HALF,
                                int(ball_y) - BALL_HALF,
                                BALL_SIZE, BALL_SIZE)

        if ball_vx < 0 and ball_rect.colliderect(player):
            # Reposition to avoid sticking
            ball_x    = player.right + BALL_HALF + 1
            # Angle deflection based on hit position
            rel       = (ball_y - player.centery) / (PAD_H / 2)
            ball_vx   = abs(ball_vx) * 1.04
            ball_vy   = rel * 7.5
            ball_vx   = min(ball_vx, 18)          # cap speed

        if ball_vx > 0 and ball_rect.colliderect(ai_rect):
            ball_x    = ai_rect.left - BALL_HALF - 1
            rel       = (ball_y - ai_rect.centery) / (PAD_H / 2)
            ball_vx   = -abs(ball_vx) * 1.04
            ball_vy   = rel * 7.5
            ball_vx   = max(ball_vx, -18)

        # ── Scoring ─────────────────────────
        if ball_x - BALL_HALF <= 0:
            ai_score += 1
            reset_ball()

        if ball_x + BALL_HALF >= WIDTH:
            player_score += 1
            reset_ball()

        # ── Check winner ────────────────────
        if player_score >= WIN_SCORE:
            game_over   = True
            winner_text = "PLAYER  WINS!"
        elif ai_score >= WIN_SCORE:
            game_over   = True
            winner_text = "AI  WINS!"

    # ── Ball colour cycle ────────────────────
    if time.time() - last_color_time > 5:
        color_index      = (color_index + 1) % len(BALL_PALETTE)
        current_ball_col = BALL_PALETTE[color_index]
        last_color_time  = time.time()

    # ── Draw ─────────────────────────────────
    draw_background()
    draw_header()
    draw_game_objects()

    if game_over:
        draw_game_over()

    pygame.display.flip()

pygame.quit()
sys.exit()