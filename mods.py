import pygame, json, os, sys, importlib.util, ast, random
from config import MODS_DIR

_API_DOC = (
    "FOX SIMULATOR — MODDING API (Simple + Advanced)\n"
    "====================================================================\n"
    "1. CUSTOM PREY (Image + JSON):\n"
    "   Place <name>.png and (optionally) <name>.json into the mods folder:\n"
    '   {"name": "Mouse", "speed": 70.0, "scale": 0.9, "stool_fill": 0.2, "digest_time": 40.0, "stool_color": [90, 50, 35]}\n\n'
    "2. SCRIPTS (<name>.py):\n"
    "   Allowed modules: math, random, pygame, time.\n"
    "   If a runtime or syntax error occurs, it will be logged to mods_log.txt.\n\n"
    "   QUICK SCRIPT TEMPLATE (copy into my_mod.py):\n"
    "   -----------------------------------------------------------------\n"
    "   import pygame\n\n"
    "   def on_sandbox_start(api):\n"
    "       api.show_message('My mod is loaded!')\n\n"
    "   def on_key_down(api, key):\n"
    "       if key == pygame.K_h:\n"
    "           api.spawn_near_fox(count=3)\n"
    "           api.show_message('3 rabbits spawned near the fox!')\n\n"
    "   def on_tick(api, dt):\n"
    "       if api.every(10.0, 'auto_water'):\n"
    "           api.add_water(0.1)\n"
    "   -----------------------------------------------------------------\n\n"
    "3. AVAILABLE HOOKS (define only the ones you need):\n"
    "   - on_init(api)                      — called when mods are loaded\n"
    "   - on_sandbox_start(api)             — called when entering sandbox mode\n"
    "   - on_tick(api, dt)                  — called every frame (dt in seconds)\n"
    "   - on_key_down(api, key)             — called on key press (pygame.K_...)\n"
    "   - on_eat(api, mob)                  — fox caught prey\n"
    "   - on_berry_eat(api, berry_type)     — fox ate berries (0=lingonberry, 1=blueberry, 2=sea buckthorn)\n"
    "   - on_drink(api)                     — fox started drinking water\n"
    "   - on_digest_done(api, mob)          — prey finished digesting in stomach\n"
    "   - on_poop(api) / on_pee(api)        — fox pooped / peed\n"
    "   - on_sleep_change(api, is_sleeping) — fox fell asleep or woke up\n"
    "   - on_camera_change(api, cam_idx)    — camera switched (0..4)\n"
    "   - on_draw_world(api, screen, ox, oy) — draw over the world (camera 0)\n"
    "   - on_draw_ui(api, screen)           — draw over the UI layer\n"
    "   - on_update(mob, fox_x, fox_y, dt)  — custom AI behavior for <mob_id>.py\n\n"
    "4. DIRECT API PROPERTIES (read & write directly, e.g. api.rectum_fill = 1.0):\n"
    "   - api.fox_x, api.fox_y              — fox world coordinates (infinite chunk world)\n"
    "   - api.fox_pos                       — tuple (fox_x, fox_y)\n"
    "   - api.fox_facing                    — facing direction (-1 left, 1 right)\n"
    "   - api.fox_sleeping                  — whether the fox is sleeping (True / False)\n"
    "   - api.rectum_fill                   — bowel fullness (0.0 .. 1.0)\n"
    "   - api.bladder_fill                  — urinary bladder fullness (0.0 .. 1.0)\n"
    "   - api.urine_conc                    — urine concentration/color (0.0 .. 1.0)\n"
    "   - api.water_gut / api.water_reserve — water in GI tract and bloodstream\n"
    "   - api.nutrient_reserve              — absorbed nutrient reserve\n"
    "   - api.acid_level                    — gastric acid level (710 .. 880)\n"
    "   - api.world_time                    — in-game time of day (0.0 .. 24.0)\n"
    "   - api.time_paused                   — pause in-game time and physiology (True / False)\n"
    "   - api.is_night                      — whether it is currently night (read-only)\n"
    "   - api.feed_camera                   — active camera index (0..4)\n"
    "   - api.state                         — current game state ('feed', 'menu', ...)\n\n"
    "5. API HELPER METHODS:\n"
    "   - api.show_message(text, duration=2.5)\n"
    "   - api.spawn_near_fox(count=1, mod_id=None, radius=180) — spawn prey near the fox\n"
    "   - api.spawn_prey(x, y, mod_id=None) — spawn prey at world coordinates\n"
    "   - api.spawn_in_tract(stage='stomach', mod_id=None, digest=0.0, count=1, transit_h=None)\n"
    "       stage: 'mouth' | 'stomach' | 'intestine' | 'rectum' (transit_h — transit time in game hours)\n"
    "   - api.spawn_berry_in_tract(berry_type=0, stage='mouth', count=1, transit_h=None)\n"
    "   - api.feed_fox(mod_id=None, stage='mouth') — feed prey through the GI tract\n"
    "   - api.drink_water(amount=0.25) — give water through GI tract & kidneys\n"
    "   - api.add_food(amount=0.25) / api.add_water(amount=0.25) — quickly add stool/urine\n"
    "   - api.move_fox(dx, dy) / api.teleport_fox(x, y)\n"
    "   - api.world_to_screen(wx, wy) — convert world coordinates to screen (sx, sy)\n"
    "   - api.every(seconds, key='default') — returns True every N seconds inside on_tick\n"
    "   - api.is_key(pygame_key) — True while the key is held down\n"
    "   - api.advance_time(hours, simulate_phys=True) — fast-forward in-game time\n"
    "   - api.simulate_physiology(hours) — advance GI & kidney simulation without changing clock\n"
    "   - api.digest_all_stomach(progress=1.0)\n"
    "   - api.get_all_prey(stage=None) / api.clear_prey(stage=None)\n"
    "   - api.get_sphincters() / api.set_sphincter(name, amount) # 'cardia' | 'pylorus' | 'ileocecal'\n"
    "   - api.set_camera(cam_idx, layer=None) # cam_idx: 0..4, layer: 'si' | 'li'\n"
    "   - api.set_sleep(sleeping=True)\n"
    "   - api.add_puddle(x, y, rx=80, ry=40)\n"
    "   - api.get_world_objects() # dict: trees, rocks, bushes, logs, burrows, puddles\n"
    "   - api.set_stool_style(palette=None, color=None, seg_freq=None, seg_depth=None, shape=None)\n"
    "   - api.set_stool_layers(layers, rabbits=0, berries=0, water=0.0) # multi-layered / mixed stool\n"
    "   - api.get_stool_diet()\n"
    "   - api.poop() / api.pee() / api.clear_traces()\n"
    "   - api.get_poop_piles() / api.get_urine_piles() — lists of tracks in the world\n"
    "   - api.draw_text(screen, text, x, y, color=(255,255,255), size=22)\n"
    "   - api.draw_world_circle(screen, ox, oy, wx, wy, radius, color=(255,200,100))\n"
)

_EXAMPLE_MOD = (
    "# Rename this file to example_mod.py to enable the example mod!\n"
    "import pygame\n\n"
    "def on_sandbox_start(api):\n"
    "    api.show_message('Example mod active! H — rabbits, J — feed, K — drink.')\n\n"
    "def on_key_down(api, key):\n"
    "    if api.state != 'feed':\n"
    "        return\n"
    "    if key == pygame.K_h:\n"
    "        api.spawn_near_fox(count=3)\n"
    "        api.show_message('Spawned 3 rabbits near the fox!')\n"
    "    elif key == pygame.K_j:\n"
    "        api.feed_fox()\n"
    "        api.show_message('Fed the fox!')\n"
    "    elif key == pygame.K_k:\n"
    "        api.drink_water(0.3)\n"
    "        api.show_message('Fox drank water!')\n\n"
    "def on_berry_eat(api, berry_type):\n"
    "    names = ('lingonberries', 'blueberries', 'sea buckthorn')\n"
    "    api.show_message(f'The fox ate {names[berry_type % 3]}!')\n\n"
    "def on_sleep_change(api, is_sleeping):\n"
    "    if is_sleeping:\n"
    "        api.show_message('The fox curled up and fell asleep...')\n\n"
    "def on_tick(api, dt):\n"
    "    if api.state == 'feed' and api.every(15.0, 'example_water'):\n"
    "        api.add_water(0.05)\n"
)

try:
    os.makedirs(MODS_DIR, exist_ok=True)
    _readme_path = os.path.join(MODS_DIR, "MODDING_API.txt")
    with open(_readme_path, "w", encoding="utf-8") as _rf:
        _rf.write(_API_DOC)
    _example_path = os.path.join(MODS_DIR, "example_mod.py.txt")
    with open(_example_path, "w", encoding="utf-8") as _ef:
        _ef.write(_EXAMPLE_MOD)
except Exception:
    pass

CUSTOM_PREY = []
MOD_SCRIPTS = {}
DISABLED_MODS = set()

ALLOWED_IMPORTS = {"math", "random", "pygame", "time"}
FORBIDDEN_CALLS = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint"}

def is_mod_safe(py_path):
    try:
        with open(py_path, "r", encoding="utf-8") as f:
            source = f.read()
        tree = ast.parse(source, filename=py_path)
    except Exception:
        return False, "Синтаксическая ошибка в коде"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_pkg = alias.name.split(".")[0]
                if root_pkg not in ALLOWED_IMPORTS:
                    return False, f"Запрещённый модуль: {root_pkg}"
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root_pkg = node.module.split(".")[0]
                if root_pkg not in ALLOWED_IMPORTS:
                    return False, f"Запрещённый модуль: {root_pkg}"
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                return False, f"Запрещённая функция: {node.func.id}()"
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") and node.attr.endswith("__"):
                return False, f"Запрещённый атрибут: {node.attr}"
    return True, "OK"

_READABLE_STATS = {
    "fox_x", "fox_y", "fox_facing", "fox_sleeping",
    "rectum_fill", "bladder_fill", "urine_conc",
    "water_gut", "water_reserve", "nutrient_reserve",
    "acid_level", "hp", "state", "feed_camera", "intestine_toggle",
    "pylorus_open_amt", "cardia_open_amt", "ileocecal_open_amt",
    "world_time", "time_paused", "metabolic_rate", "is_night"
}

_WRITABLE_STATS = {
    "fox_x", "fox_y", "fox_facing", "fox_sleeping",
    "rectum_fill", "bladder_fill", "urine_conc",
    "water_gut", "water_reserve", "nutrient_reserve",
    "acid_level", "hp", "pylorus_open_amt", "cardia_open_amt", "ileocecal_open_amt",
    "world_time", "time_paused", "metabolic_rate"
}


class GameAPI:
    def __init__(self):
        self.custom_data = {}
        self._env = {}
        self._set_msg = None
        self._prey_cls = None
        self._timers = {}
        self._fonts = {}

    def bind(self, env_globals, set_msg_fn, prey_cls):
        self._env = env_globals
        self._set_msg = set_msg_fn
        self._prey_cls = prey_cls

    def __getattr__(self, name):
        if name in _READABLE_STATS:
            return self.get_stat(name)
        raise AttributeError(f"У объекта api нет атрибута '{name}'")

    def __setattr__(self, name, value):
        if name in _WRITABLE_STATS:
            self.set_stat(name, value)
        else:
            super().__setattr__(name, value)

    @property
    def fox_pos(self):
        return (float(self._env.get("fox_x", 1500.0)), float(self._env.get("fox_y", 1000.0)))

    def move_fox(self, dx, dy):
        fx = float(self._env.get("fox_x", 1500.0)) + float(dx)
        fy = float(self._env.get("fox_y", 1000.0)) + float(dy)
        self.teleport_fox(fx, fy)

    def teleport_fox(self, x, y):
        self._env["fox_x"] = float(x)
        self._env["fox_y"] = float(y)

    def add_food(self, amount=0.25):
        cur = float(self._env.get("rectum_fill", 0.0))
        self._env["rectum_fill"] = max(0.0, min(1.0, cur + float(amount)))
        return self._env["rectum_fill"]

    def add_water(self, amount=0.25):
        cur = float(self._env.get("bladder_fill", 0.0))
        self._env["bladder_fill"] = max(0.0, min(1.0, cur + float(amount)))
        return self._env["bladder_fill"]

    def feed_fox(self, mod_id=None, stage="mouth"):
        """Покормить лису добычей (помещает объект в 'mouth' или 'stomach' с запуском хука on_eat)."""
        st = stage if stage in ("mouth", "stomach") else "mouth"
        created = self.spawn_in_tract(stage=st, mod_id=mod_id, count=1)
        if created:
            trigger_hook("on_eat", created[0])
            return created[0]
        return None

    def drink_water(self, amount=0.25):
        """Напоить лису водой через ЖКТ (всасывается в кровь и фильтруется почками)."""
        amt = max(0.0, float(amount))
        self._env["water_gut"] = min(1.25, float(self._env.get("water_gut", 0.0)) + amt)
        diet = self._env.get("rectum_diet")
        if isinstance(diet, dict):
            diet["water"] = min(1.0, float(diet.get("water", 0.0)) + amt * 0.85)
        self._env["drinking_timer"] = 0.35
        trigger_hook("on_drink")
        return self._env["water_gut"]

    def world_to_screen(self, wx, wy):
        """Переводит координаты мира (wx, wy) в экранные координаты (sx, sy) для камеры 0."""
        w = float(self._env.get("W", 1280))
        h = float(self._env.get("H", 720))
        fx = float(self._env.get("fox_x", 1500.0))
        fy = float(self._env.get("fox_y", 1000.0))
        return (int(float(wx) + w * 0.5 - fx), int(float(wy) + h * 0.5 - fy))

    def spawn_near_fox(self, count=1, mod_id=None, radius=180.0):
        """Спавнит указанное количество добычи случайным образом вокруг лисы."""
        fx, fy = self.fox_pos
        spawned = []
        for _ in range(max(1, int(count))):
            rx = fx + random.uniform(-radius, radius)
            ry = fy + random.uniform(-radius * 0.8, radius * 0.8)
            mob = self.spawn_prey(rx, ry, mod_id=mod_id)
            if mob is not None:
                spawned.append(mob)
        return spawned

    def every(self, seconds, key="default"):
        """Возвращает True раз в N секунд (удобно вызывать внутри on_tick)."""
        now = pygame.time.get_ticks() / 1000.0
        last = self._timers.get(key)
        if last is None:
            self._timers[key] = now
            return False
        if now - last >= float(seconds):
            self._timers[key] = now
            return True
        return False

    def is_key(self, pygame_key):
        """Проверяет, зажата ли клавиша в данный момент."""
        keys = pygame.key.get_pressed()
        return bool(keys[pygame_key]) if 0 <= pygame_key < len(keys) else False

    def draw_text(self, screen, text, x, y, color=(255, 255, 255), size=22):
        """Упрощённая отрисовка текста на экране."""
        sz = max(10, min(72, int(size)))
        font = self._fonts.get(sz)
        if font is None:
            font = pygame.font.SysFont("arial", sz, bold=True)
            self._fonts[sz] = font
        surf = font.render(str(text), True, color)
        screen.blit(surf, (int(x), int(y)))

    def draw_world_circle(self, screen, ox, oy, wx, wy, radius, color=(255, 200, 100), width=0):
        """Упрощённая отрисовка круга в координатах мира (для on_draw_world)."""
        pygame.draw.circle(screen, color, (int(wx + ox), int(wy + oy)), int(radius), int(width))

    def get_stat(self, name):
        if name not in _READABLE_STATS:
            return None
        if name == "is_night":
            wt = float(self._env.get("world_time", 8.0))
            return wt >= 22.0 or wt < 5.0
        if name == "metabolic_rate":
            if "metabolic_rate" in self._env:
                return float(self._env["metabolic_rate"])
            wt = float(self._env.get("world_time", 8.0))
            return 0.75 if (self._env.get("fox_sleeping") or wt >= 22.0 or wt < 5.0) else 1.0
        return self._env.get(name)

    def set_stat(self, name, value):
        if name in _WRITABLE_STATS:
            self._env[name] = value

    def simulate_physiology(self, hours):
        """Продвигает физиологию ЖКТ и почек лисы на заданное количество игровых часов."""
        h = max(0.0, float(hours))
        if h <= 0.0:
            return
        env = self._env
        step_phys_fn = env.get("step_physiology")
        if callable(step_phys_fn):
            step_phys_fn(h)

        wt = float(env.get("world_time", 8.0))
        rate = float(env.get("metabolic_rate", 0.75 if (env.get("fox_sleeping") or wt >= 22.0 or wt < 5.0) else 1.0))
        phys_h = h * rate

        rabbits = env.get("feed_rabbits", [])
        cum = env.get("CUM")
        acid_cur = float(env.get("acid_level", env.get("ACID_START", 880.0)))
        rect_fill = float(env.get("rectum_fill", 0.0))
        n_res = float(env.get("nutrient_reserve", 0.0))
        w_res = float(env.get("water_reserve", 0.0))
        diet = env.get("rectum_diet")
        push_layer_fn = env.get("_push_rectum_layer")

        for r in rabbits:
            if r.state == "stomach":
                r.stomach_age += phys_h
                total_h = (r.digest_time / 18.0) if r.digest_time > 10.0 else max(0.5, r.digest_time)
                prep_h = total_h * 0.30
                active_h = max(0.2, total_h - prep_h)
                if acid_cur <= 760.0 and r.stomach_age >= prep_h:
                    r.digest = min(1.0, r.digest + phys_h / active_h)
                if r.digest >= 1.0 and cum:
                    r.state = "intestine"
                    r.s = cum[6]
                    r.absorb = 0.0
                    r.last_absorb_s = cum[6]
                    trigger_hook("on_digest_done", r)
            elif r.state == "intestine" and cum:
                r.transit_h = getattr(r, "transit_h", 0.0) + phys_h
                old_s = r.s
                r.s += 780.0 * phys_h
                si_ds = max(0.0, min(r.s, cum[20]) - max(old_s, cum[6]))
                li_ds = max(0.0, min(r.s, cum[28]) - max(old_s, cum[20]))
                r.absorb = min(1.0, max(0.0, (r.s - cum[6]) / max(1.0, cum[20] - cum[6])))
                n_res = min(3.0, n_res + si_ds * 0.00072)
                w_res = min(2.0, w_res + si_ds * 0.00024 + li_ds * 0.00078)
                if r.s >= cum[28]:
                    r.state = "rectum"
                    r.s = cum[28]
                    r.digest = 1.0
            elif r.state == "rectum":
                r.transit_h = getattr(r, "transit_h", 0.0) + phys_h
                r.s += 120.0 * phys_h
                r.digest -= phys_h * 2.0
                if r.digest <= 0.0:
                    r.state = "gone"
                    rect_fill = min(1.0, rect_fill + r.stool_fill)
                    if isinstance(diet, dict):
                        tr_h = getattr(r, "transit_h", 1.2)
                        cur_moist = max(0.15, min(0.95, 0.42 + diet.get("water", 0.0) * 0.55 + w_res * 0.12))
                        b_tp = getattr(r, "berry_type", None)
                        if b_tp is not None:
                            diet["berries"] = diet.get("berries", 0) + 1
                            diet["berry_type"] = int(b_tp) % 3
                            diet["water"] = min(1.0, diet.get("water", 0.0) + 0.14)
                            if callable(push_layer_fn):
                                push_layer_fn(f"berry_{int(b_tp) % 3}", transit_h=tr_h, moisture=min(0.98, cur_moist + 0.22), berry_type=b_tp)
                        elif r.mod_id:
                            diet["mod_prey"] = diet.get("mod_prey", 0) + 1
                            c_col = [max(0, min(255, int(c))) for c in r.stool_color] if (r.stool_color and len(r.stool_color) == 3) else None
                            if c_col:
                                diet["custom_color"] = c_col
                            if callable(push_layer_fn):
                                push_layer_fn("mod", c_col, transit_h=tr_h, moisture=cur_moist)
                        else:
                            diet["rabbits"] = diet.get("rabbits", 0) + 1
                            if callable(push_layer_fn):
                                push_layer_fn("rabbit", transit_h=tr_h, moisture=cur_moist)

        if rabbits:
            rabbits[:] = [r for r in rabbits if r.state != "gone"]

        env["nutrient_reserve"] = n_res
        env["water_reserve"] = w_res
        env["rectum_fill"] = min(1.0, rect_fill)

    def advance_time(self, hours, simulate_phys=True):
        h = float(hours)
        if simulate_phys:
            self.simulate_physiology(h)
        step_fn = self._env.get("step_world_time")
        if callable(step_fn):
            step_fn(h, advance_clock=True)
        elif "world_time" in self._env:
            self._env["world_time"] = (self._env["world_time"] + h) % 24.0

    def show_message(self, text, duration=2.5):
        if self._set_msg:
            self._set_msg(str(text), duration)

    def get_custom_prey_ids(self):
        return [m["id"] for m in CUSTOM_PREY]

    def spawn_prey(self, x, y, mod_id=None):
        if not self._prey_cls:
            return None
        x = float(x)
        y = float(y)
        is_blk = self._env.get("is_blocked")
        trees = self._env.get("trees", [])
        rocks = self._env.get("rocks", [])
        logs = self._env.get("logs", [])
        puddles = self._env.get("water_puddles", [])
        if callable(is_blk) and is_blk(x, y, 14, trees, rocks, logs, puddles):
            fx = self._env.get("fox_x", 1500.0)
            fy = self._env.get("fox_y", 1000.0)
            for _ in range(12):
                tx = x + random.uniform(-80, 80)
                ty = y + random.uniform(-80, 80)
                if not is_blk(tx, ty, 14, trees, rocks, logs, puddles):
                    x, y = tx, ty
                    break
            else:
                x, y = fx, fy
        mdata = next((m for m in CUSTOM_PREY if m["id"] == mod_id), None) if mod_id else None
        mob = self._prey_cls(x, y, mod_data=mdata)
        rabbits = self._env.get("feed_rabbits")
        if rabbits is not None:
            rabbits.append(mob)
        return mob

    def spawn_in_tract(self, stage="stomach", mod_id=None, digest=0.0, count=1, transit_h=None):
        """Спавнит добычу сразу в нужный отдел ЖКТ ('mouth', 'stomach', 'intestine', 'rectum')."""
        rabbits = self._env.get("feed_rabbits")
        cum = self._env.get("CUM")
        if not self._prey_cls or rabbits is None or not cum:
            return []

        fx = self._env.get("fox_x", 1500.0)
        fy = self._env.get("fox_y", 1000.0)
        mdata = next((m for m in CUSTOM_PREY if m["id"] == mod_id), None) if mod_id else None
        created = []

        for idx_c in range(max(1, int(count))):
            if stage in ("mouth", "stomach"):
                load = sum(1 for r in rabbits if r.state in ("mouth", "stomach"))
                if load >= 30:
                    break

            mob = self._prey_cls(fx, fy, mod_data=mdata)
            d_val = max(0.0, min(1.0, float(digest)))

            if stage == "mouth":
                mob.state = "mouth"
                mob.s = min(cum[3], idx_c * 44.0)
            elif stage == "stomach":
                mob.state = "stomach"
                mob.s = cum[4]
                mob.digest = d_val
                mob.stomach_age = 30.0 if d_val > 0 else 0.0
                mob.stomach_dx = random.uniform(-48, -14)
                mob.stomach_dy = random.uniform(-52, -32)
                mob.vx = random.uniform(10, 38)
                mob.vy = random.uniform(15, 45)
                mob.last_absorb_s = cum[6]
            elif stage == "intestine":
                mob.state = "intestine"
                mob.s = cum[6] + idx_c * 24.0
                mob.digest = 1.0
                mob.absorb = 0.0
                mob.last_absorb_s = mob.s
                mob.transit_h = float(transit_h) if transit_h is not None else 0.0
            elif stage == "rectum":
                mob.state = "rectum"
                mob.s = cum[28]
                mob.digest = max(0.1, 1.0 - d_val)
                mob.transit_h = float(transit_h) if transit_h is not None else 1.2
            else:
                continue

            if transit_h is not None and stage in ("mouth", "stomach"):
                mob.transit_h = float(transit_h)

            rabbits.append(mob)
            created.append(mob)
        return created

    def get_all_prey(self, stage=None):
        rabbits = self._env.get("feed_rabbits", [])
        if stage is None:
            return list(rabbits)
        return [r for r in rabbits if r.state == stage]

    def clear_prey(self, stage=None):
        rabbits = self._env.get("feed_rabbits")
        if rabbits is None:
            return
        if stage is None:
            rabbits.clear()
        else:
            rabbits[:] = [r for r in rabbits if r.state != stage]

    def digest_all_stomach(self, progress=1.0):
        rabbits = self._env.get("feed_rabbits", [])
        prog = max(0.0, min(1.0, float(progress)))
        count = 0
        for r in rabbits:
            if r.state in ("mouth", "stomach"):
                r.state = "stomach"
                r.stomach_age = 30.0
                r.digest = prog
                count += 1
        if count > 0 and "acid_level" in self._env:
            self._env["acid_level"] = 715.0
        return count

    def get_sphincters(self):
        return {
            "cardia": float(self._env.get("cardia_open_amt", 0.0)),
            "pylorus": float(self._env.get("pylorus_open_amt", 0.0)),
            "ileocecal": float(self._env.get("ileocecal_open_amt", 0.0)),
        }

    def set_sphincter(self, name, amount):
        amt = max(0.0, min(1.0, float(amount)))
        if name == "cardia":
            self._env["cardia_open_amt"] = amt
        elif name == "pylorus":
            self._env["pylorus_open_amt"] = amt
        elif name == "ileocecal":
            self._env["ileocecal_open_amt"] = amt
    def set_camera(self, cam_idx, layer=None):
        idx = max(0, min(4, int(cam_idx)))
        self._env["feed_camera"] = idx
        if layer in ("si", "li"):
            self._env["intestine_toggle"] = layer
        trigger_hook("on_camera_change", idx)

    def set_sleep(self, sleeping=True):
        new_st = bool(sleeping)
        old_st = bool(self._env.get("fox_sleeping", False))
        self._env["fox_sleeping"] = new_st
        if not new_st:
            self._env["fox_idle_timer"] = 0.0
        if old_st != new_st:
            trigger_hook("on_sleep_change", new_st)

    def add_puddle(self, x, y, rx=80, ry=40):
        cw = self._env.get("chunk_world")
        if cw is not None:
            cw.extra_puddles.append((x, y, rx, ry))
        puddles = self._env.get("water_puddles")
        if puddles is not None:
            puddles.append((x, y, rx, ry))

    def spawn_berry_in_tract(self, berry_type=0, stage="mouth", count=1, transit_h=None):
        """Спавнит лесные ягоды (0=брусника, 1=черника, 2=облепиха) в выбранный отдел ЖКТ."""
        rabbits = self._env.get("feed_rabbits")
        cum = self._env.get("CUM")
        if not self._prey_cls or rabbits is None or not cum:
            return []
        fx = self._env.get("fox_x", 1500.0)
        fy = self._env.get("fox_y", 1000.0)
        b_tp = int(berry_type) % 3
        created = []
        for idx_c in range(max(1, int(count))):
            if stage in ("mouth", "stomach"):
                load = sum(1 for r in rabbits if r.state in ("mouth", "stomach"))
                if load >= 30:
                    break
            berry = self._prey_cls(fx, fy, berry_type=b_tp)
            if stage == "mouth":
                berry.state = "mouth"
                berry.s = min(cum[3], idx_c * 18.0)
            elif stage == "stomach":
                berry.state = "stomach"
                berry.s = cum[4]
                berry.stomach_dx = random.uniform(-48, -14)
                berry.stomach_dy = random.uniform(-52, -32)
            elif stage == "intestine":
                berry.state = "intestine"
                berry.s = cum[6] + idx_c * 16.0
                berry.digest = 1.0
                berry.transit_h = float(transit_h) if transit_h is not None else 0.0
            elif stage == "rectum":
                berry.state = "rectum"
                berry.s = cum[28]
                berry.digest = 1.0
                berry.transit_h = float(transit_h) if transit_h is not None else 0.9
            else:
                continue
            if transit_h is not None and stage in ("mouth", "stomach"):
                berry.transit_h = float(transit_h)
            rabbits.append(berry)
            created.append(berry)
        return created

    def get_world_objects(self):
        """Возвращает списки объектов мира для модов."""
        return {
            "trees": list(self._env.get("trees", [])),
            "rocks": list(self._env.get("rocks", [])),
            "bushes": list(self._env.get("bushes", [])),
            "logs": list(self._env.get("logs", [])),
            "burrows": list(self._env.get("burrows", [])),
            "puddles": list(self._env.get("water_puddles", [])),
        }

    def set_stool_style(self, palette=None, color=None, seg_freq=None, seg_depth=None, shape=None):
        diet = self._env.get("rectum_diet")
        if diet is None:
            return
        if shape is not None:
            diet["shape"] = int(shape) % 10
            if palette is None and color is None and seg_freq is None and seg_depth is None:
                return
        else:
            diet.pop("shape", None)
        diet.pop("layers", None)
        if palette is not None:
            diet["palette"] = int(palette) % 7
        else:
            diet.pop("palette", None)
        if color is not None and len(color) == 3:
            diet["custom_color"] = [max(0, min(255, int(c))) for c in color]
        else:
            diet.pop("custom_color", None)
        if seg_freq is not None:
            diet["seg_freq"] = float(seg_freq)
        else:
            diet.pop("seg_freq", None)
        if seg_depth is not None:
            diet["seg_depth"] = float(seg_depth)
        else:
            diet.pop("seg_depth", None)

    def set_stool_layers(self, layers, rabbits=0, berries=0, water=0.0):
        """Задаёт многослойную структуру и консистенцию массы в прямой кишке."""
        diet = self._env.get("rectum_diet")
        if diet is None:
            return
        for k in ("palette", "custom_color", "seg_freq", "seg_depth"):
            diet.pop(k, None)
        diet["rabbits"] = int(rabbits)
        diet["berries"] = int(berries)
        diet["water"] = float(water)
        diet["layers"] = [dict(l) for l in layers]

    def get_stool_diet(self):
        diet = self._env.get("rectum_diet")
        return dict(diet) if diet is not None else {}

    def poop(self):
        fn = self._env.get("try_poop")
        if callable(fn):
            fn()

    def pee(self):
        if self._env.get("peeing_timer", 0.0) <= 0 and self._env.get("bladder_fill", 0.0) >= 0.05:
            self._env["peeing_timer"] = 1.5
            trigger_hook("on_pee")
            return True
        return False

    def get_poop_piles(self):
        return [list(p) for p in self._env.get("poop_piles", [])]

    def get_urine_piles(self):
        return [list(u) for u in self._env.get("urine_piles", [])]

    def clear_traces(self):
        if "poop_piles" in self._env:
            self._env["poop_piles"].clear()
        if "urine_piles" in self._env:
            self._env["urine_piles"].clear()

API = GameAPI()

def _log_mod_runtime_error(mod_id, hook_name, err):
    try:
        os.makedirs(MODS_DIR, exist_ok=True)
        with open(os.path.join(MODS_DIR, "mods_log.txt"), "a", encoding="utf-8") as lf:
            lf.write(f"\n[RUNTIME ERROR] {mod_id}.py в {hook_name}(): {err}")
    except Exception:
        pass

def trigger_hook(hook_name, *args):
    for mod_id, module in list(MOD_SCRIPTS.items()):
        if mod_id in DISABLED_MODS:
            continue
        fn = getattr(module, hook_name, None)
        if callable(fn):
            try:
                fn(API, *args)
            except Exception as err:
                DISABLED_MODS.add(mod_id)
                _log_mod_runtime_error(mod_id, hook_name, err)

def open_mods_folder():
    try:
        os.makedirs(MODS_DIR, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(MODS_DIR)
        elif sys.platform == "darwin":
            os.system(f'open "{MODS_DIR}"')
        else:
            os.system(f'xdg-open "{MODS_DIR}"')
    except Exception:
        pass

def load_mods():
    CUSTOM_PREY.clear()
    MOD_SCRIPTS.clear()
    DISABLED_MODS.clear()
    if not os.path.isdir(MODS_DIR):
        return

    exts = (".png", ".jpg", ".jpeg", ".webp", ".bmp")
    log_lines = []

    for fname in sorted(os.listdir(MODS_DIR)):
        full_path = os.path.join(MODS_DIR, fname)
        base_name, ext = os.path.splitext(fname)
        ext_low = ext.lower()

        if ext_low in exts:
            json_path = os.path.join(MODS_DIR, base_name + ".json")
            cfg = {
                "id": base_name,
                "name": base_name.capitalize(),
                "speed": 55.0,
                "scale": 1.0,
                "stool_fill": 0.25,
                "digest_time": 45.0,
                "stool_color": None
            }
            if os.path.exists(json_path):
                try:
                    with open(json_path, "r", encoding="utf-8") as jf:
                        user_cfg = json.load(jf)
                        for k in ("name", "speed", "scale", "stool_fill", "digest_time", "stool_color"):
                            if k in user_cfg:
                                cfg[k] = user_cfg[k]
                except Exception:
                    pass
            try:
                raw_img = pygame.image.load(full_path).convert_alpha()
                w, h = raw_img.get_size()
                if h > 0:
                    target_h = int(56 * float(cfg["scale"]))
                    target_w = max(8, int(w * (target_h / h)))
                    sprite_r = pygame.transform.smoothscale(raw_img, (target_w, target_h))
                    sprite_l = pygame.transform.flip(sprite_r, True, False)
                    cfg["sprite_r"] = sprite_r
                    cfg["sprite_l"] = sprite_l
                    CUSTOM_PREY.append(cfg)
                    log_lines.append(f"[PREY] {fname}")
            except Exception as err:
                log_lines.append(f"[ERROR PREY] {fname}: {err}")

        elif ext_low == ".py":
            safe, reason = is_mod_safe(full_path)
            if not safe:
                log_lines.append(f"[BLOCKED] {fname}: {reason}")
                continue
            try:
                spec = importlib.util.spec_from_file_location(f"user_mod_{base_name}", full_path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                MOD_SCRIPTS[base_name] = module
                log_lines.append(f"[LOADED] {fname}")
            except Exception as err:
                log_lines.append(f"[ERROR] {fname}: {err}")

    if log_lines:
        try:
            with open(os.path.join(MODS_DIR, "mods_log.txt"), "w", encoding="utf-8") as lf:
                lf.write("\n".join(log_lines))
        except Exception:
            pass

    trigger_hook("on_init")