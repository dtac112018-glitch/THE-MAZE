#!/usr/bin/env python3
"""THE MAZE — progressive 3D horror maze (Ursina + pygame + real KDE dialogs).

Stage 0 EASY   : warm maze, your "let him go" music loops, green door.
Stage 1 MEDIUM : music dies, cold gray maze, faint door. Near the door -> black
                 screen + a REAL blank KDE window with a "???" button.
Stage 2 HORROR : click "???" -> blood-red walls, black floor/ceiling, Plasma
                 wallpaper turns black, random creepy sounds, flashlight only.
Lose (reach horror door / try to quit) -> door falls, jumpscare face + 2s
scream; after 1 second a REAL KDE dialog asks before the actual kernel panic.

Real crash guard:
  * Default: the crash only fires after you click "CRASH SYSTEM NOW" in the
    KDE dialog (nothing crashes silently).
  * Explicit opt-in on a disposable machine only:
        UNSAFE_AUTO_PANIC=1 python3 horror_maze.py
    then the panic fires automatically 1s after the jumpscare.

Kernel panic requires sysrq enabled on Fedora:
        sudo sysctl -w kernel.sysrq=1
(pkexec pops the graphical KDE password prompt.)
"""
import os, sys, random, math, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ASSETS = os.path.join(HERE, "assets")

def asset(name):
    return os.path.join(ASSETS, name)

# ---------------- audio (pygame: keeps running during Qt modal dialogs) ----
import pygame
pygame.mixer.init()

SFX = {}
for _name in ("scream", "drone", "scrape", "whisper", "thud"):
    try:
        SFX[_name] = pygame.mixer.Sound(asset(_name + ".wav"))
    except Exception:
        SFX[_name] = None
if SFX.get("scream"):
    SFX["scream"].set_volume(0.9)
for _n in ("drone", "scrape", "whisper", "thud"):
    if SFX.get(_n):
        SFX[_n].set_volume(0.45)

AUTO_PANIC = os.environ.get("UNSAFE_AUTO_PANIC") == "1"

# ---------------- real KDE desktop integration ------------------------------
import kde_integration as kde

# ---------------- 3D engine -------------------------------------------------
from ursina import (Ursina, Entity, Text, color, DirectionalLight,
                    AmbientLight, PointLight, camera, window, application,
                    invoke, destroy)
from ursina.prefabs.first_person_controller import FirstPersonController

app = Ursina(title="THE MAZE")
window.exit_button.enabled = False

# ---------------- state ------------------------------------------------------
stage = 0                 # 0 easy, 1 medium, 2 horror
scared = False            # jumpscare sequence active
panic_accepted = False
maze_entities = []
stage_lights = []
door = None
player = None
maze_grid = None
maze_w = maze_h = 0
prev_x = prev_z = 0.0
next_noise_t = 0.0
scare_start_t = 0.0
scream_loop_t = 0.0

# overlays
fade = Entity(parent=camera.ui, model="quad",
               color=color.rgba(0, 0, 0, 0), scale=2, z=-10)
face = Entity(parent=camera.ui, model="quad", texture=asset("scare_face.png"),
              color=color.white, scale=(1.8, 1.2, 1), z=-5, enabled=False)
hint = Text(parent=camera.ui, text="", position=(-0.82, -0.42),
            scale=0.85, color=color.rgba(225, 225, 225, 200))

# ---------------- maze generation -------------------------------------------
def gen_maze(w, h):
    grid = [[1] * h for _ in range(w)]
    stack = [(1, 1)]
    grid[1][1] = 0
    while stack:
        x, y = stack[-1]
        options = []
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            nx, ny = x + dx, y + dy
            if 0 < nx < w - 1 and 0 < ny < h - 1 and grid[nx][ny] == 1:
                options.append((dx, dy, nx, ny))
        if not options:
            stack.pop()
            continue
        dx, dy, nx, ny = random.choice(options)
        grid[x + dx // 2][y + dy // 2] = 0
        grid[nx][ny] = 0
        stack.append((nx, ny))
    return grid

# ---------------- stage styles ----------------------------------------------
STYLES = {
    0: dict(w=15, h=15,
            wall=color.rgb(196, 170, 132),
            floor=color.rgb(140, 118, 92),
            ceil=color.rgb(205, 196, 178),
            door=color.rgb(70, 200, 110),
            ambient=0.75, fog=color.rgb(210, 195, 170),
            bg=color.rgb(210, 195, 170),
            hint="Find the glowing door.  WASD = move, mouse = look, ESC = quit"),
    1: dict(w=15, h=15,
            wall=color.rgb(118, 116, 114),
            floor=color.rgb(66, 64, 62),
            ceil=color.rgb(58, 56, 54),
            door=color.rgb(120, 130, 150),
            ambient=0.28, fog=color.rgb(40, 38, 38),
            bg=color.rgb(28, 27, 27),
            hint="..."),
    2: dict(w=19, h=19,
            wall=color.rgb(72, 8, 8),
            floor=color.rgb(8, 8, 8),
            ceil=color.rgb(4, 4, 4),
            door=color.rgb(140, 10, 10),
            ambient=0.06, fog=color.rgb(10, 0, 0),
            bg=color.rgb(2, 0, 0),
            hint="you should not be here"),
}

# ---------------- building ---------------------------------------------------
def clear_stage():
    global maze_entities, stage_lights, door
    for e in maze_entities:
        destroy(e)
    for l in stage_lights:
        destroy(l)
    maze_entities, stage_lights, door = [], [], None

def build_stage(n):
    global door, next_noise_t
    clear_stage()
    s = STYLES[n]
    w, h = s["w"], s["h"]
    grid = gen_maze(w, h)
    window.color = s["bg"]

    # floor + ceiling
    maze_entities.append(Entity(model="plane", scale=(w, 1, h), y=0,
                                color=s["floor"], double_sided=True))
    maze_entities.append(Entity(model="plane", scale=(w, 1, h), y=2,
                                color=s["ceil"], double_sided=True))
    # walls
    for i in range(w):
        for j in range(h):
            if grid[i][j] == 1:
                maze_entities.append(Entity(
                    model="cube", collider="box",
                    position=(i - w // 2, 1, j - h // 2),
                    scale=(1.03, 2, 1.03), color=s["wall"]))
    # lights
    stage_lights.append(AmbientLight(color=color.white, intensity=s["ambient"]))
    if n == 0:
        dl = DirectionalLight(rotation=(45, -35, 0), intensity=0.6)
        stage_lights.append(dl)
    if n == 2:
        # flashlight attached to the player
        stage_lights.append(PointLight(parent=player, position=(0, 0.4, 0.6),
                                       color=color.rgb(255, 110, 80),
                                       intensity=2.2, distance=9))
    # remember grid for manual wall collision
    global maze_grid, maze_w, maze_h, prev_x, prev_z
    maze_grid, maze_w, maze_h = grid, w, h
    # farthest open cell = the exit (always reachable)
    ei, ej = max(((i, j) for i in range(w) for j in range(h)
                  if grid[i][j] == 0), key=lambda p: p[0] + p[1])
    ex, ez = ei - w // 2, ej - h // 2
    door = Entity(model="cube", position=(ex, 0.9, ez),
                   scale=(0.9, 1.8, 0.18), color=s["door"], collider="box")
    maze_entities.append(door)
    stage_lights.append(PointLight(position=(ex, 1.4, ez),
                                   color=s["door"], intensity=1.6, distance=4))
    # player reset
    sx, sz = 1 - w // 2, 1 - h // 2
    player.position = (sx, 0.5, sz)
    player.rotation = (0, 0, 0)
    prev_x, prev_z = sx, sz
    hint.text = s["hint"]
    hint.enabled = True
    next_noise_t = time.time() + random.uniform(2, 4)

# ---------------- audio helpers ----------------------------------------------
def start_easy_music():
    try:
        pygame.mixer.music.load(asset("let_him_go.mp3"))
        pygame.mixer.music.set_volume(0.45)
        pygame.mixer.music.play(loops=-1)
    except Exception as e:
        print("music failed:", e)

def stop_music():
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass

def start_drone():
    if SFX.get("drone"):
        SFX["drone"].play(loops=-1)

def stop_drone():
    if SFX.get("drone"):
        SFX["drone"].stop()

# ---------------- flow --------------------------------------------------------
def set_stage(n):
    global stage
    stage = n
    if n == 0:
        build_stage(0)
        start_easy_music()
    elif n == 1:
        stop_music()
        build_stage(1)
    elif n == 2:
        stop_music()
        kde.set_black_wallpaper()
        build_stage(2)
        start_drone()

def fade_to(callback, out=0.35, wait=0.42):
    fade.animate_color(color.rgba(0, 0, 0, 255), duration=out)
    def _go():
        callback()
        fade.animate_color(color.rgba(0, 0, 0, 0), duration=0.4)
    invoke(_go, delay=wait)

def on_reach_exit():
    global stage
    if scared:
        return
    if stage == 0:
        fade_to(lambda: set_stage(1))
    elif stage == 1:
        fade_to(show_mystery_dialog)
    elif stage == 2:
        scare_sequence("exit")

def show_mystery_dialog():
    # real blank KDE window with the "???" button
    kde.mystery_dialog(on_accept=lambda: (set_stage(2),
                       fade.animate_color(color.rgba(0, 0, 0, 0), duration=0.6)))

# ---------------- jumpscare + panic -------------------------------------------
def scare_sequence(kind):
    global scared, scare_start_t, scream_loop_t
    if scared:
        return
    scared = True
    scare_start_t = time.time()
    scream_loop_t = time.time()
    stop_drone()
    hint.enabled = False
    if door:
        door.animate_rotation((85, 0, 0), duration=0.5)
    face.enabled = True
    if SFX.get("scream"):
        SFX["scream"].play()
    invoke(ask_panic, delay=1.0)

def ask_panic():
    global panic_accepted
    if AUTO_PANIC:
        panic_accepted = True
        kde.execute_kernel_panic()
        return
    if kde.panic_confirmed():
        panic_accepted = True
        kde.execute_kernel_panic()
    # "No" -> the face stays up and the scream keeps looping in update()

def clean_exit():
    stop_music()
    stop_drone()
    kde.restore_wallpaper()
    try:
        pygame.mixer.quit()
    except Exception:
        pass
    application.quit()

def on_quit_request():
    if stage == 2 and not scared:
        scare_sequence("close")
    else:
        clean_exit()

def cell_blocked(x, z):
    if maze_grid is None:
        return False
    i = int(round(x + maze_w // 2))
    j = int(round(z + maze_h // 2))
    if i < 0 or j < 0 or i >= maze_w or j >= maze_h:
        return True
    return maze_grid[i][j] == 1


# ---------------- Ursina hooks ------------------------------------------------
def update():
    global next_noise_t, scream_loop_t, prev_x, prev_z
    if player:
        # manual wall collision: revert to previous spot if inside a wall
        if cell_blocked(player.x, player.z):
            player.x, player.z = prev_x, prev_z
        else:
            prev_x, prev_z = player.x, player.z
        # proximity to the exit door
        if door and not scared:
            d = math.hypot(player.x - door.x, player.z - door.z)
            if d < 2.0:
                on_reach_exit()
        # horror stage: random creepy sounds at random times
        if stage == 2 and not scared and time.time() >= next_noise_t:
            choices = [SFX.get("scrape"), SFX.get("whisper"), SFX.get("thud")]
            choices = [c for c in choices if c]
            if choices:
                random.choice(choices).play()
            next_noise_t = time.time() + random.uniform(2.5, 7.5)
        # jumpscare: camera shake + scream buffer loop while waiting
        if scared:
            camera.rotation_z = math.sin(time.time() * 35) * 3.0
            if not panic_accepted and time.time() - scream_loop_t > 2.1:
                if SFX.get("scream"):
                    SFX["scream"].play()
                scream_loop_t = time.time()
        else:
            camera.rotation_z = 0

def input(key):
    if key == "escape":
        on_quit_request()

# intercept window X close
try:
    app.accept("window-close", on_quit_request)
except Exception:
    pass

# ---------------- boot ---------------------------------------------------------
player = FirstPersonController(position=(0, 0.5, 0), speed=4.5,
                               gravity=0, collider="box")
set_stage(0)

if not AUTO_PANIC:
    print("NOTE: real kernel panic only fires after the KDE 'CRASH SYSTEM NOW' "
          "button. Set UNSAFE_AUTO_PANIC=1 to auto-fire (disposable machine only).")
print("Need sysrq for the panic:  sudo sysctl -w kernel.sysrq=1")

app.run()
