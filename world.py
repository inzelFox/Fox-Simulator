import pygame
import math
import random
from config import tr

CHUNK_SIZE = 1000

def _chunk_seed(world_seed, cx, cy):
    return (int(world_seed) * 73856093 ^ int(cx) * 19349663 ^ int(cy) * 83492791) & 0x7FFFFFFF

class ChunkWorld:
    def __init__(self, seed=None):
        self.seed = int(seed) if seed is not None else random.randint(100000, 999999)
        self.chunks = {}
        self.bush_states = {}
        self.extra_puddles = []

    def get_chunk(self, cx, cy):
        key = (int(cx), int(cy))
        ch = self.chunks.get(key)
        if ch is None:
            ch = self._generate_chunk(key[0], key[1])
            self.chunks[key] = ch
            if len(self.chunks) > 25:
                oldest = next(iter(self.chunks))
                if oldest != key:
                    del self.chunks[oldest]
        return ch

    def _generate_chunk(self, cx, cy):
        rng = random.Random(_chunk_seed(self.seed, cx, cy))
        x0 = cx * CHUNK_SIZE
        y0 = cy * CHUNK_SIZE
        is_spawn_chunk = (cx == 1 and cy == 1)

        meadows = []
        for _ in range(4):
            mx = rng.randint(80, CHUNK_SIZE - 80)
            my = rng.randint(80, CHUNK_SIZE - 80)
            rx = rng.randint(120, 240)
            ry = rng.randint(85, 175)
            meadows.append((mx, my, rx, ry, rng.randint(0, 3)))

        puddles = []
        p_count = rng.choice([0, 1, 1, 2])
        for _ in range(p_count):
            for _attempt in range(25):
                wx = x0 + rng.randint(180, CHUNK_SIZE - 180)
                wy = y0 + rng.randint(180, CHUNK_SIZE - 180)
                rx = rng.randint(80, 135)
                ry = rng.randint(48, 82)
                if is_spawn_chunk and math.hypot(wx - 1500, wy - 1000) < 260:
                    continue
                if any(math.hypot(wx - ox, wy - oy) < (rx + orx + 120) for ox, oy, orx, _ in puddles):
                    continue
                puddles.append((wx, wy, rx, ry))
                break

        def near_water(wx, wy, pad=50):
            for px, py, rx, ry in puddles:
                nx = (wx - px) / max(1, rx + pad)
                ny = (wy - py) / max(1, ry + pad)
                if nx * nx + ny * ny <= 1.0:
                    return True
            return False

        trees = []
        for _ in range(rng.randint(8, 15)):
            tx = x0 + rng.randint(65, CHUNK_SIZE - 65)
            ty = y0 + rng.randint(65, CHUNK_SIZE - 65)
            if is_spawn_chunk and math.hypot(tx - 1500, ty - 1000) < 210:
                continue
            if near_water(tx, ty, 62):
                continue
            if any(math.hypot(tx - ox, ty - oy) < 95 for ox, oy, *_ in trees):
                continue
            trees.append((tx, ty, rng.choice([0, 0, 1, 2]), round(rng.uniform(0.95, 1.32), 2)))
        rocks = []
        for _ in range(rng.randint(4, 8)):
            rx = x0 + rng.randint(60, CHUNK_SIZE - 60)
            ry = y0 + rng.randint(60, CHUNK_SIZE - 60)
            rr = rng.randint(38, 54) if rng.random() < 0.45 else rng.randint(11, 18)
            if is_spawn_chunk and math.hypot(rx - 1500, ry - 1000) < 190:
                continue
            if near_water(rx, ry, 45):
                continue
            if any(math.hypot(rx - t[0], ry - t[1]) < 80 for t in trees):
                continue
            if any(math.hypot(rx - ox, ry - oy) < 82 for ox, oy, _, _ in rocks):
                continue
            rocks.append((rx, ry, rr, rng.randint(0, 2)))

        bushes = []
        for _ in range(rng.randint(6, 11)):
            bx = x0 + rng.randint(65, CHUNK_SIZE - 65)
            by = y0 + rng.randint(65, CHUNK_SIZE - 65)
            if is_spawn_chunk and math.hypot(bx - 1500, by - 1000) < 150:
                continue
            if near_water(bx, by, 38):
                continue
            if any(math.hypot(bx - t[0], by - t[1]) < 60 for t in trees):
                continue
            if any(math.hypot(bx - rx, by - ry) < 50 for rx, ry, _, _ in rocks):
                continue
            if any(math.hypot(bx - ob[0], by - ob[1]) < 54 for ob in bushes):
                continue
            b_idx = len(bushes)
            b_key = f"{cx},{cy},{b_idx}"
            b_type = rng.randint(0, 2)
            if b_key in self.bush_states:
                b_cnt, b_regrow = self.bush_states[b_key]
            else:
                b_cnt = rng.randint(3, 5) if rng.random() < 0.72 else 0
                b_regrow = 0.0
            bushes.append([bx, by, b_cnt, b_type, b_regrow, b_key])

        logs = []
        for _ in range(rng.randint(2, 4)):
            lx = x0 + rng.randint(90, CHUNK_SIZE - 90)
            ly = y0 + rng.randint(90, CHUNK_SIZE - 90)
            if is_spawn_chunk and math.hypot(lx - 1500, ly - 1000) < 220:
                continue
            if near_water(lx, ly, 55):
                continue
            if any(math.hypot(lx - t[0], ly - t[1]) < 88 for t in trees):
                continue
            if any(math.hypot(lx - rx, ly - ry) < 82 for rx, ry, _, _ in rocks):
                continue
            if any(math.hypot(lx - olx, ly - oly) < 105 for olx, oly, *_ in logs):
                continue
            logs.append((lx, ly, rng.uniform(-0.45, 0.45), rng.random() < 0.6))

        burrows = []
        for _ in range(rng.choice([1, 1, 2])):
            for _attempt in range(20):
                hx = x0 + rng.randint(120, CHUNK_SIZE - 120)
                hy = y0 + rng.randint(120, CHUNK_SIZE - 120)
                if is_spawn_chunk and math.hypot(hx - 1500, hy - 1000) < 260:
                    continue
                if near_water(hx, hy, 60):
                    continue
                if any(math.hypot(hx - t[0], hy - t[1]) < 82 for t in trees):
                    continue
                if any(math.hypot(hx - rx, hy - ry) < 72 for rx, ry, _, _ in rocks):
                    continue
                burrows.append((hx, hy))
                break

        bg_surf = pygame.Surface((CHUNK_SIZE, CHUNK_SIZE)).convert()
        bg_surf.fill((82, 144, 70))

        meadow_cols = ((92, 156, 78), (76, 136, 66), (100, 162, 82), (88, 150, 84))
        for mx, my, rx, ry, tone in meadows:
            pygame.draw.ellipse(bg_surf, meadow_cols[tone % 4], (mx - rx, my - ry, rx * 2, ry * 2))

        if abs(cy) % 2 == 1:
            pts_h = []
            for step in range(11):
                lx = int((step / 10.0) * CHUNK_SIZE)
                wx = x0 + lx
                ly = int(CHUNK_SIZE * 0.5 + math.sin(wx * 0.0022 + self.seed) * 180.0)
                pts_h.append((lx, ly))
            for i in range(len(pts_h) - 1):
                p1, p2 = pts_h[i], pts_h[i + 1]
                if not near_water(x0 + (p1[0] + p2[0]) * 0.5, y0 + (p1[1] + p2[1]) * 0.5, 42):
                    pygame.draw.line(bg_surf, (118, 128, 72), p1, p2, 34)
                    pygame.draw.line(bg_surf, (134, 132, 84), p1, p2, 20)

        for _ in range(260):
            gx = rng.randint(12, CHUNK_SIZE - 12)
            gy = rng.randint(12, CHUNK_SIZE - 12)
            if not near_water(x0 + gx, y0 + gy, 10):
                pygame.draw.circle(bg_surf, (70, 128, 58), (gx, gy), 2)
                pygame.draw.line(bg_surf, (96, 160, 82), (gx, gy), (gx - 2, gy - 5), 1)
                pygame.draw.line(bg_surf, (96, 160, 82), (gx, gy), (gx + 3, gy - 4), 1)

        flower_cols = ((250, 230, 95), (245, 245, 250), (150, 185, 250), (245, 145, 175), (255, 185, 95))
        for _ in range(45):
            fx_l = rng.randint(18, CHUNK_SIZE - 18)
            fy_l = rng.randint(18, CHUNK_SIZE - 18)
            if not near_water(x0 + fx_l, y0 + fy_l, 14):
                fcol = rng.randint(0, 4)
                pygame.draw.circle(bg_surf, (64, 120, 54), (fx_l, fy_l + 2), 2)
                pygame.draw.circle(bg_surf, flower_cols[fcol], (fx_l, fy_l), 3)

        for wx, wy, rx, ry in puddles:
            lx, ly = wx - x0, wy - y0
            pygame.draw.ellipse(bg_surf, (148, 134, 96), (lx - rx - 14, ly - ry - 10, (rx + 14) * 2, (ry + 10) * 2))
            pygame.draw.ellipse(bg_surf, (124, 108, 74), (lx - rx - 6, ly - ry - 5, (rx + 6) * 2, (ry + 5) * 2))
            pygame.draw.ellipse(bg_surf, (44, 100, 158), (lx - rx, ly - ry, rx * 2, ry * 2))
            pygame.draw.ellipse(bg_surf, (66, 134, 196), (lx - rx + 8, ly - ry + 5, rx * 2 - 16, ry * 2 - 10))
            pygame.draw.ellipse(bg_surf, (86, 156, 214), (lx - rx + 20, ly - ry + 12, max(16, rx * 2 - 40), max(10, ry * 2 - 24)))

            for _ in range(rng.randint(4, 7)):
                ang_l = rng.uniform(0, math.tau)
                dist_l = math.sqrt(rng.uniform(0.05, 0.58))
                plx = int(lx + math.cos(ang_l) * rx * dist_l)
                ply = int(ly + math.sin(ang_l) * ry * dist_l)
                lw = rng.randint(7, 11)
                lh = max(4, int(lw * 0.62))
                pygame.draw.ellipse(bg_surf, (46, 118, 54), (plx - lw, ply - lh + 1, lw * 2, lh * 2))
                pygame.draw.ellipse(bg_surf, (72, 158, 76), (plx - lw, ply - lh, lw * 2, lh * 2))
                if rng.random() < 0.65:
                    fl_col = rng.choice(((255, 245, 225), (252, 212, 224), (255, 238, 165)))
                    pygame.draw.circle(bg_surf, fl_col, (plx, ply - 1), 3)

            for _ in range(rng.randint(4, 6)):
                ang_r = rng.uniform(0, math.tau)
                cx_r = int(lx + math.cos(ang_r) * (rx - 3))
                cy_r = int(ly + math.sin(ang_r) * (ry - 2))
                for k_r in range(rng.randint(4, 6)):
                    x0_s = int(cx_r + (k_r - 2.5) * 3.2)
                    y0_s = int(cy_r + rng.uniform(-2.0, 3.0) + 3)
                    x1_s = int(x0_s + rng.uniform(-4.0, 4.0))
                    y1_s = int(y0_s - rng.randint(14, 22))
                    pygame.draw.line(bg_surf, (64, 118, 48), (x0_s, y0_s), (x1_s, y1_s), 2)
                    if k_r % 2 == 0:
                        pygame.draw.ellipse(bg_surf, (92, 58, 36), (x1_s - 2, y1_s - 5, 4, 8))

        for hx, hy in burrows:
            lhx, lhy = hx - x0, hy - y0
            pygame.draw.ellipse(bg_surf, (112, 86, 58), (lhx - 28, lhy - 12, 56, 26))
            pygame.draw.ellipse(bg_surf, (84, 62, 40), (lhx - 22, lhy - 8, 44, 18))
            pygame.draw.ellipse(bg_surf, (28, 20, 16), (lhx - 15, lhy - 4, 30, 13))

        return {
            "cx": cx,
            "cy": cy,
            "bg_surf": bg_surf,
            "puddles": puddles,
            "trees": trees,
            "rocks": rocks,
            "bushes": bushes,
            "logs": logs,
            "burrows": burrows,
        }
    def get_active_chunks(self, wx, wy, radius_chunks=1):
        cx0 = int(math.floor(wx / CHUNK_SIZE))
        cy0 = int(math.floor(wy / CHUNK_SIZE))
        res = []
        for dy in range(-radius_chunks, radius_chunks + 1):
            for dx in range(-radius_chunks, radius_chunks + 1):
                res.append(self.get_chunk(cx0 + dx, cy0 + dy))
        return res

    def collect_objects_around(self, wx, wy, radius_chunks=1):
        chunks = self.get_active_chunks(wx, wy, radius_chunks=radius_chunks)
        trees, rocks, bushes, logs, burrows = [], [], [], [], []
        puddles = list(self.extra_puddles)
        for ch in chunks:
            trees.extend(ch["trees"])
            rocks.extend(ch["rocks"])
            bushes.extend(ch["bushes"])
            logs.extend(ch["logs"])
            burrows.extend(ch["burrows"])
            puddles.extend(ch["puddles"])
        return trees, rocks, bushes, logs, burrows, puddles

    def step_berries(self, hours):
        if hours <= 0.0:
            return
        for ch in self.chunks.values():
            for b in ch["bushes"]:
                if len(b) >= 6 and b[2] < 5:
                    b[4] += hours
                    while b[4] >= 3.5 and b[2] < 5:
                        b[2] += 1
                        b[4] -= 3.5
                    self.bush_states[b[5]] = [b[2], round(b[4], 2)]

    def record_bush_change(self, bush):
        if len(bush) >= 6:
            self.bush_states[bush[5]] = [int(bush[2]), round(float(bush[4]), 2)]

    def is_blocked(self, x, y, radius):
        trees, rocks, _, logs, _, puddles = self.collect_objects_around(x, y, radius_chunks=1)
        return is_blocked(x, y, radius, trees, rocks, logs, puddles)

def iter_generate_world(seed=None):
    yield 0.15, tr("load_prep"), None
    cw = ChunkWorld(seed=seed)
    yield 0.45, tr("load_trees"), None
    cw.get_active_chunks(1500.0, 1000.0, radius_chunks=1)
    yield 0.85, tr("load_bake"), None
    trees, rocks, bushes, logs, burrows, puddles = cw.collect_objects_around(1500.0, 1000.0, radius_chunks=1)
    yield 1.0, tr("load_ready"), {
        "seed": cw.seed,
        "chunk_world": cw,
        "bg_surf": None,
        "puddles": puddles,
        "trees": trees,
        "rocks": rocks,
        "bushes": bushes,
        "logs": logs,
        "burrows": burrows,
    }

def is_blocked(x, y, radius, trees, rocks, logs=None, puddles=None):
    for t in trees:
        tx, ty = t[0], t[1]
        sc = t[3] if len(t) > 3 else 1.0
        if math.hypot(x - tx, y - ty) < radius + 19.0 * sc:
            return True
    for rx, ry, rr, _ in rocks:
        if rr >= 24 and math.hypot(x - rx, y - ry) < radius + rr * 0.78:
            return True
    if logs:
        for l_item in logs:
            lx, ly = l_item[0], l_item[1]
            clamped_x = max(lx - 58.0, min(lx + 58.0, x))
            if math.hypot(x - clamped_x, y - (ly - 6.0)) < radius + 10.0:
                return True
    if puddles:
        for wx, wy, rx, ry in puddles:
            nx = (x - wx) / max(1.0, rx - 6.0 + radius * 0.45)
            ny = (y - wy) / max(1.0, ry - 4.0 + radius * 0.45)
            if nx * nx + ny * ny < 1.0:
                return True
    return False
