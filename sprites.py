import pygame, math
from config import screen

# ======================================================================
#  КРАСИВЫЕ ЛИСА И КРОЛИК (суперсэмплинг + кэш спрайтов + альфа-слой)
# ======================================================================
_SS = 3
_fox_cache = {}
_rab_cache = {}

OUTLINE  = (56, 26, 20)
ORANGE   = (234, 126, 54);  ORANGE_D = (192, 88, 32);   ORANGE_L = (252, 174, 106)
CREAM    = (252, 244, 232); CREAM_D  = (224, 202, 178)
DARK     = (46, 32, 29);    DARK_L   = (78, 56, 48);    NOSE_C   = (36, 25, 24)
EYE_AMB  = (208, 146, 58);  INNER_E  = (240, 188, 170); TAIL_D   = (104, 68, 52)
CLAW_C   = (228, 220, 206)

def _surf(w, h):
    return pygame.Surface((max(1, int(w)), max(1, int(h))), pygame.SRCALPHA)

def _ell(surf, col, cx, cy, rx, ry):
    if rx > 0 and ry > 0:
        pygame.draw.ellipse(surf, col, (int(cx - rx), int(cy - ry), int(rx * 2 + 1), int(ry * 2 + 1)))

def _cir(surf, col, cx, cy, r):
    if r > 0:
        pygame.draw.circle(surf, col, (int(cx), int(cy)), int(r))

def _pol(surf, col, pts):
    pygame.draw.polygon(surf, col, [(int(x), int(y)) for x, y in pts])

def _limb(surf, col, x1, y1, x2, y2, w):
    pygame.draw.line(surf, col, (int(x1), int(y1)), (int(x2), int(y2)), max(1, int(w)))
    _cir(surf, col, x1, y1, w / 2)
    _cir(surf, col, x2, y2, w / 2)

def _draw_fox_paw(surf, cx, cy, k, is_far=False):
    """Детализированная лисья лапа с разделёнными пальцами и изогнутыми когтями."""
    base_col = DARK_L if is_far else DARK
    hi_col   = (98, 72, 62) if is_far else (78, 56, 48)
    claw_col = (195, 186, 172) if is_far else CLAW_C

    # 1. Изогнутые когти из каждого пальца (рисуем первыми, чтобы выходили из-под шерсти пальцев)
    toes = [
        (cx - 2.2 * k, cy + 0.6 * k, 3.8 * k, 2.3 * k, 0.85),  # задний/боковой палец
        (cx + 1.8 * k, cy + 0.4 * k, 4.4 * k, 2.6 * k, 1.00),  # средний палец
        (cx + 5.2 * k, cy + 0.2 * k, 4.0 * k, 2.4 * k, 0.95),  # передний палец
    ]
    for tx, ty, rx, ry, sc_c in toes:
        c_pts = [
            (tx + rx * 0.45, ty - 0.8 * k * sc_c),
            (tx + rx * 0.85 + 3.6 * k * sc_c, ty + 0.4 * k * sc_c),
            (tx + rx * 0.95 + 4.8 * k * sc_c, ty + 2.2 * k * sc_c),
            (tx + rx * 0.55 + 2.2 * k * sc_c, ty + 1.6 * k * sc_c),
        ]
        _pol(surf, OUTLINE, c_pts)
        _pol(surf, claw_col, [
            (tx + rx * 0.50, ty - 0.3 * k * sc_c),
            (tx + rx * 0.85 + 3.1 * k * sc_c, ty + 0.5 * k * sc_c),
            (tx + rx * 0.92 + 4.1 * k * sc_c, ty + 1.8 * k * sc_c),
            (tx + rx * 0.58 + 2.0 * k * sc_c, ty + 1.2 * k * sc_c),
        ])

    # 2. Три отдельных пальца с тёмным контуром (чётко разделяют лапу на пальцы)
    for tx, ty, rx, ry, _ in toes:
        _ell(surf, OUTLINE, tx, ty, rx + 1.1 * k, ry + 1.1 * k)
        _ell(surf, base_col, tx, ty, rx, ry)
        _ell(surf, hi_col, tx - rx * 0.15, ty - ry * 0.35, rx * 0.55, ry * 0.40)

def _fur_tuft(surf, col, cx, cy, angle_rad, length, width):
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    px, py = -sa, ca
    pts = [
        (cx + px * width * 0.5, cy + py * width * 0.5),
        (cx + ca * length,      cy + sa * length),
        (cx - px * width * 0.5, cy - py * width * 0.5),
    ]
    _pol(surf, col, pts)

def _draw_tail_curve(surf, ov, X, Y, k, p0, p1, p2, r_base=16.5, r_tip=7.5, steps=22):
    """Многослойный пушистый хвост с контуром, тенью, остевым мехом и белым кончиком."""
    pts = []
    for j in range(steps + 1):
        t = j / steps
        bx = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        by = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        env = math.sin(min(1.0, t * 1.15 + 0.15) * math.pi * 0.85)
        r = (r_base * (0.55 + 0.55 * env) * (1.0 - 0.35 * t) + r_tip * t) * (1.0 + 0.08 * math.sin(t * 11))
        pts.append((bx, by, r, t))

    for bx, by, r, _ in pts:
        _cir(surf, OUTLINE, X(bx), Y(by), (r + 1.3) * k)

    for bx, by, r, t in pts:
        if t < 0.52:
            f = t / 0.52
            col = tuple(int(ORANGE[c] + (ORANGE_D[c] - ORANGE[c]) * f) for c in range(3))
        elif t < 0.78:
            f = (t - 0.52) / 0.26
            col = tuple(int(ORANGE_D[c] + (TAIL_D[c] - ORANGE_D[c]) * f) for c in range(3))
        else:
            col = CREAM
        _cir(surf, col, X(bx), Y(by), r * k)

    for j in range(3, steps - 1, 2):
        bx, by, r, t = pts[j]
        nx, ny = pts[j + 1][0] - bx, pts[j + 1][1] - by
        ang = math.atan2(ny, nx)
        c_tuft = CREAM if t >= 0.78 else (ORANGE if t < 0.52 else TAIL_D)
        _fur_tuft(surf, c_tuft, X(bx - math.sin(ang) * r * 0.7), Y(by + math.cos(ang) * r * 0.7),
                  ang + 2.3, 6.5 * k, 5.5 * k)
        if t < 0.72:
            _cir(ov, ORANGE_L + (85,), X(bx), Y(by - r * 0.32), r * 0.55 * k)
        else:
            _cir(ov, (255, 255, 255, 110), X(bx), Y(by - r * 0.25), r * 0.5 * k)

def _draw_fox_head(surf, ov, X, Y, k, hx, hy, mouth=0.0,
                   eyes_closed=False, strain=False, blink=False):
    """Стилизованная, мягкая и пропорциональная голова лисы, гармонирующая с телом."""
    # 1. Дальнее ухо
    _pol(surf, OUTLINE,  [(X(hx - 1), Y(hy - 6)), (X(hx + 6), Y(hy - 33)), (X(hx + 15), Y(hy - 7))])
    _pol(surf, ORANGE_D, [(X(hx + 0.5), Y(hy - 7)), (X(hx + 6), Y(hy - 30)), (X(hx + 13.5), Y(hy - 8))])
    _pol(surf, DARK,     [(X(hx + 3.2), Y(hy - 20)), (X(hx + 6), Y(hy - 30)), (X(hx + 9.8), Y(hy - 19))])

    # 2. Ближнее ухо
    _pol(surf, OUTLINE,  [(X(hx - 16), Y(hy - 4)), (X(hx - 10), Y(hy - 35)), (X(hx + 3), Y(hy - 7))])
    _pol(surf, ORANGE,   [(X(hx - 14.5), Y(hy - 5)), (X(hx - 10), Y(hy - 32)), (X(hx + 1.5), Y(hy - 8))])
    _pol(surf, INNER_E,  [(X(hx - 11), Y(hy - 9)), (X(hx - 9.2), Y(hy - 25)), (X(hx - 2), Y(hy - 9))])
    _pol(surf, DARK,     [(X(hx - 12.2), Y(hy - 22)), (X(hx - 10), Y(hy - 32)), (X(hx - 5.8), Y(hy - 21))])

    # 3. Мягкий объём черепа (чуть шире в щеках, без резких углов)
    _ell(surf, OUTLINE, X(hx - 1), Y(hy), 19.5 * k, 17.8 * k)
    _ell(surf, ORANGE,  X(hx - 1), Y(hy), 18.2 * k, 16.5 * k)
    _ell(ov, ORANGE_L + (85,), X(hx - 4), Y(hy - 7), 12.0 * k, 7.0 * k)

    # 4. Короткая, мягко закруглённая мордочка (вписана в череп)
    if mouth > 0.08:
        open_d = mouth * 10.5
        # Верхняя часть морды
        _ell(surf, OUTLINE, X(hx + 12.0), Y(hy + 2.8), 11.4 * k, 5.8 * k)
        _ell(surf, CREAM,   X(hx + 12.0), Y(hy + 2.8), 10.2 * k, 4.6 * k)
        _ell(surf, ORANGE,  X(hx + 10.2), Y(hy + 0.8), 9.0 * k, 3.4 * k)

        # Полость пасти (раскрывается клином: шире спереди, уже у угла рта)
        _pol(surf, OUTLINE, [
            (X(hx + 6.5),  Y(hy + 5.2)),
            (X(hx + 21.5), Y(hy + 4.6)),
            (X(hx + 19.2), Y(hy + 6.5 + open_d)),
            (X(hx + 7.5),  Y(hy + 7.2 + open_d * 0.25)),
        ])
        _pol(surf, (92, 20, 30), [
            (X(hx + 7.5),  Y(hy + 5.6)),
            (X(hx + 20.5), Y(hy + 5.0)),
            (X(hx + 18.4), Y(hy + 6.0 + open_d * 0.88)),
            (X(hx + 8.2),  Y(hy + 6.8 + open_d * 0.22)),
        ])
        _ell(surf, (224, 106, 120), X(hx + 13.8), Y(hy + 5.8 + open_d * 0.45), 4.6 * k, (1.4 + 1.1 * mouth) * k)

        # Аккуратные клыки
        _pol(surf, (250, 246, 238), [(X(hx + 17.6), Y(hy + 4.6)), (X(hx + 19.8), Y(hy + 4.6)), (X(hx + 18.7), Y(hy + 8.0))])
        ny_j = hy + 6.0 + open_d * 0.86
        _pol(surf, (250, 246, 238), [(X(hx + 16.8), Y(ny_j)), (X(hx + 19.0), Y(ny_j)), (X(hx + 18.0), Y(ny_j - 3.4))])

        # Нижняя челюсть с естественным углом раскрытия
        _limb(surf, OUTLINE, X(hx + 6.5), Y(hy + 7.8 + open_d * 0.25), X(hx + 19.6), Y(hy + 7.8 + open_d * 0.92), 4.6 * k)
        _limb(surf, CREAM,   X(hx + 6.0), Y(hy + 7.5 + open_d * 0.25), X(hx + 19.6), Y(hy + 7.6 + open_d * 0.92), 3.2 * k)
    else:
        _ell(surf, OUTLINE, X(hx + 12.2), Y(hy + 3.6), 11.2 * k, 6.4 * k)
        _ell(surf, CREAM,   X(hx + 12.2), Y(hy + 3.6), 10.0 * k, 5.2 * k)
        _ell(ov, CREAM_D + (100,), X(hx + 12.2), Y(hy + 6.0), 8.2 * k, 2.5 * k)
        _ell(surf, ORANGE,  X(hx + 10.2), Y(hy + 0.8), 9.0 * k, 3.6 * k)

        # Мягкая линия рта от угла щеки к носу
        pygame.draw.lines(surf, (52, 34, 30), False, [
            (int(X(hx + 8.0)),  int(Y(hy + 5.2))),
            (int(X(hx + 15.0)), int(Y(hy + 5.6))),
            (int(X(hx + 21.4)), int(Y(hy + 4.8))),
        ], max(1, int(1.4 * k)))

    # 5. Пушистые белые щёки (мягко перекрывают стык морды и черепа)
    cheek_pts = [
        (X(hx - 1),  Y(hy + 1.5)),
        (X(hx - 16), Y(hy + 5.0)),
        (X(hx - 9),  Y(hy + 7.5)),
        (X(hx - 18), Y(hy + 11.0)),
        (X(hx - 8),  Y(hy + 13.0)),
        (X(hx - 14), Y(hy + 16.5)),
        (X(hx + 1),  Y(hy + 14.0)),
        (X(hx + 8),  Y(hy + 8.5)),
    ]
    _pol(surf, CREAM_D, [(px, py + 1.2 * k) for px, py in cheek_pts])
    _pol(surf, CREAM,   cheek_pts)

    # 6. Аккуратный чёрный носик (вписан в кончик мордочки без ступеньки)
    _ell(surf, NOSE_C, X(hx + 22.0), Y(hy + 2.4), 3.1 * k, 2.4 * k)
    _cir(surf, (135, 125, 125), X(hx + 21.2), Y(hy + 1.6), 0.9 * k)

    # 7. Стилизованные янтарные глазки (в пропорциях тела)
    if eyes_closed or strain or blink:
        pygame.draw.arc(surf, (46, 30, 26),
                        (int(X(hx + 2.5)), int(Y(hy - 6.2)), int(8.2 * k), int(5.2 * k)),
                        3.3, 6.1, max(1, int(1.6 * k)))
        if strain:
            _cir(surf, (150, 205, 255), X(hx - 3), Y(hy - 14), 2.8 * k)
    else:
        _ell(surf, OUTLINE, X(hx + 6.2), Y(hy - 3.6), 3.6 * k, 4.2 * k)
        _ell(surf, EYE_AMB, X(hx + 6.2), Y(hy - 3.6), 2.9 * k, 3.5 * k)
        _ell(surf, (26, 18, 15), X(hx + 6.7), Y(hy - 3.4), 1.4 * k, 2.4 * k)
        _cir(surf, (255, 255, 255), X(hx + 5.4), Y(hy - 4.8), 1.0 * k)
        pygame.draw.line(surf, (66, 42, 34),
                         (int(X(hx + 2.5)), int(Y(hy - 7.8))),
                         (int(X(hx + 9.8)), int(Y(hy - 6.8))), max(1, int(1.4 * k)))

# ----------------------------- ЛИСА -----------------------------------
def _get_fox_breath(t_now, is_sleep=False, is_moving=False, breath_hold=0.0):
    """Единая формула ритма дыхания (синхронизирована с лёгкими в graphics.py)."""
    resp_rate = 1.05 if is_sleep else (2.45 if is_moving else 1.55)
    resp_ph = (t_now * resp_rate) % (math.pi * 2.0)
    raw_b = math.sin(resp_ph - 0.35 * math.sin(resp_ph))
    breath = (0.5 + 0.5 * raw_b) ** 1.15
    hold = max(0.0, min(1.0, float(breath_hold)))
    if hold > 0.0:
        breath = breath * (1.0 - hold) + 0.35 * hold
    # Однонаправленный прогресс выдоха: от пика вдоха (resp_ph ~ 1.75) до конца выдоха (resp_ph ~ 4.85)
    exhale_prog = -1.0
    if hold < 0.35 and 1.75 <= resp_ph <= 4.85:
        exhale_prog = (resp_ph - 1.75) / 3.10
    return breath, exhale_prog

def _render_fox(s, mouth, squat, strain, moving, phase, peeing, drinking, eat_berry_t=-1.0, eat_berry_type=0, eat_prey_t=-1.0, eat_bolus=1.0, anim_state='idle', urine_conc=0.45, breath=0.0):
    k = s * _SS
    ox, oy = 112 * k, 88 * k
    surf = _surf(216 * k, 152 * k)
    ov   = _surf(216 * k, 152 * k)
    def X(x): return ox + x * k
    def Y(y): return oy + y * k
    b_chest = breath * 2.2


    shadow_w = 54 if anim_state in ('sit_idle', 'pooped_sit') else (58 if anim_state == 'sleep_idle' else 52)
    shadow_x = -4 if anim_state == 'sit_idle' else 0
    _ell(ov, (28, 48, 26, 75), X(shadow_x), Y(42), shadow_w * k, 7.5 * k)

    # ==================== АНИМАЦИЯ: ПИТЬЁ У ВОДЫ (DRINKING) ====================
    if drinking:
        lap = math.sin(phase * math.pi / 2.0)  # ритм лакания языком (-1..+1)
        head_dip = 1.5 * max(0.0, lap)
        tail_wave = math.sin(phase * math.pi / 4.0) * 2.5

        # Хвост мягко опущен вниз к земле, как при водопое
        _draw_tail_curve(
            surf, ov, X, Y, k,
            p0=(-38, -2),
            p1=(-66, 12 + tail_wave * 0.4),
            p2=(-88, 28 + tail_wave),
            r_base=16.0, r_tip=8.5, steps=20
        )

        # Дальние лапы (передние слегка расставлены вперёд для опоры у воды)
        _limb(surf, OUTLINE,  X(28), Y(10), X(35), Y(38), 10.4 * k)
        _limb(surf, ORANGE_D, X(28), Y(10), X(32), Y(26), 9.2 * k)
        _limb(surf, DARK_L,   X(32), Y(26), X(35), Y(38), 7.2 * k)
        _draw_fox_paw(surf, X(36), Y(39), k, is_far=True)

        _limb(surf, OUTLINE,  X(-22), Y(10), X(-26), Y(38), 10.8 * k)
        _limb(surf, ORANGE_D, X(-22), Y(10), X(-24), Y(26), 9.6 * k)
        _limb(surf, DARK_L,   X(-24), Y(26), X(-26), Y(38), 7.2 * k)
        _draw_fox_paw(surf, X(-26), Y(39), k, is_far=True)

        # Туловище с лёгким наклоном вперёд к воде и дыханием
        _ell(surf, OUTLINE, X(0), Y(1 - b_chest * 0.25), (45.5 + b_chest * 0.45) * k, (25.0 + b_chest * 0.65) * k)
        _ell(surf, ORANGE,  X(0), Y(1 - b_chest * 0.25), (44.0 + b_chest * 0.45) * k, (23.5 + b_chest * 0.65) * k)
        _ell(ov, ORANGE_L + (100,), X(-4), Y(-9 - b_chest * 0.45), 34 * k, (11 + b_chest * 0.3) * k)
        _ell(ov, (172, 82, 34, 95), X(-2), Y(13 + b_chest * 0.25), 34 * k, (10 + b_chest * 0.3) * k)

        # Белая грудка аккуратно спереди (дышит в такт лёгким)
        _ell(surf, CREAM, X(36 + b_chest * 0.45), Y(13), (10.5 + b_chest * 0.55) * k, (10.5 + b_chest * 0.45) * k)
        _ell(ov, CREAM_D + (115,), X(36 + b_chest * 0.35), Y(16), 8.0 * k, 6.5 * k)

        # Бедро
        _ell(surf, ORANGE, X(-24), Y(6), 17.5 * k, 16.5 * k)
        _ell(ov, ORANGE_L + (75,), X(-27), Y(1), 10.5 * k, 8 * k)

        # Опущенная вперёд-вниз к воде шея (рисуем до ближней передней лапы, чтобы плечо чисто перекрывало стык)
        neck_drink = [
            (X(22), Y(-14)),
            (X(42), Y(0)),
            (X(55), Y(13 + head_dip)),
            (X(42), Y(22 + head_dip)),
            (X(28), Y(14)),
        ]
        _pol(surf, ORANGE, neck_drink)
        _pol(surf, CREAM, [
            (X(33), Y(8)),
            (X(48), Y(16 + head_dip)),
            (X(40), Y(23 + head_dip)),
            (X(29), Y(16)),
        ])
        pygame.draw.line(surf, OUTLINE, (int(X(26)), int(Y(-11))), (int(X(46)), int(Y(4 + head_dip))), max(1, int(2.4 * k)))

        # Ближние лапы
        _limb(surf, OUTLINE, X(22), Y(10), X(29), Y(38), 11.4 * k)
        _limb(surf, ORANGE,  X(22), Y(10), X(26), Y(26), 10.2 * k)
        _limb(surf, DARK,    X(26), Y(26), X(29), Y(38), 7.6 * k)
        _draw_fox_paw(surf, X(30), Y(39), k, is_far=False)

        _limb(surf, OUTLINE, X(-24), Y(12), X(-27), Y(38), 11.4 * k)
        _limb(surf, ORANGE,  X(-24), Y(12), X(-26), Y(27), 10.2 * k)
        _limb(surf, DARK,    X(-26), Y(27), X(-27), Y(38), 7.6 * k)
        _draw_fox_paw(surf, X(-27), Y(39), k, is_far=False)

        # Круги на воде перед мордой
        hx_d, hy_d = 52.0, 17.0 + head_dip
        lap_ext = max(0.0, lap)
        ripple_r = (6.0 + 9.0 * ((phase % 4) / 3.0))
        pygame.draw.ellipse(ov, (195, 232, 255, int(170 * (1.0 - (phase % 4) / 4.0))),
                            (int(X(hx_d + 18 - ripple_r)), int(Y(38 - ripple_r * 0.35)),
                             int(ripple_r * 2 * k), int(ripple_r * 0.7 * k)), max(1, int(1.4 * k)))

        # Голова, наклонённая к поверхности воды (с прикрытыми глазами при питье)
        _draw_fox_head(surf, ov, X, Y, k, hx=hx_d, hy=hy_d,
                       mouth=0.26 + 0.22 * lap_ext, strain=False, blink=True)

        # Язык выходит прямо из раскрытой пасти поверх нижней губы и тянется к воде
        if lap_ext > 0.05:
            t_x0, t_y0 = hx_d + 13.5, hy_d + 6.2
            t_x1, t_y1 = hx_d + 17.5 + 2.5 * lap_ext, hy_d + 11.5 + 8.5 * lap_ext
            _limb(surf, (145, 44, 58), X(t_x0), Y(t_y0), X(t_x1), Y(t_y1), 4.2 * k)
            _limb(surf, (238, 112, 128), X(t_x0), Y(t_y0), X(t_x1), Y(t_y1), 2.8 * k)

        surf.blit(ov, (0, 0))
        return surf

    # ==================== 1. СОСТОЯНИЕ: СОН (SLEEP_IDLE) ====================
    if anim_state == 'sleep_idle':
        breath_s = (breath - 0.5) * 3.0
        _ell(surf, OUTLINE,  X(-6), Y(16 + breath_s * 0.4), (48 + breath * 1.5) * k, (26 + breath * 1.4) * k)
        _ell(surf, ORANGE_D, X(-6), Y(16 + breath * 0.4), 46.5 * k, 24.5 * k)
        _ell(surf, ORANGE,   X(-9), Y(11 + breath * 0.4), 42 * k, 20.5 * k)
        _ell(ov, ORANGE_L + (95,), X(-16), Y(2 + breath * 0.4), 28 * k, 11 * k)

        for tx, ty in ((-32, 0), (-18, -5), (-2, -4)):
            _fur_tuft(surf, ORANGE_L, X(tx), Y(ty + breath * 0.4), -0.35, 7 * k, 6 * k)

        _ell(surf, OUTLINE, X(26), Y(35), 16 * k, 6.5 * k)
        _ell(surf, DARK,    X(26), Y(35), 14.8 * k, 5.4 * k)
        _draw_fox_paw(surf, X(33), Y(36), k, is_far=False)

        _draw_fox_head(surf, ov, X, Y, k, hx=18, hy=17 + breath * 0.3,
                       eyes_closed=True)

        _draw_tail_curve(
            surf, ov, X, Y, k,
            p0=(-44, 18),
            p1=(-24, 44),
            p2=(27, 29 + breath * 0.3),
            r_base=16.0, r_tip=15.5, steps=24
        )
        surf.blit(ov, (0, 0))
        return surf

    # ==================== 2. СОСТОЯНИЕ: СИДИТ (SIT_IDLE) ====================
    if anim_state == 'sit_idle':
        breath = (breath - 0.5) * 2.6
        blink = (phase == 6)

        _ell(surf, OUTLINE,  X(-18), Y(22), 21 * k, 18 * k)
        _ell(surf, ORANGE_D, X(-18), Y(22), 19.5 * k, 16.5 * k)
        _ell(surf, ORANGE,   X(-16), Y(18), 16.5 * k, 13.5 * k)
        _ell(ov, ORANGE_L + (80,), X(-20), Y(12), 10 * k, 6.5 * k)
        _limb(surf, DARK, X(-14), Y(34), X(4), Y(38), 7.8 * k)
        _draw_fox_paw(surf, X(5), Y(39), k, is_far=False)

        _limb(surf, ORANGE_D, X(18), Y(2 + breath), X(22), Y(22), 9.5 * k)
        _limb(surf, DARK_L,   X(22), Y(22), X(24), Y(38), 7.4 * k)
        _draw_fox_paw(surf, X(25), Y(39), k, is_far=True)

        body_pts = [
            (X(-26), Y(26)),
            (X(-22), Y(-6 + breath)),
            (X(-2),  Y(-32 + breath)),
            (X(18),  Y(-28 + breath)),
            (X(24),  Y(4 + breath)),
            (X(12),  Y(32)),
            (X(-14), Y(36)),
        ]
        _pol(surf, OUTLINE, body_pts)
        _ell(surf, ORANGE, X(0), Y(2 + breath * 0.6), 23 * k, 32 * k)
        _ell(ov, ORANGE_L + (90,), X(-8), Y(-6 + breath * 0.6), 13 * k, 22 * k)

        _ell(surf, CREAM,   X(13), Y(-2 + breath * 0.7), 12 * k, 21 * k)
        _ell(ov, CREAM_D + (115,), X(13), Y(5 + breath * 0.7), 9.5 * k, 14 * k)

        for ty in (-12, -4, 4, 11):
            _fur_tuft(surf, CREAM, X(18), Y(ty + breath * 0.7), 0.22, 6.0 * k, 6.5 * k)

        _limb(surf, OUTLINE, X(12), Y(2 + breath), X(16), Y(38), 10.6 * k)
        _limb(surf, ORANGE,  X(12), Y(2 + breath), X(14), Y(21), 9.4 * k)
        _limb(surf, DARK,    X(14), Y(21), X(16), Y(38), 7.6 * k)
        _draw_fox_paw(surf, X(17), Y(39), k, is_far=False)

        _draw_tail_curve(
            surf, ov, X, Y, k,
            p0=(-26, 26),
            p1=(-46, 42),
            p2=(4, 40),
            r_base=14.5, r_tip=9.5, steps=20
        )

        _draw_fox_head(surf, ov, X, Y, k, hx=12, hy=-40 + breath,
                       mouth=mouth, blink=blink)

        surf.blit(ov, (0, 0))
        return surf

    # ==================== 3. СОСТОЯНИЕ: ПРИСЕД (POOPED_SIT) ====================
    if anim_state == 'pooped_sit':
        strain_on = (strain > 0.1) or (squat > 0.1)
        breath = (breath - 0.5) * 1.8

        _draw_tail_curve(
            surf, ov, X, Y, k,
            p0=(-34, 15),
            p1=(-64, -6),
            p2=(-88, 28),
            r_base=14.0, r_tip=8.5, steps=22
        )

        _limb(surf, OUTLINE,  X(22), Y(-4), X(24), Y(38), 10.2 * k)
        _limb(surf, ORANGE_D, X(22), Y(-4), X(23), Y(18), 9.0 * k)
        _limb(surf, DARK_L,   X(23), Y(18), X(24), Y(38), 7.4 * k)
        _draw_fox_paw(surf, X(25), Y(39), k, is_far=True)

        _limb(surf, DARK_L, X(-18), Y(22), X(-4), Y(28), 8.2 * k)
        _limb(surf, DARK_L, X(-4),  Y(28), X(-14), Y(38), 7.4 * k)
        _draw_fox_paw(surf, X(-12), Y(39), k, is_far=True)

        body_poly = [
            (X(-38), Y(18)),
            (X(-32), Y(2 + breath)),
            (X(-12), Y(-14 + breath)),
            (X(12),  Y(-20 + breath)),
            (X(28),  Y(-12 + breath)),
            (X(28),  Y(12 + breath)),
            (X(8),   Y(22)),
            (X(-22), Y(28)),
        ]
        _pol(surf, OUTLINE, body_poly)
        _ell(surf, ORANGE, X(-4), Y(4 + breath * 0.5), 35 * k, 21 * k)
        _ell(ov, ORANGE_L + (95,), X(-8), Y(-8 + breath * 0.5), 24 * k, 9 * k)
        _ell(ov, (170, 82, 34, 95), X(-4), Y(15), 26 * k, 8 * k)

        _ell(surf, CREAM, X(22), Y(-2 + breath * 0.6), 12 * k, 16 * k)
        _ell(ov, CREAM_D + (115,), X(22), Y(5 + breath * 0.6), 9 * k, 10 * k)
        for ty, plen in ((0, 5.2), (6, 5.8), (11, 4.2)):
            _fur_tuft(surf, CREAM, X(27.5), Y(ty + breath * 0.6), 0.22, plen * k, 6.8 * k)

        _limb(surf, OUTLINE, X(16), Y(-4 + breath * 0.5), X(18), Y(38), 10.8 * k)
        _limb(surf, ORANGE,  X(16), Y(-4 + breath * 0.5), X(17), Y(18), 9.6 * k)
        _limb(surf, DARK,    X(17), Y(18), X(18), Y(38), 7.6 * k)
        _draw_fox_paw(surf, X(19), Y(39), k, is_far=False)

        hip_p   = (X(-24), Y(12))
        knee_p  = (X(-6),  Y(24))
        ankle_p = (X(-22), Y(37))
        toe_p   = (X(-8),  Y(38))

        _ell(surf, OUTLINE, X(-22), Y(16), 17.5 * k, 14.5 * k)
        _ell(surf, ORANGE,  X(-22), Y(16), 16.0 * k, 13.0 * k)
        _ell(ov, ORANGE_L + (80,), X(-24), Y(11), 10 * k, 6 * k)

        pygame.draw.line(surf, OUTLINE, hip_p, knee_p, max(1, int(13.0 * k)))
        pygame.draw.line(surf, OUTLINE, knee_p, ankle_p, max(1, int(10.0 * k)))
        pygame.draw.line(surf, OUTLINE, ankle_p, toe_p, max(1, int(9.0 * k)))

        pygame.draw.line(surf, ORANGE_D, hip_p, knee_p, max(1, int(11.0 * k)))
        _cir(surf, ORANGE_D, knee_p[0], knee_p[1], 5.5 * k)
        pygame.draw.line(surf, DARK, knee_p, ankle_p, max(1, int(8.0 * k)))
        _cir(surf, DARK, ankle_p[0], ankle_p[1], 4.0 * k)
        pygame.draw.line(surf, DARK, ankle_p, toe_p, max(1, int(7.4 * k)))
        _draw_fox_paw(surf, X(-7), Y(39), k, is_far=False)

        neck_p = [
            (X(6),  Y(-17 + breath * 0.5)),
            (X(24), Y(-33 + breath * 0.5)),
            (X(37), Y(-25 + breath * 0.5)),
            (X(32), Y(-10 + breath * 0.5)),
        ]
        _pol(surf, ORANGE, neck_p)
        _pol(surf, CREAM, [
            (X(24), Y(-24 + breath * 0.5)),
            (X(37), Y(-25 + breath * 0.5)),
            (X(33), Y(-8 + breath * 0.5)),
            (X(20), Y(-8 + breath * 0.5)),
        ])
        _limb(surf, OUTLINE, X(6),  Y(-17 + breath * 0.5), X(24), Y(-33 + breath * 0.5), 2.4 * k)
        _limb(surf, OUTLINE, X(37), Y(-25 + breath * 0.5), X(35), Y(-15 + breath * 0.5), 2.4 * k)

        _draw_fox_head(surf, ov, X, Y, k, hx=34, hy=-30 + breath * 0.5,
                       mouth=mouth, strain=strain_on)

        surf.blit(ov, (0, 0))
        return surf

    # ==================== 4 и 5. СТОИТ (IDLE) И ИДЁТ (WALK) ====================
    is_walk = ((anim_state == 'walk') or moving) and (not peeing)
    sw  = math.sin(phase * math.pi / 4) * 7.5 if is_walk else 0.0
    bob = (math.sin(phase * math.pi / 4) * 1.8) if is_walk else (-b_chest * 0.45)
    tail_wave = math.sin(phase * math.pi / 4) * (5.0 if is_walk else 2.2)
    blink = (not is_walk) and (phase == 6)

    # Расчёт фаз внешней анимации поглощения добычи (eat_prey_t: 0.0 .. 2.65 сек) и ягод (eat_berry_t: 0.0 .. 1.65 сек)
    chew_mouth = mouth
    head_shift_x, head_shift_y = 0.0, 0.0
    cheek_puff = 0.0
    swallow_wave_prog = -1.0  # 0.0 = верх шеи под челюстью -> 1.0 = низ белой груди/передней части туловища
    swallow_bolus = eat_bolus
    chomp_fx = 0.0
    berry_in_mouth_vis = 0.0

    if eat_berry_t >= 0.0:
        swallow_bolus = 0.42
        if eat_berry_t < 0.34:
            # Фаза 1: мягкий наклон головы вперёд и срывание ягоды с ветки
            p1 = eat_berry_t / 0.34
            reach = math.sin(p1 * math.pi)
            chew_mouth = 0.48 * reach
            head_shift_x = 3.4 * reach
            head_shift_y = 2.4 * reach
            berry_in_mouth_vis = 1.0 if p1 < 0.88 else (1.0 - (p1 - 0.88) / 0.12)
        elif eat_berry_t < 0.92:
            # Фаза 2: 2 быстрых жевка с прищуром и слегка припухшей щекой
            p2 = (eat_berry_t - 0.34) / 0.58
            chomp = abs(math.sin(p2 * math.pi * 2.0))
            chew_mouth = 0.08 + 0.32 * chomp
            cheek_puff = (1.1 - 0.45 * chomp) * 0.55
            head_shift_y = -0.8 * (1.0 - chomp)
            chomp_fx = 1.0 if chomp > 0.72 else 0.0
            berry_in_mouth_vis = max(0.0, 1.0 - p2 * 1.15)
            blink = True
        elif eat_berry_t < 1.65:
            # Фаза 3: аккуратный глоток + небольшой бугорок проходит по шее и груди (синхронно с пищеводом)
            p3 = (eat_berry_t - 0.92) / 0.73
            gulp_lift = math.sin(min(1.0, p3 * 2.4) * math.pi)
            head_shift_x = -1.1 * gulp_lift
            head_shift_y = -2.2 * gulp_lift
            chew_mouth = 0.0
            swallow_wave_prog = p3
            blink = (p3 < 0.45)

    elif eat_prey_t >= 0.0:
        if eat_prey_t < 0.48:
            # Фаза 1: широко раскрывает пасть и втягивает кролика внутрь
            p1 = eat_prey_t / 0.48
            chew_mouth = 0.95 * math.sin(min(1.0, p1 * 1.35) * (math.pi * 0.5))
            head_shift_x = 2.5 * math.sin(p1 * math.pi)
            head_shift_y = 1.8 * math.sin(p1 * math.pi)
            cheek_puff = 2.4 * max(0.0, (p1 - 0.45) / 0.55) * eat_bolus
            blink = (p1 > 0.55)
        elif eat_prey_t < 1.38:
            # Фаза 2: 3 ритмичных чавкающих жевка с раздутыми щеками и прищуром
            p2 = (eat_prey_t - 0.48) / 0.90  # 0..1 за 3 цикла
            chomp = abs(math.sin(p2 * math.pi * 3.0))
            chew_mouth = 0.12 + 0.54 * chomp
            cheek_puff = (2.8 - 1.2 * chomp) * eat_bolus
            head_shift_y = -1.4 * (1.0 - chomp)
            chomp_fx = 1.0 if chomp > 0.65 else 0.0
            blink = True
        elif eat_prey_t < 2.65:
            # Фаза 3: глоток (голова слегка приподнимается) + волна-бугорок бежит по шее и груди
            p3 = (eat_prey_t - 1.38) / 1.27
            gulp_lift = math.sin(min(1.0, p3 * 2.4) * math.pi)
            head_shift_x = -1.8 * gulp_lift
            head_shift_y = -3.8 * gulp_lift
            chew_mouth = 0.0
            swallow_wave_prog = p3
            blink = (p3 < 0.42)

    _draw_tail_curve(
        surf, ov, X, Y, k,
        p0=(-38, -5 + bob * 0.5),
        p1=(-68, -14 + tail_wave * 0.5),
        p2=(-92, -28 + tail_wave),
        r_base=16.0, r_tip=8.5, steps=20
    )

    _limb(surf, OUTLINE,  X(24 - sw), Y(8 + bob),  X(27 - sw), Y(38), 10.4 * k)
    _limb(surf, ORANGE_D, X(24 - sw), Y(8 + bob),  X(26 - sw), Y(26 + bob), 9.2 * k)
    _limb(surf, DARK_L,   X(26 - sw), Y(26 + bob), X(27 - sw), Y(38), 7.2 * k)
    _draw_fox_paw(surf, X(27 - sw), Y(39), k, is_far=True)

    _limb(surf, OUTLINE,  X(-22 + sw), Y(10 + bob), X(-26 + sw), Y(38), 10.8 * k)
    _limb(surf, ORANGE_D, X(-22 + sw), Y(10 + bob), X(-24 + sw), Y(26 + bob), 9.6 * k)
    _limb(surf, DARK_L,   X(-24 + sw), Y(26 + bob), X(-26 + sw), Y(38), 7.2 * k)
    _draw_fox_paw(surf, X(-26 + sw), Y(39), k, is_far=True)

    _ell(surf, OUTLINE, X(0), Y(-2 + bob), (45.5 + b_chest * 0.45) * k, (25.5 + b_chest * 0.65) * k)
    _ell(surf, ORANGE,  X(0), Y(-2 + bob), (44.0 + b_chest * 0.45) * k, (24.0 + b_chest * 0.65) * k)
    _ell(ov, ORANGE_L + (100,),    X(-4), Y(-12 + bob - b_chest * 0.25), 34 * k, (11 + b_chest * 0.3) * k)
    _ell(ov, (172, 82, 34, 95),    X(-2), Y(10 + bob + b_chest * 0.25),  34 * k, (10 + b_chest * 0.3) * k)

    # Если комок дошёл до нижнего отдела пищевода (swallow_wave_prog > 0.55), расширяется передняя часть груди
    chest_bulge = ((4.8 * swallow_bolus * math.sin(((swallow_wave_prog - 0.52) / 0.48) * math.pi)) if swallow_wave_prog > 0.52 else 0.0) + b_chest * 0.75
    _ell(surf, CREAM, X(30 + chest_bulge * 0.45), Y(4 + bob), (15.5 + chest_bulge * 0.65) * k, (17.5 + chest_bulge * 0.45) * k)
    _ell(ov, CREAM_D + (115,), X(30), Y(10 + bob), 12 * k, 10 * k)
    for ty in (-6, 1, 8, 14):
        _fur_tuft(surf, CREAM, X(41 + chest_bulge * 0.7), Y(ty + bob), 0.25, 6.5 * k, 5.5 * k)

    _ell(surf, ORANGE, X(-24), Y(6 + bob), 17.5 * k, 16.5 * k)
    _ell(ov, ORANGE_L + (75,), X(-27), Y(1 + bob), 10.5 * k, 8 * k)

    _limb(surf, OUTLINE, X(20 + sw), Y(8 + bob),  X(23 + sw), Y(38), 11.4 * k)
    _limb(surf, ORANGE,  X(20 + sw), Y(8 + bob),  X(22 + sw), Y(26 + bob), 10.2 * k)
    _limb(surf, DARK,    X(22 + sw), Y(26 + bob), X(23 + sw), Y(38), 7.6 * k)
    _draw_fox_paw(surf, X(24 + sw), Y(39), k, is_far=False)

    # Анимированная струя мочи (самец: рисуется ПОД поднятой ближней лапой)
    if peeing:
        from Fox_PeesAndPoops import get_urine_colors
        _, _, u_core, u_hi = get_urine_colors(urine_conc)

        t_flow = (pygame.time.get_ticks() / 110.0)
        start_x, start_y = -11.0, 20.5 + bob
        end_x, end_y = -34.0, 40.0
        steps_u = 14
        stream_pts = []
        for i in range(steps_u + 1):
            frac = i / steps_u
            wobble = math.sin(frac * 8.0 - t_flow * 2.5) * 1.1 * frac
            ux = start_x + (end_x - start_x) * (frac ** 0.80) + wobble
            uy = start_y + (end_y - start_y) * (frac ** 1.48)
            stream_pts.append((X(ux), Y(uy)))

        if len(stream_pts) >= 2:
            pygame.draw.lines(surf, u_core, False, stream_pts, max(2, int(3.2 * k)))
            pygame.draw.lines(surf, u_hi, False, stream_pts, max(1, int(1.4 * k)))

        for d_idx in range(6):
            p_frac = ((d_idx / 6.0) + (t_flow * 0.28)) % 1.0
            ux = start_x + (end_x - start_x) * (p_frac ** 0.80)
            uy = start_y + (end_y - start_y) * (p_frac ** 1.48)
            r_drop = (2.4 - 0.8 * p_frac) * k
            _cir(surf, u_core, X(ux), Y(uy), r_drop)

        for sp in range(4):
            sp_phase = (t_flow * 0.45 + sp * 0.25) % 1.0
            ang = -0.4 - sp * 0.75
            sx_sp = end_x + math.cos(ang) * sp_phase * 7.5
            sy_sp = end_y + math.sin(ang) * sp_phase * 5.0 + (sp_phase ** 2) * 3.5
            _cir(ov, u_hi + (int(220 * (1.0 - sp_phase)),),
                 X(sx_sp), Y(sy_sp), max(0.8, (1.8 - sp_phase) * k))

    if peeing:
        lift = 1.0 + 0.12 * math.sin(phase * math.pi / 2)
        hip_u   = (X(-24), Y(8 + bob))
        knee_u  = (X(-10), Y(4 + bob - 2.5 * lift))
        ankle_u = (X(-21), Y(20 + bob - 3.5 * lift))
        toe_u   = (X(-17), Y(24 + bob - 3.5 * lift))

        # Рыжее бедро (от таза вперёд-вверх к колену)
        pygame.draw.line(surf, OUTLINE, hip_u, knee_u, max(1, int(13.0 * k)))
        pygame.draw.line(surf, ORANGE,  hip_u, knee_u, max(1, int(11.0 * k)))
        _cir(surf, OUTLINE, knee_u[0], knee_u[1], 6.4 * k)
        _cir(surf, ORANGE,  knee_u[0], knee_u[1], 5.4 * k)

        # Тёмная голень и свисающая лапка (от колена вниз-назад)
        pygame.draw.line(surf, OUTLINE, knee_u, ankle_u, max(1, int(10.2 * k)))
        pygame.draw.line(surf, OUTLINE, ankle_u, toe_u, max(1, int(9.2 * k)))
        pygame.draw.line(surf, DARK,    knee_u, ankle_u, max(1, int(8.4 * k)))
        _cir(surf, DARK, ankle_u[0], ankle_u[1], 4.2 * k)
        pygame.draw.line(surf, DARK,    ankle_u, toe_u, max(1, int(7.6 * k)))
        _draw_fox_paw(surf, toe_u[0], toe_u[1], k, is_far=False)
    else:
        _limb(surf, OUTLINE, X(-24 - sw), Y(12 + bob), X(-27 - sw), Y(38), 11.4 * k)
        _limb(surf, ORANGE,  X(-24 - sw), Y(12 + bob), X(-26 - sw), Y(27 + bob), 10.2 * k)
        _limb(surf, DARK,    X(-26 - sw), Y(27 + bob), X(-27 - sw), Y(38), 7.6 * k)
        _draw_fox_paw(surf, X(-27 - sw), Y(39), k, is_far=False)

    # Волна-бугорок от проглоченной пищи, спускающаяся сверху шеи (p=0) через горло (p=0.45) к груди (p=1.0)
    w_neck = (5.6 * swallow_bolus * math.sin(min(1.0, swallow_wave_prog / 0.65) * math.pi)) if 0.0 <= swallow_wave_prog <= 0.68 else 0.0
    w_chest = (6.2 * swallow_bolus * math.sin(((swallow_wave_prog - 0.32) / 0.68) * math.pi)) if swallow_wave_prog >= 0.32 else 0.0

    neck_pts = [
        (X(14 - w_neck * 0.45), Y(-21 + bob)),
        (X(26 - w_neck * 0.35 + head_shift_x * 0.5), Y(-32 + bob + head_shift_y * 0.5)),
        (X(42 + w_neck * 0.55 + head_shift_x * 0.5), Y(-26 + bob + head_shift_y * 0.5)),
        (X(41 + w_neck * 0.85), Y(-11 + bob)),
    ]
    _pol(surf, ORANGE, neck_pts)
    _pol(surf, CREAM, [
        (X(28), Y(-24 + bob)),
        (X(42 + w_neck * 0.55 + head_shift_x * 0.5), Y(-26 + bob + head_shift_y * 0.5)),
        (X(41 + w_neck * 0.85), Y(-11 + bob)),
        (X(26), Y(-13 + bob)),
    ])
    pygame.draw.line(surf, OUTLINE, (int(X(14 - w_neck * 0.45)), int(Y(-21 + bob))), (int(X(26 - w_neck * 0.35 + head_shift_x * 0.5)), int(Y(-32 + bob + head_shift_y * 0.5))), max(1, int(2.6 * k)))
    pygame.draw.line(surf, OUTLINE, (int(X(42 + w_neck * 0.55 + head_shift_x * 0.5)), int(Y(-26 + bob + head_shift_y * 0.5))), (int(X(41 + w_neck * 0.85)), int(Y(-14 + bob))), max(1, int(2.6 * k)))

    # Выпуклость глотка на передней линии горла и груди
    if swallow_wave_prog >= 0.0:
        bulge_y = -24.0 + swallow_wave_prog * 36.0 + bob
        bulge_x = 41.5 + math.sin(swallow_wave_prog * math.pi) * (5.8 * swallow_bolus)
        bulge_r = (6.8 - 1.5 * swallow_wave_prog) * swallow_bolus
        _ell(surf, OUTLINE, X(bulge_x + 0.8), Y(bulge_y), (bulge_r + 1.2) * k, (bulge_r * 1.25 + 1.2) * k)
        _ell(surf, CREAM,   X(bulge_x),       Y(bulge_y), bulge_r * k, bulge_r * 1.25 * k)
        _ell(ov, CREAM_D + (120,), X(bulge_x + 1.5), Y(bulge_y + 2.0), (bulge_r * 0.65) * k, (bulge_r * 0.8) * k)

    # Белая манишка по референсу: с волной по груди при прохождении комка и дыханием
    br_chest = w_chest + b_chest * 0.65
    bib_pts = [
        (X(26), Y(-14 + bob)),
        (X(41 + w_neck * 0.7), Y(-12 + bob)),
        (X(46 + br_chest * 0.95), Y(1 + bob)),
        (X(42 + br_chest * 0.65), Y(14 + bob + b_chest * 0.3)),
        (X(31), Y(21 + bob + b_chest * 0.3)),
        (X(25), Y(8 + bob)),
    ]
    _pol(surf, CREAM, bib_pts)
    _ell(ov, CREAM_D + (115,), X(36 + br_chest * 0.4), Y(9 + bob), 9.0 * k, 8.5 * k)
    for tx, ty in ((42 + w_neck * 0.5, -7), (45 + br_chest * 0.95, 0), (44 + br_chest * 0.65, 7), (39 + br_chest * 0.25, 14)):
        _fur_tuft(surf, CREAM, X(tx), Y(ty + bob), 0.32, 6.2 * k, 5.2 * k)

    hx_cur = 38.0 + head_shift_x
    hy_cur = -30.0 + bob + head_shift_y
    _draw_fox_head(surf, ov, X, Y, k, hx=hx_cur, hy=hy_cur,
                   mouth=chew_mouth, strain=(strain > 0 or drinking), blink=blink)

    # Ягода соответствующего цвета (брусника, черника, облепиха) в пасти при срывании и жевании
    if berry_in_mouth_vis > 0.05 and chew_mouth > 0.14:
        b_cols = ((210, 44, 52), (58, 76, 168), (235, 142, 34))
        b_col = b_cols[int(eat_berry_type) % 3]
        bx_m = hx_cur + 17.8 - 2.2 * (1.0 - berry_in_mouth_vis)
        by_m = hy_cur + 5.6 + chew_mouth * 2.4
        r_b = 2.4 * k * (0.65 + 0.35 * berry_in_mouth_vis)
        _cir(surf, OUTLINE, X(bx_m), Y(by_m), r_b + 0.8 * k)
        _cir(surf, b_col, X(bx_m), Y(by_m), r_b)
        _cir(surf, (255, 235, 225), X(bx_m - 0.7), Y(by_m - 0.7), max(0.6 * k, r_b * 0.32))

    # Набитые щёки и лёгкие брызги чавканья во время жевания
    if cheek_puff > 0.1:
        _ell(surf, CREAM_D, X(hx_cur + 5.0), Y(hy_cur + 8.5), (6.5 + cheek_puff * 0.85) * k, (4.8 + cheek_puff * 0.65) * k)
        _ell(surf, CREAM,   X(hx_cur + 4.5), Y(hy_cur + 7.8), (6.0 + cheek_puff * 0.85) * k, (4.4 + cheek_puff * 0.65) * k)
    if chomp_fx > 0.5:
        for dx_c, dy_c in ((23.5, 3.0), (25.0, 7.5)):
            _cir(ov, (235, 248, 255, 185), X(hx_cur + dx_c), Y(hy_cur + dy_c), 1.4 * k)

    surf.blit(ov, (0, 0))
    return surf

def draw_fox(sx, sy, s, facing=-1, mouth=0.0, squat=0.0, strain=0.0,
             is_moving=False, peeing=False, drinking=False, eat_berry_t=-1.0, eat_berry_type=0, eat_prey_t=-1.0, eat_bolus=1.0, anim_state=None, urine_conc=0.45, chill=0.0):
    moving = bool(is_moving)
    if anim_state is None:
        if squat >= 0.15 or strain >= 0.15:
            anim_state = 'pooped_sit'
        elif moving:
            anim_state = 'walk'
        else:
            anim_state = 'idle'
    if anim_state not in ('idle', 'walk', 'sit_idle', 'pooped_sit', 'sleep_idle'):
        anim_state = 'idle'
    if anim_state in ('sit_idle', 'pooped_sit', 'sleep_idle') or peeing or drinking or eat_berry_t >= 0.0 or eat_prey_t >= 0.0:
        mouth = 0.0

    t_now = pygame.time.get_ticks() / 1000.0
    hold_b = math.sin(((eat_berry_t - 0.92) / 0.73) * math.pi) if 0.92 <= eat_berry_t < 1.65 else 0.0
    hold_p = math.sin(((eat_prey_t - 1.38) / 1.27) * math.pi) if 1.38 <= eat_prey_t < 2.65 else 0.0
    breath_hold = min(1.0, max(hold_b, hold_p) * 1.45)
    breath_raw, exhale_prog = _get_fox_breath(
        t_now,
        is_sleep=(anim_state == 'sleep_idle'),
        is_moving=moving,
        breath_hold=breath_hold
    )
    bq = round(breath_raw, 1)

    tick_div = 90 if (anim_state == 'walk' or peeing or drinking) else 320
    phase = (pygame.time.get_ticks() // tick_div) % 8
    mq, sq_ = round(mouth * 4) / 4, round(squat * 4) / 4
    cq = round(max(0.0, min(1.0, urine_conc)), 1) if peeing else 0.45
    ebt_q = round(eat_berry_t, 2) if eat_berry_t >= 0.0 else -1.0
    ebtp_q = (int(eat_berry_type) % 3) if eat_berry_t >= 0.0 else 0
    ep_q = round(eat_prey_t, 2) if eat_prey_t >= 0.0 else -1.0
    eb_q = round(eat_bolus, 1) if eat_prey_t >= 0.0 else 1.0
    key = (round(s, 2), facing, mq, sq_, bool(strain), anim_state, phase, bool(peeing), bool(drinking), ebt_q, ebtp_q, ep_q, eb_q, cq, bq)
    surf = _fox_cache.get(key)
    if surf is None:
        raw = _render_fox(s, mq, sq_, strain, moving, phase, peeing, drinking, ebt_q, ebtp_q, ep_q, eb_q, anim_state, cq, bq)
        w, h = raw.get_size()
        surf = pygame.transform.smoothscale(raw, (max(1, w // _SS), max(1, h // _SS)))
        if facing == -1:
            surf = pygame.transform.flip(surf, True, False)
        if len(_fox_cache) > 500:
            _fox_cache.clear()
        _fox_cache[key] = surf
    ax = 112 * s if facing != -1 else 104 * s
    screen.blit(surf, (int(sx - ax), int(sy - 88 * s)))

def draw_fox_breath_steam(sx, sy, s, facing=-1, anim_state='idle', chill=0.0, drinking=False, breath_hold=0.0):
    """Рисует облачко пара изо рта/носа лисы на выдохе (вызывается поверх ночного фильтра)."""
    if chill <= 0.48 or breath_hold >= 0.35:
        return
    t_now = pygame.time.get_ticks() / 1000.0
    _, exhale_prog = _get_fox_breath(
        t_now,
        is_sleep=(anim_state == 'sleep_idle'),
        is_moving=(anim_state == 'walk'),
        breath_hold=breath_hold
    )
    if not (0.0 <= exhale_prog < 1.0):
        return

    cold_strength = (chill - 0.48) / 0.52
    if drinking:
        nx_off, ny_off = 72.0 * s, 19.0 * s
    elif anim_state == 'sleep_idle':
        nx_off, ny_off = 40.0 * s, 21.0 * s
    elif anim_state == 'sit_idle':
        nx_off, ny_off = 34.0 * s, -36.0 * s
    elif anim_state == 'pooped_sit':
        nx_off, ny_off = 56.0 * s, -26.0 * s
    else:
        nx_off, ny_off = 60.0 * s, -26.0 * s

    puff_surf = pygame.Surface((68, 44), pygame.SRCALPHA)
    for k_p in range(3):
        local_t = (exhale_prog - k_p * 0.11) / 0.78
        if local_t <= 0.0 or local_t >= 1.0:
            continue
        ease_out = 1.0 - (1.0 - local_t) ** 1.6
        dx_p = facing * (2.0 + ease_out * (24.0 + k_p * 3.8))
        dy_p = -ease_out * (6.5 + k_p * 2.2) + math.sin(t_now * 3.5 + k_p) * 1.2
        rad_p = max(2, int((2.2 + ease_out * (4.8 + k_p * 0.75)) * s))
        fade_env = math.sin(min(1.0, local_t * 3.2) * (math.pi * 0.5)) * ((1.0 - local_t) ** 1.3)
        alpha_p = int(max(0, min(145, fade_env * 130 * cold_strength)))
        if alpha_p > 3:
            pygame.draw.circle(puff_surf, (238, 245, 255, alpha_p),
                               (int(34 + dx_p), int(27 + dy_p)), rad_p)
    screen.blit(puff_surf, (int(sx + facing * nx_off - 34), int(sy + ny_off - 27)))

# ---------------------------- КРОЛИК ----------------------------------
def _render_rabbit(sc, hop, phase, blink, tint, digest=0.0, stand_up=False):
    # 6 окрасов: 0 = агути, 1 = пятнистый, 2 = белый, 3 = песочно-рыжий, 4 = дымчато-серый, 5 = шоколадно-бурый
    variant = tint % 6
    PALETTES = [
        ((164, 134, 102), (118, 92, 68),   (204, 178, 146), (236, 226, 212)),  # 0: дикий буро-рыжий агути
        ((244, 242, 238), (198, 192, 186), (255, 255, 255), (250, 248, 244)),  # 1: белый с бурыми пятнами
        ((246, 244, 240), (206, 198, 190), (255, 255, 255), (252, 250, 248)),  # 2: белоснежный
        ((206, 152, 98),  (162, 112, 66),  (236, 192, 144), (246, 234, 216)),  # 3: песочно-рыжий
        ((148, 152, 158), (106, 110, 118), (188, 192, 198), (228, 230, 234)),  # 4: дымчато-серый
        ((104, 78, 62),   (72, 52, 40),    (142, 112, 92),  (214, 198, 182)),  # 5: тёмно-бурый
    ]
    raw_b, raw_d, raw_l, raw_belly = PALETTES[variant]

    d = max(0.0, min(1.0, digest))
    target_fur = (196, 74, 78)
    def _mix(c, tgt):
        return tuple(int(c[i] + (tgt[i] - c[i]) * d) for i in range(3))

    FUR      = _mix(raw_b, target_fur)
    FUR_D    = _mix(raw_d, (152, 50, 54))
    FUR_L    = _mix(raw_l, (228, 118, 120))
    BELLY    = _mix(raw_belly, (220, 110, 112))
    SPOT_COL = _mix((126, 102, 82), (168, 58, 62))
    EAR_TIP  = _mix((68, 52, 44), (130, 42, 46))
    EAR_IN   = (228, 166, 174)
    EAR_IN_D = (194, 132, 142)
    EYE_COL  = (34, 24, 22) if d < 0.6 else (130, 95, 95)
    NOSE_COL = (206, 132, 140) if variant in (1, 2) else (154, 108, 98)

    k = sc * _SS
    ox, oy = 32 * k, 46 * k
    surf = _surf(66 * k, 66 * k)
    ov   = _surf(66 * k, 66 * k)
    def X(x): return ox + x * k
    def Y(y): return oy + y * k

    br = (0.0, -0.4, -0.8, -0.4)[phase] if hop == 0 else 0.0
    bob = br - 5.5 * hop
    twitch = (0.0, 0.4, 0.0, -0.4)[phase]
    has_dark_tip = variant in (0, 1, 3, 4)

    def draw_ear(bx, by, angle_deg, length, width, base_c, in_c, dark_tip=False):
        rad = math.radians(angle_deg)
        ca, sa = math.sin(rad), -math.cos(rad)
        tx, ty = bx + ca * length, by + sa * length
        mx, my = bx + ca * (length * 0.56), by + sa * (length * 0.56)
        px, py = -sa, ca
        pts_out = [
            (X(bx - px * width * 0.36), Y(by - py * width * 0.36)),
            (X(mx - px * width * 0.58), Y(my - py * width * 0.58)),
            (X(tx), Y(ty)),
            (X(mx + px * width * 0.58), Y(my + py * width * 0.58)),
            (X(bx + px * width * 0.36), Y(by + py * width * 0.36)),
        ]
        _pol(surf, OUTLINE, pts_out)
        _limb(surf, base_c, X(bx), Y(by), X(tx - ca * 1.4), Y(ty - sa * 1.4), width * 0.86 * k)
        if dark_tip:
            _cir(surf, EAR_TIP, X(tx - ca * 2.2), Y(ty - sa * 2.2), width * 0.38 * k)
        _limb(surf, in_c, X(bx + ca * 2.4), Y(by + sa * 2.4), X(tx - ca * 3.2), Y(ty - sa * 3.2), width * 0.42 * k)

    # ==================== ПОЗА «СТОЛБИКОМ» (ОСМАТРИВАЕТСЯ) ====================
    if stand_up and hop == 0 and d == 0:
        _ell(ov, (26, 48, 24, 82), X(-2), Y(13.5), 11.5 * k, 3.6 * k)
        ear_sway = (0, 2, 0, -2)[phase]
        draw_ear(3.5, -24 + br, -14 + ear_sway, 15.5, 5.2, SPOT_COL if variant == 1 else FUR_D, EAR_IN_D, dark_tip=has_dark_tip)

        # Пушистый хвостик
        _cir(surf, OUTLINE, X(-12.5), Y(7.5), 5.2 * k)
        _cir(surf, BELLY,   X(-12.5), Y(7.5), 4.2 * k)

        # Вертикальный вытянутый корпус
        _ell(surf, OUTLINE, X(-2.0), Y(-4.5 + br * 0.5), 10.6 * k, 15.8 * k)
        _ell(surf, FUR,     X(-2.0), Y(-4.5 + br * 0.5), 9.5 * k, 14.6 * k)
        if variant == 1:
            _ell(surf, SPOT_COL, X(-5.5), Y(-5.0 + br * 0.5), 4.5 * k, 6.2 * k)
        _ell(surf, BELLY,   X(2.5),  Y(-4.0 + br * 0.5), 5.8 * k, 12.2 * k)
        _ell(ov, FUR_L + (90,), X(-5.0), Y(-7.0 + br * 0.5), 4.5 * k, 9.0 * k)

        # Бедро и длинная опорная стопа
        _ell(surf, OUTLINE, X(-4.5), Y(5.0), 7.6 * k, 6.8 * k)
        _ell(surf, FUR,     X(-4.5), Y(5.0), 6.5 * k, 5.7 * k)
        _ell(surf, OUTLINE, X(-0.5), Y(11.8), 7.4 * k, 2.5 * k)
        _ell(surf, BELLY,   X(-0.5), Y(11.8), 6.2 * k, 1.7 * k)

        # Поджатые передние лапки у груди (как на 3-м фото)
        _limb(surf, OUTLINE, X(3.0), Y(-8.0 + br), X(8.5), Y(-3.5 + br), 4.2 * k)
        _limb(surf, FUR,     X(3.0), Y(-8.0 + br), X(8.5), Y(-3.5 + br), 2.8 * k)
        _ell(surf, OUTLINE, X(9.2), Y(-2.8 + br), 2.8 * k, 2.2 * k)
        _ell(surf, BELLY,   X(9.2), Y(-2.8 + br), 2.0 * k, 1.5 * k)

        draw_ear(1.5, -24 + br, -26 - ear_sway, 16.2, 5.6, SPOT_COL if variant == 1 else FUR, EAR_IN, dark_tip=has_dark_tip)

        hx, hy = 4.5, -19.5 + br
        _ell(surf, OUTLINE, X(hx), Y(hy), 8.5 * k, 7.8 * k)
        _ell(surf, FUR,     X(hx), Y(hy), 7.5 * k, 6.8 * k)
        _ell(surf, OUTLINE, X(hx + 5.0), Y(hy + 1.2), 5.0 * k, 4.2 * k)
        _ell(surf, FUR,     X(hx + 5.0), Y(hy + 1.2), 4.1 * k, 3.4 * k)
        _ell(surf, BELLY,   X(hx + 4.2), Y(hy + 2.5), 4.2 * k, 2.3 * k)
        _ell(surf, NOSE_COL, X(hx + 9.0), Y(hy + 0.4 + twitch * 0.6), 1.6 * k, 1.3 * k)

        if blink:
            pygame.draw.arc(surf, OUTLINE, (int(X(hx + 0.2)), int(Y(hy - 2.6)), int(4.6 * k), int(3.0 * k)), 3.3, 6.1, max(1, int(1.2 * k)))
        else:
            if variant in (0, 3, 5):
                _ell(surf, BELLY, X(hx + 2.2), Y(hy - 1.5), 3.0 * k, 3.3 * k)
            _ell(surf, OUTLINE, X(hx + 2.2), Y(hy - 1.5), 2.3 * k, 2.6 * k)
            _ell(surf, EYE_COL, X(hx + 2.2), Y(hy - 1.5), 1.8 * k, 2.1 * k)
            _cir(surf, (255, 255, 255), X(hx + 1.6), Y(hy - 2.3), 0.75 * k)

        for wy, wy2 in ((-0.2, -1.2), (1.2, 1.3), (2.5, 3.5)):
            pygame.draw.line(ov, (255, 255, 255, 115),
                             (int(X(hx + 7.5)), int(Y(hy + wy + twitch * 0.5))),
                             (int(X(hx + 14.5)), int(Y(hy + wy2 + twitch * 0.5))), max(1, int(0.6 * k)))
        surf.blit(ov, (0, 0))
        return surf

    # ==================== ОБЫЧНАЯ СТОЙКА И ПРЫЖОК ====================
    _ell(ov, (26, 48, 24, max(0, int(82 - 52 * hop))), X(0), Y(13.5), (14.5 - 3.5 * hop) * k, (3.8 - 1.0 * hop) * k)

    draw_ear(8.5, -13.5 + bob, -26 - 16 * hop, 15.5, 5.4,
             SPOT_COL if variant == 1 else FUR_D, EAR_IN_D, dark_tip=has_dark_tip)

    f_stretch = hop * 5.0
    _limb(surf, OUTLINE, X(7), Y(4.5 + bob), X(10.5 + f_stretch), Y(11.5 - 2.5 * hop), 4.0 * k)
    _limb(surf, FUR_D,   X(7), Y(4.5 + bob), X(10.5 + f_stretch), Y(11.5 - 2.5 * hop), 2.6 * k)
    _ell(surf, OUTLINE, X(11.5 + f_stretch), Y(12 - 2.5 * hop), 3.0 * k, 1.8 * k)
    _ell(surf, FUR_D,   X(11.5 + f_stretch), Y(12 - 2.5 * hop), 2.1 * k, 1.2 * k)

    _cir(surf, OUTLINE, X(-17.0), Y(-1.0 + bob * 0.6), 5.6 * k)
    _cir(surf, BELLY,   X(-17.0), Y(-1.0 + bob * 0.6), 4.6 * k)
    _cir(surf, FUR_L,   X(-18.0), Y(-2.4 + bob * 0.6), 2.6 * k)

    body_pts = [
        (X(-15.5), Y(2.0 + bob)),
        (X(-13.5), Y(-7.5 + bob)),
        (X(-3.0),  Y(-10.5 + bob)),
        (X(8.0),   Y(-7.5 + bob)),
        (X(12.5),  Y(1.0 + bob)),
        (X(7.5),   Y(8.8 + bob)),
        (X(-7.5),  Y(8.8 + bob)),
    ]
    _pol(surf, OUTLINE, body_pts)
    _ell(surf, OUTLINE, X(-2.5), Y(-0.5 + bob), 15.0 * k, 10.2 * k)
    _ell(surf, FUR,     X(-2.5), Y(-0.5 + bob), 13.8 * k, 9.0 * k)

    if variant == 1:
        _ell(surf, SPOT_COL, X(-4.5), Y(-3.8 + bob), 6.2 * k, 4.4 * k)
        _ell(surf, SPOT_COL, X(-11.0), Y(-1.0 + bob), 4.2 * k, 4.8 * k)

    _ell(surf, BELLY, X(6.5), Y(2.8 + bob), 6.8 * k, 5.6 * k)
    _ell(ov, FUR_L + (95,), X(-3.5), Y(-5.6 + bob), 10.2 * k, 3.8 * k)

    for tx, ty, ang_t in ((-9, -8.5, -0.5), (-2, -9.8, -0.3), (11.5, 2.0, 0.2)):
        _fur_tuft(surf, FUR, X(tx), Y(ty + bob), ang_t, 3.4 * k, 3.2 * k)

    hip_x, hip_y = -8.0, 1.5 + bob
    _ell(surf, OUTLINE, X(hip_x), Y(hip_y), 8.2 * k, 7.2 * k)
    _ell(surf, FUR,     X(hip_x), Y(hip_y), 7.0 * k, 6.0 * k)
    if variant == 1:
        _ell(surf, SPOT_COL, X(hip_x - 1.0), Y(hip_y - 1.5), 4.5 * k, 3.8 * k)
    _ell(ov, FUR_L + (80,), X(hip_x - 1.5), Y(hip_y - 2.2), 4.2 * k, 2.6 * k)

    foot_x = -5.0 - hop * 6.5
    foot_y = 11.5 - hop * 2.0
    _limb(surf, OUTLINE, X(hip_x - 2.5), Y(hip_y + 3.8), X(foot_x - 3.5), Y(foot_y), 4.2 * k)
    _limb(surf, FUR_D,   X(hip_x - 2.5), Y(hip_y + 3.8), X(foot_x - 3.5), Y(foot_y), 2.8 * k)

    _ell(surf, OUTLINE, X(foot_x + 1.8), Y(foot_y + 0.5), 7.2 * k, 2.6 * k)
    _ell(surf, BELLY,   X(foot_x + 1.8), Y(foot_y + 0.5), 6.0 * k, 1.8 * k)
    pygame.draw.line(surf, FUR_D, (int(X(foot_x + 3.8)), int(Y(foot_y - 0.5))), (int(X(foot_x + 6.5)), int(Y(foot_y + 0.5))), max(1, int(0.8 * k)))

    f_x = 8.0 + hop * 4.5
    f_y = 11.5 - hop * 3.5
    _limb(surf, OUTLINE, X(5.5), Y(3.8 + bob), X(f_x), Y(f_y), 4.4 * k)
    _limb(surf, FUR,     X(5.5), Y(3.8 + bob), X(f_x), Y(f_y), 3.0 * k)
    _ell(surf, OUTLINE, X(f_x + 1.3), Y(f_y + 0.5), 3.2 * k, 1.9 * k)
    _ell(surf, BELLY,   X(f_x + 1.3), Y(f_y + 0.5), 2.3 * k, 1.2 * k)

    draw_ear(6.5, -13.5 + bob, -38 - 20 * hop + (2 if phase == 2 else 0), 16.5, 5.8,
             SPOT_COL if variant == 1 else FUR, EAR_IN, dark_tip=has_dark_tip)

    hx, hy = 11.5, -8.2 + bob
    _ell(surf, OUTLINE, X(hx), Y(hy), 8.8 * k, 8.0 * k)
    _ell(surf, FUR,     X(hx), Y(hy), 7.8 * k, 7.0 * k)
    _ell(surf, OUTLINE, X(hx + 5.2), Y(hy + 1.5), 5.2 * k, 4.4 * k)
    _ell(surf, FUR,     X(hx + 5.2), Y(hy + 1.5), 4.3 * k, 3.6 * k)
    if variant == 1:
        _ell(surf, SPOT_COL, X(hx + 2.5), Y(hy - 1.2), 4.2 * k, 3.4 * k)
    _ell(surf, BELLY,   X(hx + 4.4), Y(hy + 2.8), 4.4 * k, 2.5 * k)
    _ell(ov, FUR_L + (95,), X(hx - 1.5), Y(hy - 3.4), 4.8 * k, 2.4 * k)

    _ell(surf, NOSE_COL, X(hx + 9.4), Y(hy + 0.6 + twitch * 0.6), 1.6 * k, 1.3 * k)
    pygame.draw.line(surf, OUTLINE,
                     (int(X(hx + 5.8)), int(Y(hy + 3.2))),
                     (int(X(hx + 9.0)), int(Y(hy + 2.2 + twitch * 0.4))), max(1, int(0.9 * k)))

    if blink:
        pygame.draw.arc(surf, OUTLINE,
                        (int(X(hx + 0.2)), int(Y(hy - 2.6)), int(4.6 * k), int(3.0 * k)),
                        3.3, 6.1, max(1, int(1.2 * k)))
    else:
        if variant in (0, 3, 5) and d < 0.4:
            _ell(surf, BELLY, X(hx + 2.4), Y(hy - 1.5), 3.1 * k, 3.4 * k)
        _ell(surf, OUTLINE, X(hx + 2.4), Y(hy - 1.5), 2.4 * k, 2.7 * k)
        _ell(surf, EYE_COL, X(hx + 2.4), Y(hy - 1.5), 1.9 * k, 2.2 * k)
        if d <= 0.5:
            _cir(surf, (255, 255, 255), X(hx + 1.8), Y(hy - 2.3), 0.8 * k)

    for wy, wy2 in ((-0.2, -1.2), (1.2, 1.3), (2.5, 3.5)):
        pygame.draw.line(ov, (255, 255, 255, 115),
                         (int(X(hx + 7.8)), int(Y(hy + wy + twitch * 0.5))),
                         (int(X(hx + 15.0)), int(Y(hy + wy2 + twitch * 0.5))), max(1, int(0.6 * k)))

    surf.blit(ov, (0, 0))
    return surf

def draw_rabbit(x, y, facing=1, scale=1.0, hop=0.0, tint=0, digest=0.0, stand_up=False):
    hop = max(0.0, min(1.0, hop))
    dq = round(max(0.0, min(1.0, digest)), 1)
    st = bool(stand_up) and (hop == 0.0) and (dq == 0.0)
    ticks = pygame.time.get_ticks()
    phase = (ticks // 300) % 4 if hop == 0 else 0
    blink = (((ticks // 1400) + tint) % 5 == 0) and (dq <= 0.5)
    key = (round(scale, 2), facing, round(hop, 1), phase, blink, tint % 6, dq, st)
    surf = _rab_cache.get(key)
    if surf is None:
        raw = _render_rabbit(scale, hop, phase, blink, tint, dq, st)
        w, h = raw.get_size()
        surf = pygame.transform.smoothscale(raw, (w // _SS, h // _SS))
        if facing == -1:
            surf = pygame.transform.flip(surf, True, False)
        if len(_rab_cache) > 500:
            _rab_cache.clear()
        _rab_cache[key] = surf
    ax = 32 * scale if facing != -1 else 34 * scale
    screen.blit(surf, (int(x - ax), int(y - 46 * scale)))