import pygame, math, random
from config import W, H, tr

# ================= КАРТА ТРАКТА =================
PATH = [
    (360, 165,  54, 'mouth'),   # 0 полость пасти
    (560, 210,  50, 'mouth'),   # 1 глотка
    (610, 420,  42, 'eso'),     # 2 пищевод: удлинённый шейно-грудной участок
    (615, 645,  42, 'eso'),     # 3 длинный пищевод до кардии
    (665, 795, 126, 'stomach'), # 4 тело и свод желудка (справа на экране)
    (545, 815,  42, 'stomach'), # 5 пилорический выход (перегиб у печени и жёлчного пузыря)
    (470, 860,  34, 'si'),      # 6 верхний изгиб двенадцатиперстной кишки
    (455, 1005, 34, 'si'),      # 7 нисходящая часть ДПК вдоль правой доли поджелудочной
    (360, 1075, 34, 'si'),      # 8 переход в петли тощей кишки
    (520, 1095, 34, 'si'),      # 9
    (690, 1125, 34, 'si'),      # 10
    (490, 1165, 34, 'si'),      # 11
    (350, 1205, 34, 'si'),      # 12
    (540, 1245, 34, 'si'),      # 13
    (700, 1285, 34, 'si'),      # 14 подвздошная кишка
    (480, 1320, 34, 'si'),      # 15
    (360, 1365, 34, 'si'),      # 16
    (510, 1410, 34, 'si'),      # 17
    (640, 1445, 34, 'si'),      # 18
    (750, 1455, 34, 'si'),      # 19 конец подвздошной
    (850, 1420, 66, 'li'),      # 20 слепая кишка
    (890, 1270, 52, 'li'),      # 21 восходящая ободочная
    (880, 1120, 52, 'li'),      # 22
    (760, 1060, 52, 'li'),      # 23 поперечная ободочная
    (590, 1020, 52, 'li'),      # 24
    (230, 1120, 52, 'li'),      # 25 нисходящая ободочная
    (250, 1270, 52, 'li'),      # 26
    (300, 1420, 52, 'li'),      # 27
    (420, 1520, 46, 'rectum'),  # 28 сигмовидная/прямая кишка
    (470, 1610, 42, 'rectum'),  # 29 ампула прямой кишки
    (470, 1690, 32, 'exit'),    # 30 выход
]

SEGS = list(zip(PATH, PATH[1:]))
SEGLEN = [math.dist(a[:2], b[:2]) for a, b in SEGS]
CUM = [0.0]
for L in SEGLEN:
    CUM.append(CUM[-1] + L)
TOTAL = CUM[-1]

S_ESO, S_PYL, S_ILEO = CUM[2], CUM[5], CUM[20]
S_CARD = CUM[3] - 10.0
S_ANUS = CUM[29] + 0.45 * SEGLEN[29]

ZONE_COL = {
    'mouth': (190, 60, 70), 'eso': (170, 50, 62), 'stomach': (150, 45, 52),
    'si': (205, 95, 105), 'li': (150, 85, 62), 'rectum': (180, 80, 90), 'exit': (210, 100, 110)
}

def get_zone_name(zone):
    return tr(f"zone_{zone}")

def seg_color(i):
    z = PATH[i][3]
    if z == 'si':
        if i < 9:  return (216, 106, 114)
        if i < 14: return (205, 95, 105)
        return (196, 86, 100)
    if z == 'li':
        if i < 21: return (168, 96, 62)
        if i < 23: return (158, 89, 62)
        if i < 25: return (148, 82, 64)
        return (140, 78, 60)
    return ZONE_COL[z]

def sub_name(zone, s):
    if zone == 'mouth':
        return tr('sub_throat') if s > CUM[1] else tr('sub_oral')
    if zone == 'stomach':
        return tr('sub_pyloric') if s > CUM[5] - 70 else tr('sub_stomach_body')
    if zone == 'si':
        if s < CUM[9]:  return tr('sub_duodenum')
        if s < CUM[14]: return tr('sub_jejunum')
        return tr('sub_ileum')
    if zone == 'li':
        if s < CUM[21]: return tr('sub_cecum')
        if s < CUM[23]: return tr('sub_asc_colon')
        if s < CUM[25]: return tr('sub_trans_colon')
        if s < CUM[28]: return tr('sub_desc_colon')
        return tr('sub_sigmoid')
    if zone == 'rectum':
        return tr('sub_ampulla') if s >= CUM[29] else tr('sub_rectum_start')
    return ''

def shade(c, f):
    return (max(0, min(255, int(c[0] * f))), max(0, min(255, int(c[1] * f))), max(0, min(255, int(c[2] * f))))

# ================= КОНСТАНТЫ ФИЗИКИ И ИНТЕРФЕЙСА =================
OUTLINE = (55, 14, 20)
PLAYER_R = 10
ACID_START = 880
ACID_MIN   = 710
ACID_RATE  = 18
CHEWS      = [(1.2, .5, .25), (2.8, .5, .25), (4.4, .5, .25)]
TONGUE_T, TONGUE_DUR = 6.0, 2.5
TONGUE_R   = 55
TONGUE_REST = pygame.Vector2(400, 260)

GALL = (545, 695)
PANC = (505, 865)
MES_ROOT = (585, 1155)
LIVER = (575, 650)
SPLEEN = (790, 805)
HEART = (597, 530)
LUNG_L = (482, 415)
LUNG_R = (712, 415)

KIDNEY_R = (765, 945)  # анатомически левая почка (справа на экране) — ниже, за селезёнкой и тонкой кишкой
KIDNEY_L = (535, 890)  # анатомически правая почка (слева на экране) — выше, у привратника желудка
BLADDER_EMPTY = (555, 1550)
BLADDER_FULL = (565, 1510)
SPINE_X = 660

POOP_BTN = pygame.Rect(W - 230, 20, 210, 55)
SKIP_CHYME_BTN = pygame.Rect(W - 260, 20, 240, 48)
LAYER_BTN = pygame.Rect(W - 230, 85, 210, 45)
ORGAN_BTN = pygame.Rect(W - 230, 140, 210, 45)
FRONT_BTN = pygame.Rect(W - 230, 195, 210, 42)
BACK_BTN = pygame.Rect(W - 230, 244, 210, 42)
ORGAN_LAYERS = ('all', 'digestive', 'thoracic', 'urinary', 'off')

# ================= ГЕОМЕТРИЯ =================
def seg_closest(px, py, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    abx, aby = bx - ax, by - ay
    l2 = abx * abx + aby * aby or 1
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / l2))
    return ax + abx * t, ay + aby * t, t

def locate(px, py, hint, stomach_squeeze=0.0, intestine_wave=0.0, tract_focus_s=0.0):
    lo, hi = max(0, hint - 3), min(len(SEGS) - 1, hint + 3)
    best = None
    for i in range(lo, hi + 1):
        a, b = SEGS[i]
        cx, cy, t = seg_closest(px, py, a, b)
        d = math.hypot(px - cx, py - cy)

        r_mod = 1.0
        if i in (2, 3):
            s_cur = CUM[i] + t * SEGLEN[i]
            dist_v = abs(s_cur - S_CARD)
            if dist_v < 58.0:
                v_open = globals().get("cardia_open_amt", 0.0)
                r_mod = max(0.34, 1.0 - (0.64 - 0.60 * v_open) * math.exp(-(dist_v * dist_v) / 850.0))
        elif i == 4:
            r_mod = 1.0 - 0.10 * stomach_squeeze
        elif 6 <= i <= 27:
            s_cur = CUM[i] + t * SEGLEN[i]
            wave = math.sin(s_cur * 0.015 - intestine_wave) * 0.08
            dist = tract_focus_s - s_cur
            if 0 < dist < 120:
                local_pinch = math.exp(-((dist - 50) ** 2) / 1000) * (0.5 + 0.5 * math.sin(intestine_wave * 2)) * 0.35
                wave -= local_pinch
            r_mod = 1.0 + wave

        limit = (a[2] + (b[2] - a[2]) * t) * r_mod - PLAYER_R
        penalty = abs(i - hint) * 0.5
        score = d - limit + penalty
        if best is None or score < best[0]:
            best = (score, i, cx, cy, d, limit, t)
    return best

def path_point(s):
    s = max(0.0, min(TOTAL, s))
    for i, L in enumerate(SEGLEN):
        if s <= CUM[i] + L or i == len(SEGLEN) - 1:
            t = 0 if L == 0 else (s - CUM[i]) / L
            a, b = SEGS[i]
            return pygame.Vector2(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    return pygame.Vector2(PATH[-1][0], PATH[-1][1])

def zone_idx_at(s):
    for i in range(len(SEGS)):
        if s <= CUM[i + 1]:
            return i
    return len(SEGS) - 1

# ================= ТЕКСТУРЫ СЛИЗИСТОЙ =================
_rng_tract = random.Random(7)
MUCUS = []
for _ in range(240):
    i = _rng_tract.randrange(len(SEGS))
    a, b = SEGS[i]
    t = _rng_tract.random()
    cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    rad = a[2] + (b[2] - a[2]) * t
    ang = _rng_tract.uniform(0, 6.283)
    dist_ratio = _rng_tract.uniform(0, 0.75)
    ox = math.cos(ang) * dist_ratio
    oy = math.sin(ang) * dist_ratio
    r = _rng_tract.uniform(2, 5)
    MUCUS.append((cx, cy, ox, oy, rad, r, t, i))

VILLI = []
for i, (a, b) in enumerate(SEGS):
    if a[3] != 'si':
        continue
    n = max(4, int(SEGLEN[i] / 18))
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = SEGLEN[i] or 1
    ux, uy = dx / L, dy / L
    px_, py_ = -uy, ux
    for k in range(n + 1):
        t = k / n
        cxp, cyp = a[0] + dx * t, a[1] + dy * t
        rad = a[2] + (b[2] - a[2]) * t
        for side in (1, -1):
            VILLI.append((cxp, cyp, px_ * side, py_ * side, rad, t, i))

FOLDS = []
for i, (a, b) in enumerate(SEGS):
    if a[3] not in ('si', 'li', 'rectum'):
        continue
    n = max(3, int(SEGLEN[i] / 34))
    if a[3] == 'rectum':
        n = max(2, int(SEGLEN[i] / 45))
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = SEGLEN[i] or 1
    ux, uy = dx / L, dy / L
    px_, py_ = -uy, ux
    for k in range(1, n):
        t = k / n
        cxp, cyp = a[0] + dx * t, a[1] + dy * t
        rad = a[2] + (b[2] - a[2]) * t
        FOLDS.append((cxp, cyp, px_, py_, rad, t, i))