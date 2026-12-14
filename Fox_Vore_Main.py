import pygame, math, random, json, os, sys, traceback, time
import config
from config import (
    W, H, screen, clock, BASE_DIR, BUNDLE_DIR, SAVE_DIR, MODS_DIR,
    FEED_SAVE_PATH, LANGS, tr, set_lang, cycle_lang, toggle_hints, get_font, organ_fonts
)

from tract import (
    PATH, SEGS, SEGLEN, CUM, TOTAL, S_ESO, S_PYL, S_ILEO, S_CARD, S_ANUS,
    ZONE_COL, get_zone_name, seg_color, sub_name, shade,
    OUTLINE, PLAYER_R, ACID_START, ACID_MIN, ACID_RATE,
    CHEWS, TONGUE_T, TONGUE_DUR, TONGUE_R, TONGUE_REST,
    GALL, PANC, MES_ROOT, LIVER, SPLEEN, HEART, LUNG_L, LUNG_R,
    KIDNEY_R, KIDNEY_L, BLADDER_EMPTY, BLADDER_FULL, SPINE_X,
    POOP_BTN, SKIP_CHYME_BTN, LAYER_BTN, ORGAN_BTN, FRONT_BTN, BACK_BTN, ORGAN_LAYERS,
    seg_closest, locate, path_point, zone_idx_at, MUCUS, VILLI, FOLDS
)

from sprites import draw_fox, draw_rabbit
import graphics

from mods import (
    CUSTOM_PREY, MOD_SCRIPTS, DISABLED_MODS,
    API, trigger_hook, open_mods_folder, load_mods
)

from world import iter_generate_world, is_blocked

F, FS, FMID, FBIG = config.F, config.FS, config.FMID, config.FBIG

def save_feed_state():
    if MODE != 'feed':
        return
    data = {
        "world_time": world_time,
        "world_seed": world_seed,
        "fox_x": fox_x,
        "fox_y": fox_y,
        "fox_facing": fox_facing,
        "fox_sleeping": fox_sleeping,
        "rectum_fill": rectum_fill,
        "bladder_fill": bladder_fill,
        "urine_conc": urine_conc,
        "water_gut": water_gut,
        "water_reserve": water_reserve,
        "nutrient_reserve": nutrient_reserve,
        "acid_level": acid_level,
        "poop_piles": [list(p) for p in poop_piles],
        "rectum_diet": rectum_diet,
        "rectum_diet_pooping": rectum_diet_pooping,
        "rectum_fill_start": rectum_fill_start,
        "fox_squat_timer": fox_squat_timer,
        "urine_piles": [list(u) for u in urine_piles],
        "bush_states": chunk_world.bush_states if chunk_world else {},
        "extra_puddles": [list(w) for w in chunk_world.extra_puddles] if chunk_world else [],
        "mod_data": API.custom_data,
        "rabbits": [
            {
                "mod_id": r.mod_id,
                "berry_type": getattr(r, "berry_type", None),
                "tint": r.tint,
                "x": r.x,
                "y": r.y,
                "vx": r.vx,
                "vy": r.vy,
                "state": r.state,
                "s": r.s,
                "digest": r.digest,
                "stomach_age": r.stomach_age,
                "transit_h": getattr(r, "transit_h", 0.0),
                "stomach_dx": r.stomach_dx,
                "stomach_dy": r.stomach_dy,
                "absorb": r.absorb,
                "last_absorb_s": r.last_absorb_s,
                "facing": r.facing
            }
            for r in feed_rabbits
        ]
    }
    try:
        with open(FEED_SAVE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def load_feed_state():
    global fox_x, fox_y, fox_facing, fox_sleeping, rectum_fill, bladder_fill, urine_conc
    global water_gut, water_reserve, nutrient_reserve, acid_level
    global poop_piles, urine_piles, water_puddles, trees, rocks, bushes, logs, burrows
    global feed_rabbits, rectum_diet
    global rectum_diet_pooping, rectum_fill_start, fox_squat_timer
    global world_time, world_seed
    if not os.path.exists(FEED_SAVE_PATH):
        return False
    try:
        with open(FEED_SAVE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        world_time = float(data.get("world_time", 8.0))
        world_seed = data.get("world_seed", world_seed)
        fox_x = float(data.get("fox_x", 1500.0))
        fox_y = float(data.get("fox_y", 1000.0))
        fox_facing = int(data.get("fox_facing", -1))
        fox_sleeping = bool(data.get("fox_sleeping", False))
        rectum_fill = float(data.get("rectum_fill", 0.0))
        rectum_diet = data.get("rectum_diet", {"rabbits": 0, "mod_prey": 0, "water": 0.0})
        rectum_diet_pooping = data.get("rectum_diet_pooping", {})
        rectum_fill_start = float(data.get("rectum_fill_start", 0.0))
        fox_squat_timer = float(data.get("fox_squat_timer", 0.0))
        bladder_fill = float(data.get("bladder_fill", 0.0))
        urine_conc = float(data.get("urine_conc", 0.45))
        water_gut = float(data.get("water_gut", 0.0))
        water_reserve = float(data.get("water_reserve", 0.0))
        nutrient_reserve = float(data.get("nutrient_reserve", 0.0))
        acid_level = float(data.get("acid_level", ACID_START))
        poop_piles = [
            [
                float(p[0]), float(p[1]), float(p[2]),
                float(p[3]) if len(p) > 3 else 10.0,
                p[4] if len(p) > 4 else {}
            ]
            for p in data.get("poop_piles", [])
        ]
        urine_piles = [list(u) for u in data.get("urine_piles", [])]
        if chunk_world is not None:
            chunk_world.bush_states = data.get("bush_states", {})
            chunk_world.extra_puddles = [tuple(w) for w in data.get("extra_puddles", [])]
            chunk_world.chunks.clear()
            trees, rocks, bushes, logs, burrows, water_puddles = chunk_world.collect_objects_around(fox_x, fox_y, radius_chunks=1)
        API.custom_data = data.get("mod_data", {})
        feed_rabbits = []
        for rd in data.get("rabbits", []):
            mid = rd.get("mod_id")
            b_type_saved = rd.get("berry_type")
            mdata = next((m for m in CUSTOM_PREY if m["id"] == mid), None) if mid else None
            r = FeedRabbit(rd.get("x", 1500.0), rd.get("y", 1000.0), mod_data=mdata, berry_type=b_type_saved)
            r.tint = int(rd.get("tint", 0))
            r.vx = float(rd.get("vx", 0.0))
            r.vy = float(rd.get("vy", 0.0))
            r.state = rd.get("state", "outside")
            r.s = float(rd.get("s", 0.0))
            r.digest = float(rd.get("digest", 0.0))
            r.stomach_age = float(rd.get("stomach_age", 0.0))
            r.transit_h = float(rd.get("transit_h", 0.0))
            r.stomach_dx = float(rd.get("stomach_dx", 0.0))
            r.stomach_dy = float(rd.get("stomach_dy", 0.0))
            r.absorb = float(rd.get("absorb", 0.0))
            r.last_absorb_s = float(rd.get("last_absorb_s", CUM[6]))
            r.facing = int(rd.get("facing", 1))
            if r.state == "outside" and is_blocked(r.x, r.y, 14, trees, rocks, logs, water_puddles):
                for _ in range(25):
                    tx_f = max(80.0, min(2920.0, r.x + random.uniform(-90, 90)))
                    ty_f = max(80.0, min(1920.0, r.y + random.uniform(-90, 90)))
                    if not is_blocked(tx_f, ty_f, 14, trees, rocks, logs, water_puddles):
                        r.x, r.y = tx_f, ty_f
                        break
            feed_rabbits.append(r)
        return True
    except Exception:
        return False

organ_layer = 'all'

# ---------- состояние ----------
player = pygame.Vector2(0,0); player_vel = pygame.Vector2(0,0); cam = pygame.Vector2(0,0)
zoom = 1.0; hp = 100; state = 'menu'; sel = 0; settings_sel = 0; MODE = 'soft'
t_intro = 0.0; t_play = 0.0; win_t = 0.0; poop_t = 0.0
shake = 0.0; MSG = ''; MSG_T = 0.0; prev_zone = ''; hit_chews = set(); warn_chews = set()
gate_msg_cd = 0.0; particles = []
track_idx = 0; track_s = 0.0; swallowed = False
pressure = 0.0; anus_open = False; anus_hinted = False
tongue_pos = None
acid_level = ACID_START; acid_warned = False
chyme_s = 0.0; chyme_t = 0.0; chyme_flags = set()
chyme_digest = 0.0        
chyme_released = False    
chyme_mass = 1.0          
SHAKE_OX, SHAKE_OY = 0, 0
stomach_squeeze = 0.0
pylorus_open_amt = 0.0
cardia_open_amt = 0.0
ileocecal_open_amt = 0.0
prev_squeeze = 0.0
intestine_wave = 0.0      
tract_focus_s = 0.0       

# --- Состояние для режима 3 ---
feed_rabbits = []
feed_camera = 0
feed_cam_offset = pygame.Vector2(0, 0)
feed_zoom_factor = 1.0
rectum_fill = 0.0
rectum_fill_start = 0.0
fox_x = 1500.0
fox_y = 1000.0
fox_facing = -1
fox_squat_timer = 0.0
rectum_relax_timer = 0.0
fox_idle_timer = 0.0
fox_sleeping = False
time_paused = False
world_time = 8.0
last_real_time = time.perf_counter()
poop_piles = []
rectum_diet = {"rabbits": 0, "mod_prey": 0, "berries": 0, "berry_type": 0, "water": 0.0, "age": 0.0, "layers": []}
rectum_diet_pooping = {}
intestine_toggle = 'si'

# Вода, моча и таймеры
water_puddles = [(1200, 800, 80, 40), (2000, 1500, 100, 50), (800, 1600, 70, 35)]
urine_piles = []
bladder_fill = 0.0
urine_conc = 0.45    # 0.0 = светлая (от воды), 1.0 = тёмно-янтарная (от еды и долгого удержания)
water_gut = 0.0      # выпитая вода в ЖКТ до всасывания
water_reserve = 0.0  # всосавшаяся вода в крови, ожидающая фильтрации почками
nutrient_reserve = 0.0  # условный запас всосавшихся питательных веществ
peeing_timer = 0.0
drinking_timer = 0.0
eating_berry_anim = None
eating_prey_anim = None
urinary_front = False
feed_front_visible = True
feed_back_visible = True
show_minimap = True

# Сгенерированный мир песочницы и состояние экрана загрузки
world_seed = None
world_bg = None
chunk_world = None
rocks = []
bushes = []
logs = []
burrows = []
burrow_spawn_timer = 6.0
load_gen = None
load_progress = 0.0
load_status = ""
load_force_new = False

trees = []

class FeedRabbit:
    def __init__(self, x, y, mod_data=None, berry_type=None):
        self.tint = random.randint(0, 5)
        self.x = x
        self.y = y
        self.stand_up = False
        self.hiding_bush = None
        self.hide_decide_cd = 0.0
        self.berry_type = berry_type
        self.mod_id = mod_data["id"] if mod_data else None
        self.sprite_r = mod_data["sprite_r"] if mod_data else None
        self.sprite_l = mod_data["sprite_l"] if mod_data else None
        self.base_speed = float(mod_data["speed"]) if mod_data else 50.0
        if berry_type is not None:
            self.stool_fill = 0.12
            self.digest_time = 24.0
        else:
            self.stool_fill = float(mod_data["stool_fill"]) if mod_data else 0.25
            self.digest_time = float(mod_data["digest_time"]) if mod_data else 45.0
        self.stool_color = mod_data.get("stool_color") if mod_data else None

        self.vx = random.uniform(-self.base_speed, self.base_speed)
        self.vy = random.uniform(-self.base_speed, self.base_speed)
        self.state = 'outside'
        self.s = 0.0
        self.digest = 0.0
        self.stomach_age = 0.0
        self.transit_h = 0.0
        self.stomach_dx = random.uniform(-34, 34)
        self.stomach_dy = random.uniform(-24, 24)
        self.absorb = 0.0
        self.last_absorb_s = 0.0
        self.hop_timer = random.random() * 2.0
        self.facing = 1 if random.random() > 0.5 else -1

def update_shake():
    global SHAKE_OX, SHAKE_OY
    if shake > 0:
        SHAKE_OX = random.uniform(-1,1)*shake*14
        SHAKE_OY = random.uniform(-1,1)*shake*14
    else:
        SHAKE_OX, SHAKE_OY = 0, 0

def set_msg(text, dur=2.6):
    global MSG, MSG_T
    MSG, MSG_T = text, dur

API.bind(globals(), set_msg, FeedRabbit)
load_mods()

def reset(to_state):
    global player, cam, zoom, hp, state, t_intro, t_play, win_t, shake, poop_t
    global MSG, MSG_T, prev_zone, hit_chews, warn_chews, particles
    global track_idx, track_s, swallowed, pressure, anus_open, anus_hinted
    global tongue_pos, acid_level, acid_warned, chyme_s, chyme_t, chyme_flags
    global chyme_digest, chyme_released, stomach_squeeze, prev_squeeze, pylorus_open_amt, cardia_open_amt, chyme_mass, intestine_wave, tract_focus_s
    player = pygame.Vector2(PATH[0][0] + 15, PATH[0][1] + 8)
    player_vel = pygame.Vector2(0, 0)
    cam = player.copy(); zoom = 1.9; hp = 100
    state = to_state; t_intro = 0.0; t_play = 0.0; win_t = 0.0; poop_t = 0.0
    shake = 0.0; MSG=''; MSG_T=0.0; prev_zone=''; hit_chews=set(); warn_chews=set(); particles=[]
    track_idx = 0; track_s = 0.0; swallowed = False
    pressure = 0.0; anus_open = False; anus_hinted = False
    tongue_pos = None
    acid_level = ACID_START; acid_warned = False
    chyme_s = 0.0; chyme_t = 0.0; chyme_flags = set()
    chyme_digest = 0.0; chyme_released = False
    stomach_squeeze = 0.0; prev_squeeze = 0.0
    pylorus_open_amt = 0.0
    cardia_open_amt = 0.0
    ileocecal_open_amt = 0.0
    chyme_mass = 1.0; intestine_wave = 0.0
    tract_focus_s = 0.0
    if to_state == 'play':
        set_msg(tr("msg_in_mouth"))

def start_mode(m):
    global MODE
    MODE = ('soft', 'hard')[m]
    reset('intro')

def _finish_feed_start(force_new=False):
    """Завершает запуск песочницы после генерации карты."""
    global state, feed_rabbits, rectum_fill, fox_x, fox_y, fox_facing
    global poop_piles, urine_piles, bladder_fill, water_gut, water_reserve, urine_conc
    global nutrient_reserve, acid_level, world_time, last_real_time, MSG, MSG_T

    if force_new or not load_feed_state():
        world_time = 8.0
        API.custom_data = {}
        feed_rabbits = []
        rectum_fill = 0.0
        globals()["rectum_diet"] = {"rabbits": 0, "mod_prey": 0, "berries": 0, "berry_type": 0, "water": 0.0, "age": 0.0, "layers": []}
        globals()["rectum_diet_pooping"] = {}
        globals()["rectum_fill_start"] = 0.0
        fox_x = 1500.0
        fox_y = 1000.0
        fox_facing = -1
        globals()["fox_sleeping"] = False
        poop_piles = []
        urine_piles = []
        bladder_fill = 0.0
        urine_conc = 0.45
        water_gut = 0.0
        water_reserve = 0.0
        nutrient_reserve = 0.0
        acid_level = ACID_START

    last_real_time = time.perf_counter()
    MSG = tr("msg_feed_start")
    MSG_T = 6.0
    state = 'feed'
    trigger_hook("on_sandbox_start")


def start_feed_mode(force_new=False):
    """Запускает пошаговую генерацию мира, не блокируя игровой цикл."""
    global state, feed_rabbits, feed_camera, rectum_fill, MSG, MSG_T, t_play, MODE
    global fox_x, fox_y, poop_piles, fox_squat_timer, intestine_toggle, fox_facing, acid_level
    global water_puddles, urine_piles, bladder_fill, water_gut, water_reserve, nutrient_reserve, peeing_timer, drinking_timer, urinary_front, organ_layer
    global world_time, world_seed, load_gen, load_progress, load_status, load_force_new
    global world_bg, trees, rocks, bushes, burrows, burrow_spawn_timer

    MODE = 'feed'
    state = 'loading'
    feed_camera = 0
    fox_squat_timer = 0.0
    intestine_toggle = 'si'
    peeing_timer = 0.0
    drinking_timer = 0.0
    urinary_front = False
    organ_layer = 'all'
    t_play = 0.0
    load_force_new = bool(force_new)
    load_progress = 0.0
    load_status = tr("load_prep")

    seed_to_use = None
    if not force_new and os.path.exists(FEED_SAVE_PATH):
        try:
            with open(FEED_SAVE_PATH, "r", encoding="utf-8") as f:
                seed_to_use = json.load(f).get("world_seed")
        except Exception:
            seed_to_use = None

    load_gen = iter_generate_world(seed_to_use)

def _push_rectum_layer(kind, rgb=None, transit_h=1.2, moisture=0.45, berry_type=None):
    """Записывает или смешивает поступившую массу с верхним слоем в прямой кишке."""
    layers = rectum_diet.setdefault("layers", [])
    is_berry = kind.startswith("berry_")
    is_rabbit = (kind == "rabbit")

    # Если верхний слой совсем свежий (< 0.35 игрового часа) — порции частично перемешиваются в ампуле
    if layers and layers[-1].get("age", 0.0) < 0.35 and rgb is None and layers[-1].get("rgb") is None:
        top = layers[-1]
        w_cnt = top.get("parts", 1)
        new_cnt = w_cnt + 1
        top["moisture"] = (top.get("moisture", 0.45) * w_cnt + moisture) / new_cnt
        top["transit_h"] = (top.get("transit_h", 1.2) * w_cnt + transit_h) / new_cnt
        b_add = 1.0 if is_berry else 0.0
        bone_add = 0.42 if is_rabbit else 0.0
        top["berry_ratio"] = (top.get("berry_ratio", 0.0) * w_cnt + b_add) / new_cnt
        top["bone_ratio"] = (top.get("bone_ratio", 0.0) * w_cnt + bone_add) / new_cnt
        top["parts"] = new_cnt
        if is_berry and berry_type is not None:
            b_list = top.setdefault("berry_types", [])
            if int(berry_type) % 3 not in b_list:
                b_list.append(int(berry_type) % 3)
            top["mix_berry_kind"] = f"berry_{int(berry_type) % 3}"
            if top.get("kind", "").startswith("berry_") and top["kind"] != f"berry_{int(berry_type) % 3}":
                top["kind"] = "berry_mix"
        elif is_rabbit and top.get("kind", "").startswith("berry_"):
            # Ягоды смешались с кроликом в единую кашицу с шерстью и семечками
            top["mix_berry_kind"] = top["kind"]
            top["kind"] = "rabbit"
        return

    b_types = [int(berry_type) % 3] if (is_berry and berry_type is not None) else []
    layers.append({
        "kind": kind,
        "rgb": list(rgb) if rgb else None,
        "age": 0.0,
        "transit_h": round(float(transit_h), 2),
        "moisture": round(float(moisture), 2),
        "berry_ratio": 1.0 if is_berry else 0.0,
        "bone_ratio": 0.42 if is_rabbit else 0.0,
        "berry_types": b_types,
        "parts": 1,
    })
    if len(layers) > 6:
        layers.pop(0)

def try_poop():
    global rectum_fill, fox_squat_timer, rectum_diet
    if rectum_fill < 0.05:
        set_msg(tr("msg_cant_poop"), 2.5)
        return
    from Fox_PeesAndPoops import build_poop_diet_snapshot
    poop_size = 0.5 + rectum_fill * 1.5
    pile_x = fox_x - fox_facing * 48
    pile_y = fox_y + 38
    diet_snap = build_poop_diet_snapshot(rectum_diet)
    poop_piles.append([pile_x, pile_y, poop_size, 0.0, diet_snap])
    globals()["rectum_fill_start"] = rectum_fill
    globals()["rectum_diet_pooping"] = dict(diet_snap)
    rectum_diet = {"rabbits": 0, "mod_prey": 0, "berries": 0, "berry_type": 0, "water": 0.0, "age": 0.0, "layers": []}
    fox_squat_timer = 2.2
    feed_rabbits[:] = [r for r in feed_rabbits if r.state != 'rectum']
    set_msg(tr("msg_pooped"), 3.0)
    trigger_hook("on_poop")

def skip_to_poop():
    global state, poop_t, particles, MSG_T
    state = 'poop'
    poop_t = 0.0
    particles = []
    MSG_T = 0.0

def start_chyme():
    global state, chyme_s, chyme_t, chyme_flags, player, cam, particles
    global chyme_digest, chyme_released, acid_level, acid_warned, chyme_mass
    died_zone = PATH[track_idx][3]
    chyme_s = min(max(track_s, CUM[4]+20), CUM[25])
    chyme_t = 0.0; chyme_flags = set(); particles = []
    chyme_mass = 1.0
    if chyme_s > CUM[5]:                 
        chyme_digest = 1.0; chyme_released = True
    else:                                
        if died_zone != 'stomach':
            acid_level = ACID_START; acid_warned = False
        chyme_digest = 0.0; chyme_released = False
    player = path_point(chyme_s); cam = player.copy(); zoom = 1.35
    state = 'chyme'
    if died_zone in ('mouth', 'eso'):
        set_msg(tr("msg_chyme_swallowed"), 4.0)
    else:
        set_msg(tr("msg_chyme_dissolved"), 4.0)

def gates_now():
    return [
        (tr('gate_cardia'), S_CARD, 30, cardia_open_amt >= 0.72),
        (tr('gate_pylorus'), S_PYL, 34, (t_play % 7) < 3),
        (tr('gate_ileocecal'), S_ILEO, 34, ileocecal_open_amt >= 0.72)
    ]

# ---------- ХИМУС: внешний вид ----------
CHYME_STOPS = [
    (CUM[4],      (150,150,185), 1.00, 15),  
    (CUM[5],      (195,185,140), 1.00, 16),  
    (CUM[6]+30,   (185,185, 95), 0.90, 15),  
    (CUM[7]+30,   (175,150,105), 0.80, 14),  
    (CUM[12],     (160,130, 90), 0.65, 13),  
    (CUM[20],     (145,110, 72), 0.45, 12),  
    (CUM[24],     (125, 85, 50), 0.30, 12),  
    (CUM[28],     (105, 66, 36), 0.18, 11),  
    (CUM[30],     ( 95, 58, 30), 0.10, 11),
]
def chyme_look(s):
    st = CHYME_STOPS
    if s <= st[1][0]:
        f = chyme_digest     
        col = tuple(int(st[0][1][k]+(st[1][1][k]-st[0][1][k])*f) for k in range(3))
        liq = st[0][2]+(st[1][2]-st[0][2])*f
        rad = st[0][3]+(st[1][3]-st[0][3])*f
    elif s >= st[-1][0]: col, liq, rad = st[-1][1], st[-1][2], st[-1][3]
    else:
        for i in range(len(st)-1):
            if st[i][0] <= s <= st[i+1][0]:
                f = (s - st[i][0]) / max(1.0, st[i+1][0]-st[i][0])
                col = tuple(int(st[i][1][k]+(st[i+1][1][k]-st[i][1][k])*f) for k in range(3))
                liq = st[i][2]+(st[i+1][2]-st[i][2])*f
                rad = st[i][3]+(st[i+1][3]-st[i][3])*f
                break
    if   s < CUM[6]:  name = tr("chyme_look_1")
    elif s < CUM[9]:  name = tr("chyme_look_2")
    elif s < CUM[16]: name = tr("chyme_look_3")
    elif s < CUM[24]: name = tr("chyme_look_4")
    else:             name = tr("chyme_look_5")
    return col, liq, rad, name

def get_chym_miles():
    return [
        (CUM[6]+10, 'bile',   tr("mile_bile")),
        (CUM[6]+38, 'panc',   tr("mile_panc")),
        (CUM[11],   'absorb', tr("mile_absorb")),
        (CUM[20],   'li',     tr("mile_li")),
        (CUM[24],   'brown',  tr("mile_brown")),
        (CUM[28],   'rectum', tr("mile_rectum")),
    ]

def step_world_time(hours, advance_clock=True):
    """Единый шаг времени суток, созревания ягод и старения следов (используется и в игре, и в API модов)."""
    global world_time
    h = float(hours)
    if h <= 0.0:
        return
    if advance_clock:
        world_time = (world_time + h) % 24.0
    if chunk_world is not None:
        chunk_world.step_berries(h)
    else:
        for b in bushes:
            if len(b) >= 5 and b[2] < 5:
                b[4] += h
                while b[4] >= 3.5 and b[2] < 5:
                    b[2] += 1
                    b[4] -= 3.5
    for u in urine_piles[:]:
        u_conc = u[4] if len(u) > 4 else 0.5
        u[3] += h
        u[2] -= h * (16.0 - 4.0 * u_conc)
        if u[2] <= 0:
            urine_piles.remove(u)
    for p in poop_piles[:]:
        if len(p) < 4:
            p.extend([10.0, {}])
        elif p[3] >= 2.0:
            p[3] += h
            if p[3] >= 24.0:
                poop_piles.remove(p)

def step_physiology(hours):
    """Единый шаг физиологии (секреция сока, всасывание воды, фильтрация почек и старение масс)."""
    global acid_level, water_gut, water_reserve, nutrient_reserve, bladder_fill, urine_conc, rectum_fill
    h = max(0.0, float(hours))
    if h <= 0.0:
        return
    is_night = (world_time >= 22.0 or world_time < 5.0)
    rate = float(globals().get("metabolic_rate", 0.75 if (fox_sleeping or is_night) else 1.0))
    phys_h = h * rate

    if rectum_fill > 0.02:
        rectum_diet["age"] = rectum_diet.get("age", 0.0) + phys_h
        # Прямая кишка постепенно всасывает остаточную воду из кала, уплотняя его
        w_cur_r = rectum_diet.get("water", 0.0)
        if w_cur_r > 0.0:
            w_abs_r = min(w_cur_r, phys_h * 0.22)
            rectum_diet["water"] = max(0.0, w_cur_r - w_abs_r)
            water_reserve = min(2.0, water_reserve + w_abs_r * 0.6)
        for lyr in rectum_diet.get("layers", []):
            lyr["age"] = lyr.get("age", 0.0) + phys_h

    stomach_cnt = sum(1 for r in feed_rabbits if r.state == 'stomach')
    if stomach_cnt > 0:
        acid_level = max(ACID_MIN, acid_level - (340.0 + 45.0 * stomach_cnt) * phys_h)
    else:
        acid_level = min(ACID_START, acid_level + 115.0 * phys_h)

    gut_absorbed = min(water_gut, phys_h * 1.8)
    water_gut -= gut_absorbed
    water_reserve = min(2.0, water_reserve + gut_absorbed)

    filtered = min(water_reserve, phys_h * 0.42)
    water_reserve -= filtered
    if filtered > 0.0:
        incoming_conc = max(0.05, min(1.0, 0.42 + nutrient_reserve * 0.32 - water_reserve * 0.36))
        total_u = bladder_fill + filtered
        if total_u > 0.0:
            urine_conc = (urine_conc * bladder_fill + incoming_conc * filtered) / total_u
    bladder_fill = min(1.0, bladder_fill + filtered)

    if bladder_fill > 0.02:
        stasis_rate = 0.045 + 0.055 * bladder_fill + 0.04 * nutrient_reserve
        urine_conc = min(1.0, urine_conc + h * stasis_rate)
    else:
        urine_conc = 0.45

    nutrient_reserve = max(0.0, nutrient_reserve - phys_h * 0.10)
    rectum_fill = min(1.0, rectum_fill)

# ---------- Апдейт 3-го режима ----------
def update_feed(dt):
    global feed_camera, feed_cam_offset, feed_zoom_factor, rectum_fill, state, MSG_T, gate_msg_cd, cam, zoom, t_play, stomach_squeeze, intestine_wave, tract_focus_s, pylorus_open_amt, cardia_open_amt
    global feed_rabbits, fox_x, fox_y, fox_squat_timer, poop_piles, acid_level, fox_facing, fox_idle_timer, fox_sleeping
    global bladder_fill, urine_conc, water_gut, water_reserve, nutrient_reserve, peeing_timer, drinking_timer, urine_piles
    global world_time, last_real_time, burrow_spawn_timer
    
    now_real = time.perf_counter()
    real_dt = max(0.0, min(10.0, now_real - last_real_time))
    last_real_time = now_real

    t_play += dt
    if time_paused:
        game_hours_passed = 0.0
    else:
        time_speed = (4.0 / 60.0) if fox_sleeping else (1.0 / 60.0)  # 1 час = 60 сек (во сне в 4 раза быстрее)
        game_hours_passed = real_dt * time_speed
        world_time = (world_time + game_hours_passed) % 24.0

    is_night = (world_time >= 22.0 or world_time < 5.0)
    metabolic_rate = 0.75 if (fox_sleeping or is_night) else 1.0
    phys_hours = game_hours_passed * metabolic_rate

    MSG_T -= dt
    gate_msg_cd -= dt
    global rectum_relax_timer
    if fox_squat_timer > 0.0:
        fox_squat_timer = max(0.0, fox_squat_timer - dt)
        prog_poop = 1.0 - (fox_squat_timer / 2.2)
        rectum_fill = max(0.0, globals().get("rectum_fill_start", 0.0) * (1.0 - prog_poop))
        if fox_squat_timer == 0.0:
            rectum_fill = 0.0
            rectum_relax_timer = 0.65
    elif rectum_relax_timer > 0.0:
        rectum_relax_timer = max(0.0, rectum_relax_timer - dt)
    global eating_berry_anim, eating_prey_anim
    peeing_timer = max(0.0, peeing_timer - dt)
    drinking_timer = max(0.0, drinking_timer - dt)
    if eating_berry_anim is not None:
        eating_berry_anim["t"] += dt
        if eating_berry_anim["t"] >= 1.65:
            eating_berry_anim = None
    if eating_prey_anim is not None:
        eating_prey_anim["t"] += dt
        if eating_prey_anim["t"] >= 2.65:
            eating_prey_anim = None

    global trees, rocks, bushes, logs, burrows, water_puddles
    if chunk_world is not None:
        trees, rocks, bushes, logs, burrows, water_puddles = chunk_world.collect_objects_around(fox_x, fox_y, radius_chunks=1)
        chunk_world.step_berries(phys_hours)
    else:
        for b in bushes:
            if len(b) >= 5 and b[2] < 5:
                b[4] += phys_hours
                if b[4] >= 3.5:
                    b[2] += 1
                    b[4] = 0.0
    step_physiology(game_hours_passed)
    
    stomach_squeeze = max(0, math.sin(t_play * 1.8)) ** 2
    intestine_wave += dt * 5.0
    tract_focus_s = -1000 
    
    # Движение лисы на карте
    if feed_camera == 0:
        keys = pygame.key.get_pressed()
        mvx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        mvy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        if peeing_timer > 0 or fox_squat_timer > 0 or (eating_prey_anim is not None and eating_prey_anim["t"] < 1.55) or (eating_berry_anim is not None and eating_berry_anim["t"] < 0.95):
            mvx, mvy = 0, 0

        
        if mvx > 0: fox_facing = 1
        elif mvx < 0: fox_facing = -1
        
        # Проверка на питьё у водоёма или сбор ягод по клавише Q (захват добычи — по одиночному нажатию KEYDOWN)
        mouth_busy = any(r.state == 'mouth' and r.s < CUM[1] for r in feed_rabbits)
        if keys[pygame.K_q] and peeing_timer <= 0 and fox_squat_timer <= 0 and not mouth_busy:
            near_water = False
            if bladder_fill < 1.0:
                snout_x = fox_x + fox_facing * 72.0
                snout_y = fox_y + 42.0
                body_y = fox_y + 36.0
                for wx, wy, rx, ry in water_puddles:
                    d_snout = ((snout_x - wx) / max(1.0, rx)) ** 2 + ((snout_y - wy) / max(1.0, ry)) ** 2
                    d_body = ((fox_x - wx) / max(1.0, rx)) ** 2 + ((body_y - wy) / max(1.0, ry)) ** 2
                    if d_snout <= 1.06 and d_snout < d_body:
                        near_water = True
                        break
            if near_water:
                was_drinking = drinking_timer > 0.0
                drinking_timer = 0.2
                rectum_diet["water"] = min(1.0, rectum_diet["water"] + dt * 0.25)
                water_gut = min(1.25, water_gut + dt * 0.28)
                if not was_drinking:
                    trigger_hook("on_drink")
                mvx, mvy = 0, 0
            elif eating_berry_anim is None:
                head_x = fox_x + fox_facing * 44
                head_y = fox_y + 18
                stomach_cur = sum(1 for r in feed_rabbits if r.state in ('mouth', 'stomach'))
                for b in bushes:
                    if len(b) >= 4 and b[2] > 0 and math.hypot(head_x - b[0], head_y - b[1]) < 48:
                        if stomach_cur >= 30:
                            if gate_msg_cd <= 0:
                                set_msg(tr("msg_stomach_full"), 2.0)
                                gate_msg_cd = 2.5
                            break
                        b[2] -= 1
                        if chunk_world is not None:
                            chunk_world.record_bush_change(b)
                        b_type = b[3] % 3
                        eating_berry_anim = {"t": 0.0, "berry_type": b_type}
                        berry_item = FeedRabbit(fox_x, fox_y, berry_type=b_type)
                        berry_item.state = 'mouth'
                        berry_item.s = 0.0
                        feed_rabbits.append(berry_item)
                        water_gut = min(1.25, water_gut + 0.08)
                        set_msg(tr("msg_ate_berry"), 2.0)
                        trigger_hook("on_berry_eat", b_type)
                        mvx, mvy = 0, 0
                        break

        if mvx != 0:
            nx = fox_x + mvx * 300 * dt
            if not is_blocked(nx, fox_y + 36, 15, trees, rocks, logs, water_puddles):
                fox_x = nx

        if mvy != 0:
            ny = fox_y + mvy * 300 * dt
            if not is_blocked(fox_x, ny + 36, 15, trees, rocks, logs, water_puddles):
                fox_y = ny

        if mvx != 0 or mvy != 0 or drinking_timer > 0 or peeing_timer > 0 or fox_squat_timer > 0 or eating_prey_anim is not None or eating_berry_anim is not None:
            fox_idle_timer = 0.0
            if fox_sleeping:
                fox_sleeping = False
                trigger_hook("on_sleep_change", False)
        else:
            fox_idle_timer += dt
            
    # Камера внутри тела: автоматическая точка наблюдения + ограниченное ручное смещение.
    target_cam = pygame.Vector2(W/2, H/2)
    base_zoom = 1.0
    if feed_camera == 1:
        target_cam = path_point(CUM[1]); base_zoom = 2.2
    elif feed_camera == 2:
        target_cam = path_point(CUM[4]); base_zoom = 1.4
    elif feed_camera == 3:
        target_cam = path_point(CUM[12]); base_zoom = 0.9
    elif feed_camera == 4:
        target_cam = path_point(CUM[29]); base_zoom = 2.0
    if feed_camera != 0:
        keys_cam = pygame.key.get_pressed()
        pan_x = int(bool(keys_cam[pygame.K_d] or keys_cam[pygame.K_RIGHT])) - int(bool(keys_cam[pygame.K_a] or keys_cam[pygame.K_LEFT]))
        pan_y = int(bool(keys_cam[pygame.K_s] or keys_cam[pygame.K_DOWN])) - int(bool(keys_cam[pygame.K_w] or keys_cam[pygame.K_UP]))
        if pan_x or pan_y:
            pan = pygame.Vector2(pan_x, pan_y)
            if pan.length_squared() > 0: pan = pan.normalize()
            feed_cam_offset += pan * (260.0 / max(0.65, zoom)) * dt
            feed_cam_offset.x = max(-430, min(430, feed_cam_offset.x))
            feed_cam_offset.y = max(-300, min(300, feed_cam_offset.y))
        target_cam += feed_cam_offset
        target_zoom = max(0.55, min(3.2, base_zoom * feed_zoom_factor))
    else:
        target_zoom = 1.0
    cam += (target_cam - cam) * min(1, dt * 5)
    zoom += (target_zoom - zoom) * min(1, dt * 5)

    MAX_STOMACH_ITEMS = 30
    stomach_load = sum(1 for r in feed_rabbits if r.state in ('mouth', 'stomach'))
    for r in feed_rabbits:
        if r.mod_id and r.mod_id not in DISABLED_MODS:
            script = MOD_SCRIPTS.get(r.mod_id)
            if script and hasattr(script, "on_update"):
                try:
                    script.on_update(r, fox_x, fox_y, dt)
                except Exception:
                    DISABLED_MODS.add(r.mod_id)
        if r.state == 'outside':
            if is_blocked(r.x, r.y, 14, trees, rocks, logs, water_puddles):
                ang_out = random.uniform(0, math.tau)
                r.x = max(60, min(2940, r.x + math.cos(ang_out) * 32.0))
                r.y = max(60, min(1940, r.y + math.sin(ang_out) * 32.0))
            dist_fox = math.hypot(r.x - fox_x, r.y - fox_y)
            scared = (dist_fox < 185) and (not fox_sleeping)
            r.hide_decide_cd = max(0.0, getattr(r, "hide_decide_cd", 0.0) - dt)

            # Если кролик уже спрятался в кусте — сидит тихо, пока лиса рядом, затем осторожно выходит
            hb = getattr(r, "hiding_bush", None)
            if hb is not None:
                bx_h, by_h = hb[0], hb[1]
                if math.hypot(r.x - bx_h, r.y - by_h) < 26.0:
                    r.vx, r.vy = 0.0, 0.0
                    r.stand_up = False
                    if dist_fox > 235 or fox_sleeping:
                        r.hiding_bush = None
                        r.hide_decide_cd = 2.0
                        ang = random.uniform(0, math.tau)
                        r.vx = math.cos(ang) * r.base_speed * 0.8
                        r.vy = math.sin(ang) * r.base_speed * 0.8
                        r.hop_timer = 1.2
                elif not scared:
                    r.hiding_bush = None

            if scared and getattr(r, "hiding_bush", None) is None and r.hide_decide_cd <= 0.0:
                r.hide_decide_cd = 1.4
                if bushes and random.random() < 0.55:
                    best_b = None
                    best_d = 240.0
                    for b in bushes:
                        d_b = math.hypot(r.x - b[0], r.y - b[1])
                        # Выбираем куст поблизости, который не прямо на пути через лису
                        if d_b < best_d and math.hypot(fox_x - b[0], fox_y - b[1]) > 65.0:
                            best_d = d_b
                            best_b = b
                    if best_b is not None:
                        r.hiding_bush = best_b

            if scared:
                r.stand_up = False
                hb = getattr(r, "hiding_bush", None)
                if hb is not None:
                    d_to_bush = math.hypot(hb[0] - r.x, hb[1] - r.y)
                    if d_to_bush > 10.0:
                        to_b = math.atan2(hb[1] - r.y, hb[0] - r.x)
                        r.vx = math.cos(to_b) * r.base_speed * 1.55
                        r.vy = math.sin(to_b) * r.base_speed * 1.55
                        r.hop_timer = 0.35
                    else:
                        r.x, r.y = float(hb[0]), float(hb[1] - 2.0)
                        r.vx, r.vy = 0.0, 0.0
                else:
                    # Убегает от лисы частыми прыжками
                    away_ang = math.atan2(r.y - fox_y, r.x - fox_x)
                    r.vx = math.cos(away_ang) * r.base_speed * 1.45
                    r.vy = math.sin(away_ang) * r.base_speed * 1.45
                    r.hop_timer = 0.4

            speed_cur = math.hypot(r.vx, r.vy)
            if speed_cur > 4.0:
                hop_freq = 3.6 if scared else 2.15
                hop_cycle = (t_play * hop_freq + r.tint * 0.73 + (r.x + r.y) * 0.005) % 1.0
                # В полёте (0.0..0.58) продвигается вперёд, при приземлении (0.58..1.0) стоит на месте
                hop_boost = 1.45 if hop_cycle < 0.58 else 0.08
                nx = r.x + r.vx * hop_boost * dt
                ny = r.y + r.vy * hop_boost * dt

                if is_blocked(nx, ny, 14, trees, rocks, logs, water_puddles):
                    for t_item in trees:
                        tx, ty = t_item[0], t_item[1]
                        t_sc = t_item[3] if len(t_item) > 3 else 1.0
                        dx, dy = r.x - tx, r.y - ty
                        dist = math.hypot(dx, dy)
                        lim_t = 14 + 19.0 * t_sc
                        if dist < lim_t:
                            if dist < 0.01: dx, dy, dist = 1.0, 0.0, 1.0
                            r.x = tx + (dx / dist) * (lim_t + 2.0)
                            r.y = ty + (dy / dist) * (lim_t + 2.0)
                            r.vx, r.vy = (dx / dist) * r.base_speed, (dy / dist) * r.base_speed
                            break
                    else:
                        for rx, ry, rr, _ in rocks:
                            if rr < 24:
                                continue
                            dx, dy = r.x - rx, r.y - ry
                            dist = math.hypot(dx, dy)
                            lim = 14 + rr * 0.78
                            if dist < lim:
                                if dist < 0.01: dx, dy, dist = 1.0, 0.0, 1.0
                                r.x = rx + (dx / dist) * (lim + 2.0)
                                r.y = ry + (dy / dist) * (lim + 2.0)
                                r.vx, r.vy = (dx / dist) * r.base_speed, (dy / dist) * r.base_speed
                                break
                        else:
                            if not is_blocked(nx, r.y, 14, trees, rocks, logs, water_puddles):
                                r.x = nx
                                r.vy = -r.vy
                            elif not is_blocked(r.x, ny, 14, trees, rocks, logs, water_puddles):
                                r.y = ny
                                r.vx = -r.vx
                            else:
                                ang = random.uniform(0, math.tau)
                                r.vx = math.cos(ang) * r.base_speed
                                r.vy = math.sin(ang) * r.base_speed
                else:
                    r.x = nx
                    r.y = ny

                if r.vx > 1.0: r.facing = 1
                elif r.vx < -1.0: r.facing = -1

            r.hop_timer -= dt
            if r.hop_timer <= 0 and not scared:
                if speed_cur > 4.0 and random.random() < 0.48:
                    # Остановка: сидит или встаёт столбиком осмотреться
                    r.vx, r.vy = 0.0, 0.0
                    r.stand_up = (random.random() < 0.52)
                    r.hop_timer = random.uniform(1.3, 2.8)
                else:
                    r.stand_up = False
                    ang = random.uniform(0, math.tau)
                    spd = r.base_speed * random.uniform(0.75, 1.05)
                    r.vx = math.cos(ang) * spd
                    r.vy = math.sin(ang) * spd
                    r.hop_timer = random.uniform(1.4, 3.0)

                    # Поедание кролика выполняется вручную по нажатию Q
        elif r.state == 'mouth':
            is_berry = getattr(r, "berry_type", None) is not None
            bolus_f = 0.22 if is_berry else max(0.65, min(1.35, r.stool_fill / 0.25))

            ahead_dist = 999.0
            for other in feed_rabbits:
                if other is not r and other.state == 'mouth' and other.s > r.s:
                    ahead_dist = min(ahead_dist, other.s - r.s)

            if is_berry:
                if r.s < CUM[1]:
                    if r.s < CUM[1] * 0.65:
                        mouth_speed = 360.0
                    else:
                        mouth_speed = 128.0 + 32.0 * max(0.0, math.sin(t_play * 11.0))
                elif r.s < S_CARD + 14.0:
                    peri_pulse = 0.85 + 0.30 * (max(0.0, math.sin(t_play * 6.5 - r.s * 0.03)) ** 1.4)
                    mouth_speed = 195.0 * peri_pulse
                else:
                    mouth_speed = 225.0
                min_gap, stop_gap = 18.0, 9.0
            else:
                if r.s < CUM[1]:
                    # Сначала затягивается в пасть, затем жевание на месте перед глотком
                    if r.s < CUM[1] * 0.65:
                        mouth_speed = 240.0
                    else:
                        mouth_speed = 72.0 + 35.0 * max(0.0, math.sin(t_play * 11.0))
                elif r.s < S_CARD - 32.0:
                    peri_pulse = 0.65 + 0.65 * (max(0.0, math.sin(t_play * 5.6 - r.s * 0.025)) ** 1.5)
                    mouth_speed = (320.0 * peri_pulse) / (0.85 + 0.15 * bolus_f)
                elif r.s < S_CARD + 14.0:
                    spasm_open = 0.5 + 0.5 * math.sin(t_play * 7.5)
                    mouth_speed = (190.0 + 110.0 * spasm_open) / (0.85 + 0.15 * bolus_f)
                else:
                    mouth_speed = 260.0
                min_gap, stop_gap = 42.0 * bolus_f, 22.0 * bolus_f

            if ahead_dist < min_gap:
                mouth_speed *= max(0.15, (ahead_dist - stop_gap) / max(1.0, min_gap - stop_gap))

            r.s += mouth_speed * dt

            # Как только кролик прошёл кардиальный клапан — сбрасываем его в верхнюю часть желудка
            if r.s >= CUM[3] + 18.0:
                r.state = 'stomach'
                r.s = CUM[4]
                r.stomach_age = 0.0
                r.digest = 0.0
                # Входит сверху со стороны кардии (слева-сверху свода) и падает вниз
                r.stomach_dx = random.uniform(-48, -14)
                r.stomach_dy = random.uniform(-112, -92)
                r.vx = random.uniform(10, 38)
                r.vy = random.uniform(15, 45)
                r.last_absorb_s = CUM[6]

        elif r.state == 'stomach':
            r.stomach_age += phys_hours
            in_acid = (PATH[4][1] + r.stomach_dy) > acid_level
            if not in_acid:
                r.vy += 360.0 * dt
                r.vx *= max(0.0, 1.0 - dt * 0.6)
            else:
                r.vy += 120.0 * dt
                r.vx *= max(0.0, 1.0 - dt * 2.8)
                r.vy *= max(0.0, 1.0 - dt * 2.6)

            total_h = (r.digest_time / 18.0) if r.digest_time > 10.0 else max(0.5, r.digest_time)
            prep_h = total_h * 0.30
            active_h = max(0.2, total_h - prep_h)

            digestion_started = (acid_level <= 760) and (r.stomach_age >= prep_h)
            if not digestion_started:
                r.stomach_dx += r.vx * dt
                r.stomach_dy += r.vy * dt
                r.hop_timer -= dt
                if r.hop_timer <= 0:
                    r.vx = random.uniform(-45, 45)
                    r.vy = random.uniform(-42, -18)
                    r.facing = 1 if r.vx >= 0 else -1
                    r.hop_timer = random.uniform(0.55, 1.25)
            else:
                r.digest = min(1.0, r.digest + phys_hours / active_h)
                if r.digest < 0.72:
                    activity = 1.0 - 0.55 * (r.digest / 0.72)
                    swirl_x = math.cos(t_play * 1.4 + r.tint * 2.0) * 4.0 * stomach_squeeze * activity
                    swirl_y = math.sin(t_play * 1.8 + r.tint * 1.5) * 2.0 * stomach_squeeze * activity
                    r.stomach_dx += (r.vx * activity + swirl_x) * dt
                    r.stomach_dy += (r.vy * activity + swirl_y) * dt

                    r.hop_timer -= dt
                    if r.hop_timer <= 0 and activity > 0.15:
                        r.vx = random.uniform(-38, 38) * activity
                        r.vy = random.uniform(-36, -15) * activity
                        r.facing = 1 if r.vx >= 0 else -1
                        r.hop_timer = random.uniform(0.7, 1.5)
                else:
                    # Химус полностью неподвижен и плавно оседает на дно желудка
                    r.vx = 0.0
                    r.vy = 0.0

            r.s = CUM[4]
            if r.digest < 0.72:
                gcx, gcy, gr, _ = PATH[4]
                squeeze_factor = 1.0 - 0.12 * stomach_squeeze
                rx = gr * 0.78 * squeeze_factor
                ry = gr * 0.86 * squeeze_factor
                bound = 0.90

                # Мягкий верхний свод без телепортации в центр (кролик падает сверху вниз сам)
                if r.stomach_dy < -65.0:
                    r.stomach_dy = -65.0
                    if r.vy < 0:
                        r.vy = 0.0

                norm = math.sqrt((r.stomach_dx / rx) ** 2 + (r.stomach_dy / ry) ** 2)
                if norm > bound:
                    scale = bound / max(norm, 1e-6)
                    r.stomach_dx *= scale
                    r.stomach_dy *= scale
                    nx = r.stomach_dx / (rx * rx)
                    ny = r.stomach_dy / (ry * ry)
                    nlen = math.hypot(nx, ny) or 1.0
                    nx, ny = nx / nlen, ny / nlen
                    outward_speed = r.vx * nx + r.vy * ny
                    if outward_speed > 0:
                        r.vx -= 1.65 * outward_speed * nx
                        r.vy -= 1.65 * outward_speed * ny
            else:
                settle_phase = max(0.0, min(1.0, (r.digest - 0.72) / 0.28))
                settle_strength = settle_phase * settle_phase * (3.0 - 2.0 * settle_phase)
                settle_x = max(-68.0, min(35.0, r.stomach_dx * 0.65 - 18.0))
                settle_y = 74.0 + (abs(r.stomach_dx) % 10.0)

                if pylorus_open_amt <= 0.02:
                    settle_rate = min(1.0, dt * (1.2 + 2.0 * settle_strength))
                    r.stomach_dx += (settle_x - r.stomach_dx) * settle_rate
                    r.stomach_dy += (settle_y - r.stomach_dy) * settle_rate
                else:
                    outlet_dx = (PATH[5][0] - 10) - PATH[4][0]
                    outlet_dy = (PATH[5][1] + 6) - PATH[4][1]
                    flow_target_x = settle_x + (outlet_dx - settle_x) * pylorus_open_amt
                    flow_target_y = settle_y + (outlet_dy - settle_y) * pylorus_open_amt
                    open_speed = 0.45 + 4.2 * pylorus_open_amt
                    pull = min(1.0, dt * open_speed)
                    r.stomach_dx += (flow_target_x - r.stomach_dx) * pull
                    r.stomach_dy += (flow_target_y - r.stomach_dy) * pull

            target_dx = (PATH[5][0] - 10) - PATH[4][0]
            target_dy = (PATH[5][1] + 6) - PATH[4][1]
            at_pylorus = math.hypot(r.stomach_dx - target_dx, r.stomach_dy - target_dy) < 18.0
            if r.digest >= 1.0 and pylorus_open_amt > 0.02 and at_pylorus:
                r.state = 'intestine'
                r.s = CUM[6]
                r.absorb = 0.0
                r.last_absorb_s = CUM[6]
                trigger_hook("on_digest_done", r)

        elif r.state == 'intestine':
            r.transit_h = getattr(r, "transit_h", 0.0) + phys_hours
            old_s = r.s
            speed_i = 780.0
            if CUM[18] <= r.s <= CUM[20]:
                ic_wave = 0.5 + 0.5 * math.sin(t_play * 6.0)
                speed_i = 420.0 + 520.0 * ic_wave
            r.s += speed_i * phys_hours
            si_start, si_end = CUM[6], CUM[20]
            li_start, li_end = CUM[20], CUM[28]
            si_ds = max(0.0, min(r.s, si_end) - max(old_s, si_start))
            li_ds = max(0.0, min(r.s, li_end) - max(old_s, li_start))
            r.absorb = min(1.0, max(0.0, (r.s - si_start) / max(1.0, si_end - si_start)))
            nutrient_reserve = min(3.0, nutrient_reserve + si_ds * 0.00072)
            water_reserve = min(2.0, water_reserve + si_ds * 0.00024 + li_ds * 0.00078)
            if r.s >= CUM[28]:
                r.state = 'rectum'
                r.s = CUM[28]
                r.digest = 1.0

        elif r.state == 'rectum':
            r.transit_h = getattr(r, "transit_h", 0.0) + phys_hours
            r.s += 120.0 * phys_hours
            r.digest -= phys_hours * 2.0
            if r.digest <= 0:
                r.state = 'gone'
                rectum_fill += r.stool_fill
                tr_h = getattr(r, "transit_h", 1.2)
                cur_moist = max(0.15, min(0.95, 0.42 + rectum_diet.get("water", 0.0) * 0.55 + water_reserve * 0.12))
                b_tp = getattr(r, "berry_type", None)
                if b_tp is not None:
                    rectum_diet["berries"] = rectum_diet.get("berries", 0) + 1
                    rectum_diet["berry_type"] = int(b_tp) % 3
                    rectum_diet["water"] = min(1.0, rectum_diet.get("water", 0.0) + 0.14)
                    _push_rectum_layer(f"berry_{int(b_tp) % 3}", transit_h=tr_h, moisture=min(0.98, cur_moist + 0.22), berry_type=b_tp)
                elif r.mod_id:
                    rectum_diet["mod_prey"] += 1
                    c_col = [max(0, min(255, int(c))) for c in r.stool_color] if (r.stool_color and len(r.stool_color) == 3) else None
                    if c_col:
                        rectum_diet["custom_color"] = c_col
                    _push_rectum_layer("mod", c_col, transit_h=tr_h, moisture=cur_moist)
                else:
                    rectum_diet["rabbits"] += 1
                    _push_rectum_layer("rabbit", transit_h=tr_h, moisture=cur_moist)

    # Раздвигаем объекты друг от друга внутри желудка с учётом их мировых радиусов (кролики vs ягоды)
    stomach_items = [r for r in feed_rabbits if r.state == 'stomach']
    for i, a in enumerate(stomach_items):
        rad_a = 7.5 if getattr(a, "berry_type", None) is not None else 18.0
        for b in stomach_items[i+1:]:
            rad_b = 7.5 if getattr(b, "berry_type", None) is not None else 18.0
            dx, dy = b.stomach_dx - a.stomach_dx, b.stomach_dy - a.stomach_dy
            dist = math.hypot(dx, dy)
            max_d = max(a.digest, b.digest)
            min_dist = (rad_a + rad_b) * max(0.32, 1.0 - 0.58 * max_d)
            if 0.001 < dist < min_dist:
                push = (min_dist-dist) * 0.5
                nx, ny = dx/dist, dy/dist
                mobility_a = 0.0 if a.digest >= 0.72 else max(0.0, 1.0 - a.digest * 1.25)
                mobility_b = 0.0 if b.digest >= 0.72 else max(0.0, 1.0 - b.digest * 1.25)
                a.stomach_dx -= nx*push*mobility_a
                a.stomach_dy -= ny*push*mobility_a
                b.stomach_dx += nx*push*mobility_b
                b.stomach_dy += ny*push*mobility_b
                
        # После раздвижения удерживаем каждого внутри сжимающихся стенок желудка
        squeeze_factor = 1.0 - 0.12 * stomach_squeeze
        rx = PATH[4][2] * 0.78 * squeeze_factor
        ry = PATH[4][2] * 0.86 * squeeze_factor
        for r in (a, *stomach_items[i+1:]):
            if r.digest < 0.72:
                norm = math.sqrt((r.stomach_dx / rx) ** 2 + (r.stomach_dy / ry) ** 2)
                if norm > 0.90:
                    r.stomach_dx *= 0.90 / norm
                    r.stomach_dy *= 0.90 / norm

    feed_rabbits[:] = [
        r for r in feed_rabbits
        if r.state != 'gone' and (r.state != 'outside' or math.hypot(r.x - fox_x, r.y - fox_y) < 1800.0)
    ]

    # Физиология пилорического сфинктера: работает всегда, даже при пустом желудке.
    # Закрыт, когда желудок пуст или пища ещё не готова; открывается спазмами для пропуска химуса.
    chyme_ready = any(r.state == 'stomach' and r.digest >= 0.72 for r in feed_rabbits)
    if chyme_ready:
        spasm = 0.72 + 0.28 * math.sin(t_play * 6.5)
        target_open = spasm
    else:
        target_open = 0.0
    pylorus_open_amt += (target_open - pylorus_open_amt) * min(1.0, dt * 6.0)

    target_cardia = 0.0
    for r in feed_rabbits:
        if r.state == 'mouth':
            is_b = getattr(r, "berry_type", None) is not None
            open_cap = 0.36 if is_b else min(1.0, 0.85 + 0.15 * (r.stool_fill / 0.25))
            reach_c = 46.0 if is_b else 72.0
            dist_c = abs(r.s - S_CARD)
            if dist_c < reach_c:
                target_cardia = max(target_cardia, open_cap * (math.cos((dist_c / reach_c) * (math.pi * 0.5)) ** 1.2))
    c_rate = 11.0 if target_cardia > cardia_open_amt else 3.8
    cardia_open_amt += (target_cardia - cardia_open_amt) * min(1.0, dt * c_rate)

    if peeing_timer > 0 and bladder_fill > 0:
        emitted = min(bladder_fill, dt * 0.42)
        bladder_fill -= emitted
        if random.random() < dt * 15 and emitted > 0:
            puddle_x = fox_x - fox_facing * 41 + random.uniform(-5, 5)
            puddle_y = fox_y + 48 + random.uniform(-3, 3)
            urine_piles.append([puddle_x, puddle_y, 10 + emitted * 45, 0.0, round(urine_conc, 2)])

    # Первые 2.0 сек укладки кучки идут по реальному dt, остальное старение мира — через единую step_world_time
    for p in poop_piles:
        if len(p) >= 4 and p[3] < 2.0:
            p[3] += dt
    step_world_time(game_hours_passed, advance_clock=False)

    burrow_spawn_timer -= dt
    if burrow_spawn_timer <= 0 and burrows:
        burrow_spawn_timer = random.uniform(7.0, 12.0)
        outside_cnt = sum(1 for r in feed_rabbits if r.state == 'outside')
        if outside_cnt < 8:
            bx, by = random.choice(burrows)
            mod_choice = random.choice(CUSTOM_PREY) if (CUSTOM_PREY and random.random() < 0.35) else None
            feed_rabbits.append(FeedRabbit(bx + random.uniform(-15, 15), by + 10, mod_data=mod_choice))

    trigger_hook("on_tick", dt)

def get_tongue_surface_y(px):
    """Возвращает мировую координату Y верхней поверхности языка в точке px."""
    mx, my, _, _ = PATH[0]
    gx, gy, _, _ = PATH[1]

    jaw_open = 0.0
    for st, tg, cl in CHEWS:
        if st <= t_play < st + tg:
            jaw_open = max(jaw_open, (t_play - st) / tg)
        elif st + tg <= t_play < st + tg + cl:
            jaw_open = max(jaw_open, 1.0 - (t_play - (st + tg)) / cl)
    jaw_drop = jaw_open * 42.0

    swallowing = (t_play >= TONGUE_T and not swallowed)
    swallow_prog = math.exp(-((track_s - CUM[1]) ** 2) / 6500.0) if swallowing else 0.0
    swallow_f = max(0.35, swallow_prog) * (0.85 + 0.15 * math.sin(t_play * 10.0)) if swallowing else 0.0

    swallow_wave = math.sin(t_play * 9.0) * 10.0 if swallow_f > 0 else 0.0
    root_lift = swallow_f * 14.0
    t_base_y = my + 32 + jaw_drop * 0.80

    pts = [
        (mx - 102, t_base_y + 3),
        (mx - 66,  t_base_y - 13 - swallow_wave * 0.35),
        (mx - 14,  t_base_y - 17 + swallow_wave * 0.45 - root_lift * 0.4),
        (mx + 36,  t_base_y - 12 - swallow_wave * 0.35 - root_lift),
        (gx - 46,  gy + 16 - root_lift * 0.6),
    ]
    if px < pts[0][0] or px > pts[-1][0]:
        return None
    for idx_p in range(len(pts) - 1):
        x0, y0 = pts[idx_p]
        x1, y1 = pts[idx_p + 1]
        if x0 <= px <= x1:
            u = (px - x0) / max(1.0, x1 - x0)
            return y0 + (y1 - y0) * u
    return None

# ---------- апдейт (основные режимы) ----------
def update_play(dt):
    global t_play, hp, shake, state, win_t, prev_zone, gate_msg_cd, MSG_T
    global player, cam, zoom, track_idx, track_s, swallowed
    global pressure, anus_open, anus_hinted, tongue_pos
    global acid_level, acid_warned, hit_chews, warn_chews
    global stomach_squeeze, prev_squeeze, intestine_wave, tract_focus_s, cardia_open_amt, ileocecal_open_amt, player_vel
    
    t_play += dt; MSG_T -= dt; gate_msg_cd -= dt
    intestine_wave += dt * 5.0
    
    stomach_squeeze = max(0, math.sin(t_play * 1.8)) ** 2
    
    keys = pygame.key.get_pressed()
    move = pygame.Vector2(
        (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT]),
        (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP]))
    if move.length() > 0: move.normalize_ip()
    score, i, cx, cy, d, limit, t = locate(player.x, player.y, track_idx, stomach_squeeze, intestine_wave, tract_focus_s)
    a, b = SEGS[i]; zone = PATH[i][3]
    tang = pygame.Vector2(b[0]-a[0], b[1]-a[1])
    if tang.length(): tang.normalize_ip()
    if t > 0.45 and i < len(SEGS)-1:
        a2, b2 = SEGS[i+1]
        tang2 = pygame.Vector2(b2[0]-a2[0], b2[1]-a2[1])
        if tang2.length(): tang2.normalize_ip()
        blend = max(0.0, min(1.0, (t - 0.45) / 0.55))
        tang = tang.lerp(tang2, blend)
        if tang.length(): tang.normalize_ip()
    elif t < 0.3 and i > 0:
        a2, b2 = SEGS[i-1]
        tang2 = pygame.Vector2(b2[0]-a2[0], b2[1]-a2[1])
        if tang2.length(): tang2.normalize_ip()
        blend = max(0.0, min(1.0, (0.3 - t) / 0.3))
        tang = tang.lerp(tang2, blend)
        if tang.length(): tang.normalize_ip()

    # Гравитация и инерция в объёмных полостях (пасть, желудок) vs плотные трубки
    in_acid = (zone == 'stomach' and player.y > acid_level)
    if zone in ('mouth', 'stomach') and not (zone == 'mouth' and t_play >= TONGUE_T):
        grav = 140.0 if in_acid else 460.0
        drag = 4.2 if in_acid else 1.8
        player_vel.y += grav * dt
        player_vel += move * (420.0 if in_acid else 560.0) * dt
        # Проверяем, стоит ли игрок на поверхности языка
        on_tongue = False
        if zone == 'mouth':
            ty_check = get_tongue_surface_y(player.x)
            if ty_check is not None and player.y + PLAYER_R >= ty_check - 4.0:
                on_tongue = True

        # Отталкивание/прыжок от языка или дна желудка при нажатии W / Вверх
        if move.y < -0.2 and (d >= limit - 5.0 or in_acid or on_tongue):
            player_vel.y = min(player_vel.y, -210.0 if in_acid else -285.0)
        player_vel *= max(0.0, 1.0 - drag * dt)
        max_spd = 260.0 if in_acid else 340.0
        if player_vel.length() > max_spd:
            player_vel.scale_to_length(max_spd)
    else:
        target_vel = move * 240
        player_vel = player_vel.lerp(target_vel, min(1.0, dt * 12.0))

    vel = player_vel.copy()
    peri = {'mouth':0,'eso':95,'stomach':0,'si':50,'li':35,'rectum':60,'exit':0}[zone]
    vel += tang * peri
    
    if zone == 'stomach':
        if stomach_squeeze > 0.8 and prev_squeeze <= 0.8:
            set_msg(tr("msg_stomach_contract"), 1.5)
        
        center = pygame.Vector2(PATH[4][0], PATH[4][1])
        dist_vec = center - player
        if dist_vec.length() > 1:
            vel += dist_vec.normalize() * stomach_squeeze * 150
            perp = pygame.Vector2(-dist_vec.y, dist_vec.x).normalize()
            vel += perp * stomach_squeeze * 100
            
        if stomach_squeeze > 0.4 and random.random() < dt*8:
            particles.append([PATH[4][0]+random.uniform(-100,100), acid_level,
                              random.uniform(-30,30), -random.uniform(20,60), 0.5, (205,235,90)])
    
    prev_squeeze = stomach_squeeze
    
    if zone in ('si', 'li'):
        wave_force = math.sin(track_s * 0.015 - intestine_wave) * 30
        pulse = max(0, math.sin(intestine_wave * 2)) ** 2
        wave_force += pulse * 90  
        vel += tang * wave_force
    
    tongue_pos = None
    if not swallowed and t_play >= TONGUE_T:
        # Язык и глотка сами затягивают игрока в пищевод без нажатия клавиш
        throat_target = path_point(S_ESO + 20)
        to_throat = throat_target - player
        if to_throat.length() > 1:
            pull_power = 340 if t_play < TONGUE_T + TONGUE_DUR else 380
            vel = vel * 0.35 + to_throat.normalize() * pull_power
            player_vel = vel.copy()
    juice_on = 5 <= (t_play % 9) < 7.5
    if juice_on and zone=='si' and CUM[7] < track_s < CUM[10]:
        vel += tang * 25
    player += vel * dt
            
    score, i, cx, cy, d, limit, t = locate(player.x, player.y, track_idx, stomach_squeeze, intestine_wave, tract_focus_s)
    track_idx = i
    zone = PATH[i][3]
    
    if zone == 'mouth':
        ty_surf = get_tongue_surface_y(player.x)
        if ty_surf is not None and player.y + PLAYER_R > ty_surf:
            player.y = ty_surf - PLAYER_R
            if player_vel.y > 0:
                player_vel.y = 0.0

    if d > limit:
        nx = (player.x - cx) / d
        ny = (player.y - cy) / d
        player.x = cx + nx * limit
        player.y = cy + ny * limit
        # Гасим нормальную составляющую скорости с лёгким упругим отскоком от слизистой
        vn = player_vel.x * nx + player_vel.y * ny
        if vn > 0:
            bounce = 0.25 if zone in ('mouth', 'stomach') else 0.05
            player_vel.x -= (1.0 + bounce) * vn * nx
            player_vel.y -= (1.0 + bounce) * vn * ny
        tx, ty = -ny, nx
        t_vec = pygame.Vector2(tx, ty)
        # Скольжение от общего потока (перистальтика + движение игрока)
        flow_slide = vel.dot(t_vec)
        if abs(flow_slide) > 1.0:
            slip = 0.85 if zone in ('eso', 'si', 'li', 'rectum') else 0.45
            player.x += tx * flow_slide * slip * dt
            player.y += ty * flow_slide * slip * dt
        # Дополнительное скольжение при ручном управлении
        if move.length() > 0:
            slide = move.dot(t_vec)
            player.x += tx * slide * 180 * dt
            player.y += ty * slide * 180 * dt
        # Мягкое стягивание к оси просвета на крутых изгибах, чтобы не застревать в углу
        if zone in ('eso', 'si', 'li', 'rectum') and limit > 0:
            player.x += (cx - player.x) * min(1.0, dt * 3.5)
            player.y += (cy - player.y) * min(1.0, dt * 3.5)
            
    s = CUM[i] + t*SEGLEN[i]
    tract_focus_s = s
    
    for k,(st,tg,cl) in enumerate(CHEWS):
        if st <= t_play < st+tg and k not in warn_chews and zone=='mouth' and s < CUM[1]:
            warn_chews.add(k)
            set_msg(tr("msg_jaws_open"), 1.4)
        if st+tg <= t_play < st+tg+cl and k not in hit_chews:
            if zone=='mouth' and s < CUM[1]:
                hit_chews.add(k); hp -= 20; shake = .45
                set_msg(tr("msg_jaws_crunch"))
                
    if not swallowed:
        if s > S_ESO + 5:
            swallowed = True
            set_msg(tr("msg_gulp"))
        elif t_play < TONGUE_T and s > S_ESO - 15:
            player = player.move_towards(path_point(S_ESO - 25), 500 * dt)
            if gate_msg_cd <= 0:
                set_msg(tr("msg_throat_closed"))
                gate_msg_cd = 2.0
    else:
        # В пищеводе: перистальтическая волна ритмично подталкивает игрока вниз к кардии
        if zone == 'eso':
            eso_wave = max(0.0, math.sin(t_play * 5.2 - s * 0.025)) ** 2
            player += tang * (55.0 * eso_wave) * dt

        # Кардиальный сфинктер: открывается, когда волна пищевода вталкивает в него игрока сверху
        if S_CARD - 52.0 <= s <= S_CARD + 38.0:
            cardia_open_amt = min(1.0, cardia_open_amt + dt * 2.4)
        else:
            cardia_open_amt = max(0.0, cardia_open_amt - dt * 2.8)

        # Илеоцекальный клапан: односторонний, открывается при подходе игрока из тонкой кишки
        if S_ILEO - 55.0 <= s <= S_ILEO + 38.0:
            ileocecal_open_amt = min(1.0, ileocecal_open_amt + dt * 2.4)
        else:
            ileocecal_open_amt = max(0.0, ileocecal_open_amt - dt * 2.8)

        for name, gs, band, open_ in gates_now():
            if not open_ and abs(s - gs) < band:
                target = gs - band - 8 if track_s <= gs else gs + band + 8
                player = player.move_towards(path_point(target), 520 * dt)
                if gate_msg_cd <= 0 and name not in (tr('gate_cardia'), tr('gate_ileocecal')):
                    set_msg(tr("msg_gate_closed", name=name.capitalize()))
                    gate_msg_cd = 2.0
        if not anus_open:
            if S_ANUS - 95 < s < S_ANUS + 6:
                if not anus_hinted:
                    anus_hinted = True
                    set_msg(tr("msg_anal_hint"), 4.0)
                if move.dot(tang) > 0.3:
                    pressure = min(1.0, pressure + dt / 2.2)
                else:
                    pressure = max(0.0, pressure - dt * 0.8)
                if pressure >= 1.0:
                    anus_open = True
                    shake = .35
                    set_msg(tr("msg_anal_open"))
                
    bile_on = 4.0 <= (t_play % 9) < 6.0
    if bile_on:
        src = path_point(CUM[6] + 22)
        for _ in range(2):
            particles.append([src.x + 16, src.y + random.uniform(-5, 5),
                            random.uniform(-45, -20), random.uniform(-10, 15),
                            0.42, (150, 200, 60)])
        if CUM[6] - 10 < s < CUM[7]:
            hp -= 9*dt; shake = max(shake, .1)
            if gate_msg_cd <= 0: set_msg(tr("msg_bile")); gate_msg_cd = 1.6
            
    # Сок поджелудочной включается сразу вслед за желчью (с 4.6 до 6.8 сек) и чуть ниже по кишке (CUM[6] + 42)
    juice_on = 4.6 <= (t_play % 9) < 6.8
    if juice_on:
        src_p = path_point(CUM[6] + 42)
        for _ in range(2):
            particles.append([src_p.x + 16, src_p.y + random.uniform(-5, 5),
                            random.uniform(-45, -20), random.uniform(-10, 15),
                            0.42, (238, 228, 205)])
                          
    if zone=='stomach':
        acid_level = max(ACID_MIN, acid_level - ACID_RATE*dt)
        if not acid_warned and acid_level < ACID_START - 25:
            acid_warned = True
            set_msg(tr("msg_acid_rising"), 3.5)
        if random.random() < dt*4:
            particles.append([PATH[4][0]+random.uniform(-110,110), acid_level,
                              random.uniform(-8,8), -random.uniform(30,70), .7, (205,235,90)])
                              
    sx_, sy_, sr_, _ = PATH[4]
    if math.hypot(player.x - sx_, player.y - sy_) < sr_ and player.y > acid_level:
        depth = min(1.0, (player.y - acid_level) / 80)
        hp -= (14 + 10*depth)*dt; shake = max(shake, .12)
        particles.append([player.x+random.uniform(-8,8), player.y,
                          random.uniform(-15,15), -random.uniform(40,90), .8, (205,235,90)])
        if gate_msg_cd <= 0:
            set_msg(tr("msg_acid_burn"))
            gate_msg_cd = 1.5
            
    if zone != prev_zone:
        prev_zone = zone
        if zone != 'mouth': set_msg(tr("msg_zone", zone=get_zone_name(zone)))
        
    for p in particles[:]:
        p[0]+=p[2]*dt; p[1]+=p[3]*dt; p[4]-=dt
        if p[4]<=0: particles.remove(p)
        
    cam += (player - cam) * min(1, dt*5)
    zt = 1.9 if zone=='mouth' else 1.25
    zoom += (zt - zoom) * min(1, dt*3)
    shake = max(0, shake - dt)
    
    if s > TOTAL - 25: state='win'; win_t=0
    if hp <= 0:
        if MODE == 'soft':
            state='dead'; win_t=0
        else:
            start_chyme()
    track_s = s

def update_chyme(dt):
    global chyme_s, chyme_t, state, poop_t, MSG_T, cam, player, zoom, shake, particles
    global acid_level, acid_warned, chyme_digest, chyme_released
    global stomach_squeeze, prev_squeeze, chyme_mass, intestine_wave, tract_focus_s
    
    chyme_t += dt; MSG_T -= dt; shake = max(0, shake - dt)
    intestine_wave += dt * 5.0
    idx = zone_idx_at(chyme_s)
    zone = PATH[idx][3]
    
    tract_focus_s = chyme_s
    
    stomach_squeeze = max(0, math.sin(chyme_t * 1.8)) ** 2
    if stomach_squeeze > 0.8 and prev_squeeze <= 0.8:
        if zone == 'stomach' and not chyme_released:
            set_msg(tr("msg_stomach_contract"), 1.5)
    prev_squeeze = stomach_squeeze
    
    if CUM[6] <= chyme_s < CUM[20]:
        chyme_mass = 1.2 + (chyme_s - CUM[6]) / (CUM[20] - CUM[6]) * 0.3
    elif chyme_s >= CUM[20]:
        chyme_mass = 1.5 - (chyme_s - CUM[20]) / (CUM[30] - CUM[20]) * 0.4
    else:
        chyme_mass = 1.0
    
    if zone == 'stomach' and not chyme_released:
        acid_level = max(ACID_MIN, acid_level - ACID_RATE*dt)
        if not acid_warned and acid_level < ACID_START - 25:
            acid_warned = True
            set_msg(tr("msg_chyme_acid"), 3.5)
        if random.random() < dt*4:
            particles.append([PATH[4][0]+random.uniform(-110,110), acid_level,
                              random.uniform(-8,8), -random.uniform(30,70), .7, (205,235,90)])
        if acid_level <= ACID_START - 40:
            chyme_digest = min(1.0, chyme_digest + dt/6.0)   
        chyme_s += math.sin(chyme_t*3) * 8 * dt              
        if chyme_s > CUM[5] - 30:  chyme_s = CUM[5] - 30     
        if chyme_s < CUM[4] + 10:  chyme_s = CUM[4] + 10
        if chyme_digest >= 1.0:
            chyme_released = True
            set_msg(tr("msg_chyme_released"), 3.5)
    else:
        base_speed = {'stomach':26,'eso':60,'si':42,'li':30,'rectum':22,'exit':20}.get(zone, 40)
        if zone in ('si', 'li'):
            pulse = max(0, math.sin(chyme_t * 5.0)) ** 2
            speed = base_speed * (0.3 + pulse * 1.5)
        else:
            speed = base_speed
        chyme_s += speed * dt
        
    for th, key, msg in get_chym_miles():
        if chyme_s >= th and key not in chyme_flags:
            chyme_flags.add(key); set_msg(msg, 3.5)
    tgt = path_point(chyme_s)
    
    if CUM[6] - 10 < chyme_s < CUM[6] + 55:      
        src = path_point(CUM[6] + 22)
        for _ in range(2):
            particles.append([src.x + 16, src.y + random.uniform(-5, 5),
                            random.uniform(-45, -20), random.uniform(-10, 15),
                            0.42, (150, 200, 60)])
    if CUM[6] + 15 < chyme_s < CUM[6] + 80:      
        src_p = path_point(CUM[6] + 42)
        for _ in range(2):
            particles.append([src_p.x + 16, src_p.y + random.uniform(-5, 5),
                            random.uniform(-45, -20), random.uniform(-10, 15),
                            0.42, (238, 228, 205)])
                          
    if zone in ('si', 'li') and random.random() < dt * 25:
        a, b = SEGS[idx]
        ang = random.uniform(0, 6.283)
        dist = (a[2]+(b[2]-a[2])*0.5) * 0.8
        px = tgt.x + math.cos(ang) * dist
        py = tgt.y + math.sin(ang) * dist
        dx = (tgt.x - px) * 3.0
        dy = (tgt.y - py) * 3.0
        col = (140, 200, 80) if zone == 'si' else (90, 130, 60) 
        particles.append([px, py, dx, dy, 1.0, col])
                          
    for p in particles[:]:
        p[0]+=p[2]*dt; p[1]+=p[3]*dt; p[4]-=dt
        if p[4]<=0: particles.remove(p)
        
    player = tgt
    cam += (tgt - cam) * min(1, dt*5)
    zoom += (1.35 - zoom) * min(1, dt*3)
    
    if chyme_s >= S_ANUS + 8:
        state = 'poop'; poop_t = 0.0; particles = []

# ---------- отрисовка ----------
SETTINGS_LANG_RECT  = pygame.Rect(340, 180, W - 680, 68)
SETTINGS_HINTS_RECT = pygame.Rect(340, 264, W - 680, 68)
SETTINGS_MODS_RECT  = pygame.Rect(340, 348, W - 680, 68)
SETTINGS_BACK_RECT  = pygame.Rect(340, 432, W - 680, 68)

graphics.bind_state(globals())

# ================= ЦИКЛ =================
try:
    running = True
    while running:
        F, FS, FMID, FBIG = config.F, config.FS, config.FMID, config.FBIG
        dt = min(clock.tick(60)/1000, 0.05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                if state == 'feed': save_feed_state()
                running = False
            if e.type == pygame.KEYDOWN:
                trigger_hook("on_key_down", e.key)
                if e.key == pygame.K_ESCAPE:
                    if state == 'menu':
                        running = False
                    else:
                        if state == 'feed': save_feed_state()
                        elif state == 'settings': load_mods()
                        state = 'menu'
                elif state == 'menu':
                    if e.key in (pygame.K_UP, pygame.K_w): sel = (sel - 1) % 4
                    if e.key in (pygame.K_DOWN, pygame.K_s): sel = (sel + 1) % 4
                    if e.key in (pygame.K_RETURN, pygame.K_SPACE): 
                        if sel == 0: start_feed_mode()
                        elif sel == 1: start_mode(0)
                        elif sel == 2: start_mode(1)
                        else: settings_sel = 0; state = 'settings'
                    if e.key == pygame.K_1: start_feed_mode()
                    if e.key == pygame.K_2: start_mode(0)
                    if e.key == pygame.K_3: start_mode(1)
                    if e.key == pygame.K_4: settings_sel = 0; state = 'settings'
                elif state == 'settings':
                    if e.key in (pygame.K_UP, pygame.K_w):
                        settings_sel = (settings_sel - 1) % 4
                    if e.key in (pygame.K_DOWN, pygame.K_s):
                        settings_sel = (settings_sel + 1) % 4
                    if e.key in (pygame.K_LEFT, pygame.K_a):
                        if settings_sel == 0:
                            cycle_lang(-1)
                        elif settings_sel == 1:
                            toggle_hints()
                    if e.key in (pygame.K_RIGHT, pygame.K_d):
                        if settings_sel == 0:
                            cycle_lang(1)
                        elif settings_sel == 1:
                            toggle_hints()
                    if e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if settings_sel == 0:
                            cycle_lang(1)
                        elif settings_sel == 1:
                            toggle_hints()
                        elif settings_sel == 2:
                            open_mods_folder()
                        else:
                            load_mods()
                            state = 'menu'
                    if e.key == pygame.K_m:
                        load_mods()
                        state = 'menu'
                elif state == 'chyme':
                    if e.key in (pygame.K_SPACE, pygame.K_RETURN):
                        skip_to_poop()
                elif state == 'feed':
                    if e.key == pygame.K_r and peeing_timer <= 0: 
                        if bladder_fill >= 0.1:
                            peeing_timer = 1.5 
                            set_msg(tr("msg_peeing"), 2.5)
                            trigger_hook("on_pee")
                        else:
                            set_msg(tr("msg_bladder_empty"), 2.0)

                    if e.key == pygame.K_z and feed_camera == 0:
                        fox_sleeping = not fox_sleeping
                        trigger_hook("on_sleep_change", fox_sleeping)
                            
                    if e.key == pygame.K_m:
                        show_minimap = not show_minimap
                    if e.key == pygame.K_n:
                        start_feed_mode(force_new=True)
                    if e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                        feed_camera = e.key - pygame.K_1
                        trigger_hook("on_camera_change", feed_camera)
                    if e.key == pygame.K_t:
                        intestine_toggle = 'li' if intestine_toggle == 'si' else 'si'
                    if e.key == pygame.K_u:
                        urinary_front = not urinary_front
                    if e.key == pygame.K_o:
                        organ_layer = ORGAN_LAYERS[(ORGAN_LAYERS.index(organ_layer) + 1) % len(ORGAN_LAYERS)]
                    if e.key in (pygame.K_EQUALS, pygame.K_KP_PLUS):
                        feed_zoom_factor = min(1.8, feed_zoom_factor + 0.1)
                    if e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                        feed_zoom_factor = max(0.55, feed_zoom_factor - 0.1)
                    if e.key == pygame.K_f:
                        feed_front_visible = not feed_front_visible
                    if e.key == pygame.K_b:
                        feed_back_visible = not feed_back_visible
                    if e.key == pygame.K_q and feed_camera == 0 and peeing_timer <= 0 and fox_squat_timer <= 0:
                        mouth_busy = any(r.state == 'mouth' and r.s < CUM[1] for r in feed_rabbits)
                        if not mouth_busy:
                            stomach_cur = sum(1 for r in feed_rabbits if r.state in ('mouth', 'stomach'))
                            nearest_r = None
                            nearest_d = 68.0
                            for r in feed_rabbits:
                                if r.state == 'outside':
                                    d_r = math.hypot(r.x - fox_x, r.y - fox_y)
                                    if d_r < nearest_d:
                                        nearest_d = d_r
                                        nearest_r = r
                            if nearest_r is not None:
                                if stomach_cur < 30:
                                    fox_facing = 1 if nearest_r.x >= fox_x else -1
                                    globals()["eating_prey_anim"] = {
                                        "t": 0.0,
                                        "start_x": float(nearest_r.x),
                                        "start_y": float(nearest_r.y),
                                        "tint": int(nearest_r.tint),
                                        "facing": int(nearest_r.facing),
                                        "sprite_r": nearest_r.sprite_r,
                                        "sprite_l": nearest_r.sprite_l,
                                        "bolus": max(0.7, min(1.35, nearest_r.stool_fill / 0.25)),
                                    }
                                    nearest_r.state = 'mouth'
                                    nearest_r.s = 0.0
                                    nearest_r.hiding_bush = None
                                    trigger_hook("on_eat", nearest_r)
                                elif gate_msg_cd <= 0:
                                    set_msg(tr("msg_stomach_full"), 2.0)
                                    gate_msg_cd = 2.5
                    if e.key == pygame.K_e and feed_camera == 0:
                        try_poop()
                    if e.key == pygame.K_SPACE:
                        rx, ry = fox_x, fox_y
                        for _ in range(15):
                            tx_r = max(60, min(2940, fox_x + random.uniform(-200, 200)))
                            ty_r = max(60, min(1940, fox_y + random.uniform(-200, 200)))
                            if not is_blocked(tx_r, ty_r, 14, trees, rocks, logs, water_puddles):
                                rx, ry = tx_r, ty_r
                                break
                        mod_choice = random.choice(CUSTOM_PREY) if (CUSTOM_PREY and random.random() < 0.5) else None
                        feed_rabbits.append(FeedRabbit(rx, ry, mod_data=mod_choice))
                elif state in ('win','dead','poop'):
                    if e.key == pygame.K_r: 
                        if MODE == 'feed': start_feed_mode()
                        else: reset('play')
                    if e.key == pygame.K_m: state = 'menu'
            if e.type == pygame.MOUSEWHEEL and state == 'feed' and feed_camera != 0:
                feed_zoom_factor = max(0.55, min(1.8, feed_zoom_factor + e.y * 0.10))
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if state == 'menu':
                    for k in range(4):
                        if graphics.menu_item_rect(k).collidepoint(e.pos):
                            sel = k
                            if k == 0: start_feed_mode()
                            elif k == 1: start_mode(0)
                            elif k == 2: start_mode(1)
                            else: settings_sel = 0; state = 'settings'
                elif state == 'settings':
                    if SETTINGS_LANG_RECT.collidepoint(e.pos):
                        settings_sel = 0
                        cycle_lang(1)
                    elif SETTINGS_HINTS_RECT.collidepoint(e.pos):
                        settings_sel = 1
                        toggle_hints()
                    elif SETTINGS_MODS_RECT.collidepoint(e.pos):
                        settings_sel = 2
                        open_mods_folder()
                    elif SETTINGS_BACK_RECT.collidepoint(e.pos):
                        load_mods()
                        state = 'menu'
                elif state == 'chyme':
                    if SKIP_CHYME_BTN.collidepoint(e.pos):
                        skip_to_poop()
                elif state == 'feed':
                    if feed_camera == 0 and POOP_BTN.collidepoint(e.pos):
                        try_poop()
                    elif feed_camera == 3 and LAYER_BTN.collidepoint(e.pos):
                        urinary_front = not urinary_front
                    elif feed_camera != 0 and ORGAN_BTN.collidepoint(e.pos):
                        organ_layer = ORGAN_LAYERS[(ORGAN_LAYERS.index(organ_layer) + 1) % len(ORGAN_LAYERS)]
                    elif feed_camera != 0 and FRONT_BTN.collidepoint(e.pos):
                        feed_front_visible = not feed_front_visible
                    elif feed_camera != 0 and BACK_BTN.collidepoint(e.pos):
                        feed_back_visible = not feed_back_visible
                        
        if state == 'loading':
            graphics.draw_loading()
            pygame.display.flip()
            if load_gen is not None:
                try:
                    load_progress, load_status, wdata = next(load_gen)
                    if wdata is not None:
                        world_seed = wdata["seed"]
                        chunk_world = wdata.get("chunk_world")
                        world_bg = wdata["bg_surf"]
                        water_puddles = wdata["puddles"]
                        trees = wdata["trees"]
                        rocks = wdata["rocks"]
                        bushes = wdata["bushes"]
                        logs = wdata.get("logs", [])
                        burrows = wdata["burrows"]
                        burrow_spawn_timer = 6.0
                        _finish_feed_start(load_force_new)
                        load_gen = None
                except StopIteration:
                    load_gen = None
                    if state == 'loading':
                        _finish_feed_start(load_force_new)
            continue
        if state=='menu':  graphics.draw_menu()
        elif state=='settings': graphics.draw_settings()
        elif state=='intro': t_intro += dt; graphics.draw_intro()
        elif state=='play':  update_play(dt); graphics.draw_play()
        elif state=='chyme': update_chyme(dt); graphics.draw_chyme()
        elif state=='feed':  update_feed(dt); graphics.draw_feed()
        elif state=='poop': poop_t += dt; graphics.draw_poop()
        else: win_t += dt; graphics.draw_end(state=='win')
        pygame.display.flip()
except Exception:
    try:
        err_path = os.path.join(SAVE_DIR, "crash_log.txt")
        with open(err_path, "w", encoding="utf-8") as ef:
            ef.write(traceback.format_exc())
    except Exception:
        pass
finally:
    if state == 'feed':
        save_feed_state()
    pygame.quit()
