import pygame
import math
import random
import config
from tract import *
from Fox_PeesAndPoops import (
    STOOL_PALETTES,
    mix_rgb as _mix_rgb,
    palette_from_rgb as _palette_from_rgb,
    get_two_tone_stool as _get_two_tone_stool,
    get_rectum_lump_colors as _get_rectum_lump_colors,
    get_bladder_urine_colors as _get_bladder_urine_colors,
    draw_urine_piles as _draw_urine_piles,
    draw_poop_shadows as _draw_poop_shadows,
    draw_poop_pile_entity as _draw_poop_pile_entity,
    draw_rectum_stool_column as _draw_rectum_stool_column,
    draw_poop_cutscene_pile as _draw_poop_cutscene_pile,
)

_state = {}

def bind_state(state_dict):
    global _state
    _state = state_dict

def _update_shake():
    fn = _state.get("update_shake")
    if fn:
        fn()
        globals()["SHAKE_OX"] = _state.get("SHAKE_OX", 0)
        globals()["SHAKE_OY"] = _state.get("SHAKE_OY", 0)

def _bound_state(fn):
    def wrapped(*args, **kwargs):
        globals().update(_state)
        # config.set_lang() replaces these font objects, so refresh every draw.
        globals()["F"] = config.F
        globals()["FS"] = config.FS
        globals()["FMID"] = config.FMID
        globals()["FBIG"] = config.FBIG
        result = fn(*args, **kwargs)
        # draw_intro intentionally transitions intro -> play and resets play time.
        for key in ("state", "t_play"):
            if key in globals():
                _state[key] = globals()[key]
        return result
    wrapped.__name__ = fn.__name__
    wrapped.__doc__ = fn.__doc__
    return wrapped

def w2s(x, y):
    return (int((x-cam.x)*zoom + W/2 + SHAKE_OX), int((y-cam.y)*zoom + H/2 + SHAKE_OY))

def wr(r): return max(1, int(r*zoom))

def draw_player_blob(sx, sy, r, squash_x=1.0, squash_y=1.0, look_dir=1):
    """Объёмный выразительный персонаж-игрок с тенью, бликами и живыми глазами."""
    rx = max(3, int(r * squash_x))
    ry = max(3, int(r * squash_y))
    sx, sy = int(sx), int(sy)

    # 1. Контур и глубокая основа
    pygame.draw.ellipse(screen, (22, 44, 108), (sx - rx - 3, sy - ry - 3, (rx + 3) * 2, (ry + 3) * 2))
    pygame.draw.ellipse(screen, (52, 112, 228), (sx - rx, sy - ry, rx * 2, ry * 2))

    # 2. Мягкий внутренний объём и нижний рефлекс
    if rx > 5 and ry > 5:
        pygame.draw.ellipse(screen, (82, 148, 252),
                            (sx - int(rx * 0.85), sy - int(ry * 0.88), int(rx * 1.7), int(ry * 1.55)))
        pygame.draw.ellipse(screen, (125, 185, 255),
                            (sx - int(rx * 0.55), sy + int(ry * 0.35), int(rx * 1.1), int(ry * 0.45)))

    # 3. Влажный блик сверху
    if rx > 4:
        pygame.draw.ellipse(screen, (220, 242, 255),
                            (sx - int(rx * 0.55), sy - int(ry * 0.72), max(3, int(rx * 0.75)), max(2, int(ry * 0.36))))

    # 4. Выразительные глаза (слегка смещены в сторону взгляда)
    if rx >= 6:
        gx = int(look_dir * max(1, rx * 0.14))
        eye_off_x = max(3, int(rx * 0.34))
        eye_y = sy - max(1, int(ry * 0.14))
        er = max(2, int(r * 0.25))
        for side in (-1, 1):
            ex = sx + gx + side * eye_off_x
            pygame.draw.circle(screen, (255, 255, 255), (ex, eye_y), er)
            pygame.draw.circle(screen, (20, 32, 68), (ex + int(look_dir * max(1, er * 0.3)), eye_y), max(1, int(er * 0.52)))
            if er >= 3:
                pygame.draw.circle(screen, (255, 255, 255), (ex - 1, eye_y - 1), 1)

def draw_urinary_system(is_front=False):
    conc = max(0.0, min(1.0, globals().get("urine_conc", 0.45))) if state == 'feed' else 0.45
    urine, urine_top, u_flow = _get_bladder_urine_colors(conc, is_front=is_front)
    if is_front:
        k_col, k_medulla, k_pelvis, k_cap = (168, 48, 58), (198, 78, 86), (236, 198, 152), (235, 185, 82)
        u_out, u_tube, u_hi = (68, 28, 28), (214, 156, 134), (242, 198, 178)
        b_wall, b_wall_d, b_hi = (228, 146, 148), (172, 92, 98), (248, 188, 190)
        out_c = (48, 14, 20)
    else:
        k_col, k_medulla, k_pelvis, k_cap = (98, 34, 44), (118, 48, 56), (142, 118, 92), (138, 112, 48)
        u_out, u_tube, u_hi = (42, 18, 20), (124, 92, 82), (148, 116, 104)
        b_wall, b_wall_d, b_hi = (138, 90, 92), (98, 58, 62), (162, 114, 116)
        out_c = (32, 10, 14)

    fill = max(0.0, min(1.0, bladder_fill))
    bxf = BLADDER_EMPTY[0] + (BLADDER_FULL[0] - BLADDER_EMPTY[0]) * fill
    byf = BLADDER_EMPTY[1] + (BLADDER_FULL[1] - BLADDER_EMPTY[1]) * fill
    bx, by = w2s(bxf, byf)
    base_r = 22 + fill * 38
    b_w, b_h = wr(base_r * 1.14), wr(base_r * 1.44)
    flow_offset = pygame.time.get_ticks() / 220.0

    def bezier(p0, p1, p2, n=22):
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append((int((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0]),
                        int((1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1])))
        return pts

    def draw_duct(pts, width):
        pygame.draw.lines(screen, u_out, False, pts, width + max(2, wr(4)))
        pygame.draw.lines(screen, u_tube, False, pts, width)
        if width >= 4:
            pygame.draw.lines(screen, u_hi, False, pts, max(1, width // 3))
        for i in range(14):
            t = (i / 14 + flow_offset) % 1.0
            f = t * (len(pts) - 1)
            idx = int(f)
            if idx < len(pts) - 1:
                fr = f - idx
                cx = pts[idx][0] + (pts[idx+1][0] - pts[idx][0]) * fr
                cy = pts[idx][1] + (pts[idx+1][1] - pts[idx][1]) * fr
                pygame.draw.circle(screen, u_flow, (int(cx), int(cy)), max(1, wr(2.2)))

    # 1. Уретра плавно выходит из нижней шейки пузыря
    neck_y = by + int(b_h * 0.94)
    ur_pts = bezier((bx, neck_y), (bx, neck_y + wr(28)), w2s(555, 1695), 14)
    pygame.draw.lines(screen, u_out, False, ur_pts, max(5, wr(10)))
    pygame.draw.lines(screen, u_tube, False, ur_pts, max(3, wr(6)))
    pygame.draw.lines(screen, u_hi, False, ur_pts, max(1, wr(2)))

    # 2. Мочеточники идут по бокам снаружи от пузыря и впадают в его нижне-боковую стенку
    for (kx, ky), medial_dir, bladder_side in ((KIDNEY_L, 1, -1), (KIDNEY_R, -1, 1)):
        sx, sy = w2s(kx + 16 * medial_dir, ky + 4)
        ex, ey = w2s(bxf + bladder_side * base_r * 0.62, byf + base_r * 0.78)
        outer_x = w2s(bxf + bladder_side * (base_r * 1.32 + 14), 0)[0]
        bend_y = sy + (ey - sy) * 0.70
        p1 = (outer_x, sy + (bend_y - sy) * 0.35)
        p2 = (outer_x, bend_y)
        p3 = (outer_x, ey - wr(4))
        first = bezier((sx, sy), p1, p2, 14)
        second = bezier(p2, p3, (ex, ey), 14)
        draw_duct(first + second[1:], max(4, wr(6)))

    # 3. Бобовидные почки с почечной лоханкой, сосудами и надпочечниками
    def draw_kidney(kx_w, ky_w, flip):
        cx, cy = w2s(kx_w, ky_w)
        w_k, h_k = wr(48), wr(76)

        # Почечная вена (синяя) и артерия (красная) у ворот
        v1 = w2s(kx_w + 12 * flip, ky_w)
        v2 = w2s(kx_w + 38 * flip, ky_w + 4)
        pygame.draw.line(screen, (62, 88, 168) if is_front else (45, 60, 105),
                         (v1[0], v1[1] + wr(3)), (v2[0], v2[1] + wr(4)), max(2, wr(5)))
        pygame.draw.line(screen, (198, 54, 64) if is_front else (115, 38, 44),
                         (v1[0], v1[1] - wr(3)), (v2[0], v2[1] - wr(2)), max(2, wr(4)))

        # Надпочечник сверху
        cap_pts = [
            (cx - int(w_k * 0.34), cy - int(h_k * 0.45)),
            (cx, cy - int(h_k * 0.65)),
            (cx + int(w_k * 0.34), cy - int(h_k * 0.45)),
            (cx + int(w_k * 0.22), cy - int(h_k * 0.35)),
            (cx - int(w_k * 0.22), cy - int(h_k * 0.35)),
        ]
        pygame.draw.polygon(screen, out_c, cap_pts)
        pygame.draw.ellipse(screen, k_cap, (cx - int(w_k * 0.30), cy - int(h_k * 0.55), int(w_k * 0.60), wr(13)))

        # Корковый и мозговой слои почки
        pygame.draw.ellipse(screen, out_c, (cx - w_k//2 - 2, cy - h_k//2 - 2, w_k + 4, h_k + 4))
        pygame.draw.ellipse(screen, k_col, (cx - w_k//2, cy - h_k//2, w_k, h_k))
        pygame.draw.ellipse(screen, k_medulla, (cx - int(w_k * 0.34), cy - int(h_k * 0.36), int(w_k * 0.64), int(h_k * 0.72)))
        if is_front:
            pygame.draw.ellipse(screen, (224, 108, 118),
                                (cx - int(w_k*0.38) - flip*wr(4), cy - int(h_k*0.36), int(w_k*0.32), int(h_k*0.44)))

        # Вогнутые ворота почки + светлая почечная лоханка (renal pelvis, как на схеме №5)
        hx_k = cx + flip * wr(16)
        pygame.draw.circle(screen, out_c, (hx_k, cy + wr(2)), wr(13))
        pygame.draw.circle(screen, k_pelvis, (hx_k - flip * wr(2), cy + wr(2)), wr(10))

    draw_kidney(KIDNEY_L[0], KIDNEY_L[1], 1)
    draw_kidney(KIDNEY_R[0], KIDNEY_R[1], -1)

    # 4. Грушевидный мочевой пузырь (широкий купол сверху -> плавное сужение к шейке внизу)
    pear_pts = []
    n_pear = 36
    for i in range(n_pear):
        ang = (i / n_pear) * math.tau
        sa = math.sin(ang)  # -1 = верхний купол, +1 = нижняя шейка
        ca = math.cos(ang)
        # Сверху шире (1.06), книзу плавно сужается в шейку (0.42)
        taper = 1.04 - 0.34 * max(0.0, sa) ** 1.4 + 0.06 * max(0.0, -sa)
        px = bx + ca * b_w * taper
        py = by + sa * b_h
        pear_pts.append((int(px), int(py)))

    pear_out = []
    for i in range(n_pear):
        ang = (i / n_pear) * math.tau
        sa, ca = math.sin(ang), math.cos(ang)
        taper = 1.04 - 0.34 * max(0.0, sa) ** 1.4 + 0.06 * max(0.0, -sa)
        pear_out.append((int(bx + ca * (b_w * taper + wr(3))), int(by + sa * (b_h + wr(3)))))

    pygame.draw.polygon(screen, out_c, pear_out)
    pygame.draw.polygon(screen, b_wall, pear_pts)

    # Складки слизистой на стенке пузыря (постепенно разглаживаются по мере наполнения)
    if b_w > 10 and fill < 0.85:
        fold_alpha = 1.0 - (fill / 0.85)
        fold_col = tuple(int(b_wall[c] + (b_wall_d[c] - b_wall[c]) * (0.45 + 0.55 * fold_alpha)) for c in range(3))
        for s_off in (-0.42, 0.0, 0.42):
            f_pts = bezier(
                (bx + b_w * s_off * 0.85, by - b_h * 0.68),
                (bx + b_w * s_off * 1.05, by),
                (bx + b_w * s_off * 0.45, by + b_h * 0.72),
                10
            )
            pygame.draw.lines(screen, fold_col, False, f_pts, max(1, wr(2)))

    # 5. Моча внутри грушевидного контура пузыря
    if fill > 0.005:
        inner_rx = max(2, b_w - wr(4))
        inner_ry = max(2, b_h - wr(4))
        level_y = by + inner_ry * (1.0 - 2.0 * fill)
        norm_y = max(-1.0, min(1.0, (level_y - by) / inner_ry))
        taper_top = 1.04 - 0.34 * max(0.0, norm_y) ** 1.4 + 0.06 * max(0.0, -norm_y)
        half_top = inner_rx * taper_top * math.sqrt(max(0.0, 1.0 - norm_y * norm_y))

        right_edge, left_edge = [], []
        steps = max(14, int(inner_ry / 3))
        for j in range(steps + 1):
            yy = level_y + (by + inner_ry - level_y) * j / steps
            ny = max(-1.0, min(1.0, (yy - by) / inner_ry))
            tp = 1.04 - 0.34 * max(0.0, ny) ** 1.4 + 0.06 * max(0.0, -ny)
            half = inner_rx * tp * math.sqrt(max(0.0, 1.0 - ny * ny))
            right_edge.append((int(bx + half), int(yy)))
            left_edge.append((int(bx - half), int(yy)))

        liquid_poly = [(int(bx - half_top), int(level_y))] + right_edge + list(reversed(left_edge))
        if len(liquid_poly) >= 3:
            pygame.draw.polygon(screen, urine, liquid_poly)
            if half_top > 3:
                pygame.draw.line(screen, urine_top,
                                 (int(bx - half_top + 2), int(level_y + 1)),
                                 (int(bx + half_top - 2), int(level_y + 1)), max(1, wr(2)))

    # Внутренний контур стенки и глянцевый блик на куполе пузыря
    pygame.draw.polygon(screen, b_wall_d, pear_pts, max(1, wr(3)))
    if b_w > 8:
        hl_col = b_hi if is_front else (165, 165, 145)
        pygame.draw.ellipse(screen, hl_col,
                            (bx - int(b_w * 0.52), by - int(b_h * 0.72), max(3, b_w // 3), max(2, b_h // 6)))

    if is_front or fill > 0.1:
        txt = FS.render(tr("ui_bladder", val=int(fill*100)), True,
                        (255, 255, 200) if is_front else (150, 150, 100))
        screen.blit(txt, (bx - txt.get_width()//2, by - b_h - 26))

def draw_mesentery():
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    rx, ry = w2s(*MES_ROOT)

    loop_pts = []
    for i in range(7, 20):
        a, b = SEGS[i]
        for step in range(5):
            t = step / 5.0
            wx = a[0] + (b[0] - a[0]) * t
            wy = a[1] + (b[1] - a[1]) * t
            wx = wx + (MES_ROOT[0] - wx) * 0.14
            wy = wy + (MES_ROOT[1] - wy) * 0.14
            loop_pts.append(w2s(wx, wy))

    if len(loop_pts) >= 3:
        loop_pts.sort(key=lambda pt: math.atan2(pt[1] - ry, pt[0] - rx))
        pygame.draw.polygon(surf, (195, 95, 105, 28), loop_pts)


    for i in range(7, 16):
        a, b = SEGS[i]
        mid_x = (a[0] + b[0]) * 0.5
        mid_y = (a[1] + b[1]) * 0.5
        mx, my = w2s(mid_x, mid_y)
        ctrl_x = (rx + mx) * 0.5 + (my - ry) * 0.08
        ctrl_y = (ry + my) * 0.5 - (mx - rx) * 0.08
        vessel_pts = []
        for k in range(11):
            t = k / 10.0
            vx = (1 - t) ** 2 * rx + 2 * (1 - t) * t * ctrl_x + t ** 2 * mx
            vy = (1 - t) ** 2 * ry + 2 * (1 - t) * t * ctrl_y + t ** 2 * my
            vessel_pts.append((int(vx), int(vy)))
        pygame.draw.lines(surf, (175, 65, 75, 95), False, vessel_pts, max(1, wr(2)))

    pygame.draw.circle(surf, (170, 65, 75, 110), (rx, ry), max(3, wr(7)))
    screen.blit(surf, (0, 0))
    # Сдвигаем подпись левее корня, чтобы не наезжала на мочеточник
    _organ_label(tr("organ_mesentery"), (MES_ROOT[0] - 12, MES_ROOT[1]), (230, 170, 175), align='right')

def _organ_label(text, pos, color=(235, 205, 190), align='left'):
    sz = max(10, min(64, int(22 * zoom)))
    font = organ_fonts.get(sz)
    if font is None:
        font = get_font(sz)
        organ_fonts[sz] = font
    x, y = w2s(*pos)
    surf = font.render(text, True, color)
    if align == 'right':
        x -= surf.get_width()
    elif align == 'center':
        x -= surf.get_width() // 2
    screen.blit(surf, (x, y - surf.get_height() // 2))

def draw_organs(layer='all'):
    """Анатомичные внутренние органы лисы."""
    from sprites import _get_fox_breath
    is_sleep = globals().get("fox_sleeping", False) if state == 'feed' else False
    keys_m = pygame.key.get_pressed()
    is_mov = (state == 'feed') and (
        keys_m[pygame.K_d] or keys_m[pygame.K_RIGHT] or keys_m[pygame.K_a] or keys_m[pygame.K_LEFT]
        or keys_m[pygame.K_s] or keys_m[pygame.K_DOWN] or keys_m[pygame.K_w] or keys_m[pygame.K_UP]
    )
    breath_hold = 0.0
    if state == 'feed':
        pa = globals().get("eating_prey_anim")
        ba = globals().get("eating_berry_anim")
        if pa is not None and 1.38 <= pa["t"] < 2.65:
            breath_hold = max(breath_hold, math.sin(((pa["t"] - 1.38) / 1.27) * math.pi) * 1.45)
        if ba is not None and 0.92 <= ba["t"] < 1.65:
            breath_hold = max(breath_hold, math.sin(((ba["t"] - 0.92) / 0.73) * math.pi) * 1.45)
        for r in globals().get("feed_rabbits", []):
            if r.state == 'mouth' and CUM[1] <= r.s <= S_CARD + 15.0:
                span = max(1.0, (S_CARD + 15.0) - CUM[1])
                u_s = (r.s - CUM[1]) / span
                breath_hold = max(breath_hold, math.sin(u_s * math.pi) * 1.45)
    elif state == 'play' and t_play >= TONGUE_T and not globals().get("swallowed", False):
        breath_hold = min(1.0, (t_play - TONGUE_T) * 2.5)

    t_resp = pygame.time.get_ticks() / 1000.0
    breath, _ = _get_fox_breath(t_resp, is_sleep=is_sleep, is_moving=is_mov, breath_hold=breath_hold)

    hb_phase = (t_play * 1.45) % 1.0
    beat = math.exp(-((hb_phase - 0.15) ** 2) / 0.004) + 0.6 * math.exp(-((hb_phase - 0.34) ** 2) / 0.004)
    out_c = (48, 14, 20)

    if layer in ('all', 'thoracic'):
        tr_shift = 2.5 * breath  # лёгкое смещение трахеи вниз при вдохе

        # 1. Гортань (щитовидный и перстневидный хрящи) + трахея с С-образными полукольцами
        thorax_x = 597
        lar_top = w2s(thorax_x, 232 + tr_shift)
        tr_bif  = w2s(thorax_x, 372 + tr_shift)

        # Основной ствол трахеи с объёмом и бликом
        pygame.draw.line(screen, out_c, lar_top, tr_bif, max(6, wr(17)))
        pygame.draw.line(screen, (206, 152, 136), lar_top, tr_bif, max(4, wr(12)))
        pygame.draw.line(screen, (238, 198, 180),
                         (lar_top[0] - wr(2), lar_top[1]), (tr_bif[0] - wr(2), tr_bif[1]), max(2, wr(5)))

        # Хрящевой каркас гортани вверху трахеи
        lx_g, ly_g = w2s(thorax_x, 246 + tr_shift)
        lar_poly = [
            (lx_g - wr(13), ly_g - wr(10)),
            (lx_g + wr(13), ly_g - wr(10)),
            (lx_g + wr(10), ly_g + wr(12)),
            (lx_g - wr(10), ly_g + wr(12)),
        ]
        pygame.draw.polygon(screen, out_c, lar_poly)
        pygame.draw.polygon(screen, (232, 186, 166), [
            (lx_g - wr(10), ly_g - wr(8)),
            (lx_g + wr(10), ly_g - wr(8)),
            (lx_g + wr(8),  ly_g + wr(10)),
            (lx_g - wr(8),  ly_g + wr(10)),
        ])
        pygame.draw.line(screen, (186, 128, 114), (lx_g, ly_g - wr(6)), (lx_g, ly_g + wr(8)), max(1, wr(2)))

        # Объёмные дугообразные хрящевые кольца трахеи
        for k in range(11):
            ry_c = 266 + k * 10 + tr_shift
            cx_r, cy_r = w2s(thorax_x, ry_c)
            rw_r = wr(6)
            pygame.draw.arc(screen, (164, 106, 98), (cx_r - rw_r, cy_r - wr(2), rw_r * 2, wr(5)), 3.2, 6.2, max(1, wr(2)))
            pygame.draw.arc(screen, (246, 214, 196), (cx_r - rw_r, cy_r - wr(3), rw_r * 2, wr(5)), 3.3, 6.1, max(1, wr(1)))

        # Главные бронхи с кольцами и килем бифуркации
        for flip in (-1, 1):
            b_end = w2s(thorax_x + flip * (52 + 2 * breath), 398 + tr_shift)
            pygame.draw.line(screen, out_c, tr_bif, b_end, max(5, wr(14)))
            pygame.draw.line(screen, (212, 158, 142), tr_bif, b_end, max(3, wr(9)))
            pygame.draw.line(screen, (240, 202, 184),
                             (tr_bif[0], tr_bif[1] - wr(1)), (b_end[0], b_end[1] - wr(1)), max(1, wr(3)))
            for br_i in (0.35, 0.70):
                rx_b = int(tr_bif[0] + (b_end[0] - tr_bif[0]) * br_i)
                ry_b = int(tr_bif[1] + (b_end[1] - tr_bif[1]) * br_i)
                pygame.draw.circle(screen, (168, 110, 102), (rx_b, ry_b), max(2, wr(4)), 1)

        # 2. Многодольчатые лёгкие с плавным расширением и наполненностью на вдохе
        for flip in (-1, 1):
            sc_l = 1.0 + 0.065 * breath
            lcx = thorax_x + flip * (86 + 5.5 * breath)
            lcy = 425 - 2.0 * breath
            air_boost = int(16 * breath)  # лёгкие чуть светлеют и розовеют при наполнении воздухом

            lobes_l = [
                (-16 * flip, -66, 26 * sc_l, 44 * sc_l, (196 + air_boost, 106 + air_boost // 2, 112 + air_boost // 2)),
                (6 * flip,   -10, 44 * sc_l, 46 * sc_l, (184 + air_boost, 94 + air_boost // 2,  102 + air_boost // 2)),
                (4 * flip,   52,  52 * sc_l, 52 * sc_l, (172 + air_boost, 82 + air_boost // 2,  92 + air_boost // 2)),
            ]
            for dx, dy, rx, ry, _ in lobes_l:
                px, py = w2s(lcx + dx - rx - 3, lcy + dy - ry - 3)
                pygame.draw.ellipse(screen, out_c, (px, py, wr((rx + 3) * 2), wr((ry + 3) * 2)))
            for dx, dy, rx, ry, col_l in lobes_l:
                px, py = w2s(lcx + dx - rx, lcy + dy - ry)
                pygame.draw.ellipse(screen, col_l, (px, py, wr(rx * 2), wr(ry * 2)))
                hx_l, hy_l = w2s(lcx + dx - rx * 0.45, lcy + dy - ry * 0.55)
                hi_col = (min(255, 222 + air_boost), min(255, 134 + air_boost), min(255, 140 + air_boost))
                pygame.draw.ellipse(screen, hi_col, (hx_l, hy_l, wr(rx * 0.75), wr(ry * 0.6)))

            # Междолевые щели
            pygame.draw.line(screen, (112, 42, 52),
                             w2s(lcx - flip * 24 * sc_l, lcy - 34 * sc_l),
                             w2s(lcx + flip * 32 * sc_l, lcy - 24 * sc_l), max(2, wr(3)))
            pygame.draw.line(screen, (112, 42, 52),
                             w2s(lcx - flip * 32 * sc_l, lcy + 18 * sc_l),
                             w2s(lcx + flip * 40 * sc_l, lcy + 26 * sc_l), max(2, wr(3)))

            # Бронхиальное дерево внутри лёгкого (расширяется вместе с долями на вдохе)
            root_b = w2s(lcx - flip * 34 * sc_l, lcy - 27 * sc_l)
            b_col = (min(255, 214 + air_boost), min(255, 152 + air_boost), min(255, 154 + air_boost))
            branches = [
                (w2s(lcx - flip * 16 * sc_l, lcy - 76 * sc_l), 3),
                (w2s(lcx + flip * 16 * sc_l, lcy - 10 * sc_l), 4),
                (w2s(lcx - flip * 6 * sc_l,  lcy + 16 * sc_l), 3),
                (w2s(lcx + flip * 18 * sc_l, lcy + 64 * sc_l), 4),
                (w2s(lcx - flip * 16 * sc_l, lcy + 70 * sc_l), 3),
            ]
            for end_pt, bw in branches:
                pygame.draw.line(screen, b_col, root_b, end_pt, max(1, wr(bw)))

        _organ_label(tr("organ_lungs"), (445, 425), align='right')

        # 3. Анатомическое сердце лисы (овоидная форма по референсам №4, №5, №6)
        hcx, hcy = HEART[0], HEART[1] + 2 * breath
        hs = 1.0 + 0.075 * beat

        # Крупные сосуды сверху: дуга аорты (с отводами вверх) и лёгочный ствол
        aorta_pts = [
            w2s(hcx - 8 * hs, hcy - 26 * hs),
            w2s(hcx - 12 * hs, hcy - 48 * hs),
            w2s(hcx + 6 * hs, hcy - 54 * hs),
            w2s(hcx + 22 * hs, hcy - 42 * hs),
        ]
        pygame.draw.lines(screen, out_c, False, aorta_pts, max(5, wr(13 * hs)))
        pygame.draw.lines(screen, (214, 72, 74), False, aorta_pts, max(3, wr(8 * hs)))
        # Две брахиоцефальные ветви вверх от дуги аорты
        for bx_a in (-4, 8):
            pygame.draw.line(screen, out_c, w2s(hcx + bx_a * hs, hcy - 50 * hs), w2s(hcx + (bx_a - 2) * hs, hcy - 64 * hs), max(3, wr(7 * hs)))
            pygame.draw.line(screen, (214, 72, 74), w2s(hcx + bx_a * hs, hcy - 50 * hs), w2s(hcx + (bx_a - 2) * hs, hcy - 64 * hs), max(2, wr(4 * hs)))

        # Лёгочная артерия (выходит спереди и уходит влево-вверх под дугу аорты)
        pulm_pts = [
            w2s(hcx + 4 * hs, hcy - 22 * hs),
            w2s(hcx - 4 * hs, hcy - 40 * hs),
            w2s(hcx - 24 * hs, hcy - 44 * hs),
        ]
        pygame.draw.lines(screen, out_c, False, pulm_pts, max(5, wr(11 * hs)))
        pygame.draw.lines(screen, (112, 128, 188), False, pulm_pts, max(3, wr(7 * hs)))

        # Ушки правого и левого предсердий (схема №5)
        for ax_o, ay_o, arx, ary in ((-26, -24, 15, 13), (24, -22, 14, 12)):
            px, py = w2s(hcx + (ax_o - arx - 2) * hs, hcy + (ay_o - ary - 2) * hs)
            pygame.draw.ellipse(screen, out_c, (px, py, wr((arx + 2) * 2 * hs), wr((ary + 2) * 2 * hs)))
            px2, py2 = w2s(hcx + (ax_o - arx) * hs, hcy + (ay_o - ary) * hs)
            pygame.draw.ellipse(screen, (148, 36, 48), (px2, py2, wr(arx * 2 * hs), wr(ary * 2 * hs)))

        # Округлённо-овоидный корпус желудочков (без острого угла, как на фото №4 и №6)
        v_pts = [
            w2s(hcx - 34 * hs, hcy - 16 * hs),
            w2s(hcx - 18 * hs, hcy - 30 * hs),
            w2s(hcx + 18 * hs, hcy - 28 * hs),
            w2s(hcx + 34 * hs, hcy - 10 * hs),
            w2s(hcx + 30 * hs, hcy + 18 * hs),
            w2s(hcx + 12 * hs, hcy + 40 * hs),
            w2s(hcx - 4 * hs,  hcy + 46 * hs),
            w2s(hcx - 20 * hs, hcy + 36 * hs),
            w2s(hcx - 33 * hs, hcy + 12 * hs),
        ]
        pygame.draw.polygon(screen, out_c, v_pts)
        # Основная мышечная масса + закруглённая верхушка
        bx_h, by_h = w2s(hcx - 32 * hs, hcy - 27 * hs)
        pygame.draw.ellipse(screen, (162, 38, 50), (bx_h, by_h, wr(64 * hs), wr(62 * hs)))
        tx_h, ty_h = w2s(hcx - 21 * hs, hcy + 8 * hs)
        pygame.draw.ellipse(screen, (162, 38, 50), (tx_h, ty_h, wr(40 * hs), wr(36 * hs)))

        # Тёмная тень правого желудочка и влажный блик левого желудочка (фото №6)
        sx_h, sy_h = w2s(hcx - 28 * hs, hcy - 18 * hs)
        pygame.draw.ellipse(screen, (132, 28, 40), (sx_h, sy_h, wr(26 * hs), wr(44 * hs)))
        hl_x, hl_y = w2s(hcx - 2 * hs, hcy - 14 * hs)
        pygame.draw.ellipse(screen, (208, 76, 86), (hl_x, hl_y, wr(22 * hs), wr(30 * hs)))
        hl2_x, hl2_y = w2s(hcx + 4 * hs, hcy - 8 * hs)
        pygame.draw.ellipse(screen, (236, 128, 134), (hl2_x, hl2_y, wr(9 * hs), wr(13 * hs)))

        # Венечная борозда (жировая полоска) и ветвящиеся коронарные сосуды (схема №5 и фото №6)
        pygame.draw.line(screen, (218, 168, 146),
                         w2s(hcx - 28 * hs, hcy - 18 * hs),
                         w2s(hcx + 28 * hs, hcy - 14 * hs), max(2, wr(3)))
        coronary_main = [
            w2s(hcx - 4 * hs, hcy - 17 * hs),
            w2s(hcx - 6 * hs, hcy + 4 * hs),
            w2s(hcx - 4 * hs, hcy + 26 * hs),
            w2s(hcx - 2 * hs, hcy + 39 * hs),
        ]
        pygame.draw.lines(screen, (88, 22, 34), False, coronary_main, max(2, wr(3)))
        pygame.draw.lines(screen, (226, 96, 108), False, coronary_main, max(1, wr(2)))
        # Боковые веточки коронарных сосудов по миокарду
        for p_start, p_end in (
            (w2s(hcx - 5 * hs, hcy - 4 * hs), w2s(hcx + 16 * hs, hcy + 8 * hs)),
            (w2s(hcx - 5 * hs, hcy + 10 * hs), w2s(hcx + 14 * hs, hcy + 24 * hs)),
            (w2s(hcx - 6 * hs, hcy + 2 * hs), w2s(hcx - 22 * hs, hcy + 14 * hs)),
        ):
            pygame.draw.line(screen, (198, 74, 86), p_start, p_end, max(1, wr(2)))

        _organ_label(tr("organ_heart"), (640, 545), (255, 190, 190), align='left')

    if layer in ('all', 'digestive'):
        # 4. Крупная многодольчатая печень (накрывает верх желудка, как на схеме №4)
        lcx, lcy = 575, 650 + 4 * breath
        liver_lobes = [
            (-108, 22, 46, 36, (128, 38, 38)),
            (-48,  -8, 66, 48, (146, 48, 44)),
            (32,  -12, 74, 52, (158, 56, 50)),
            (104,  14, 52, 42, (138, 44, 42)),
        ]
        for dx, dy, rx, ry, _ in liver_lobes:
            px, py = w2s(lcx + dx - rx - 3, lcy + dy - ry - 3)
            pygame.draw.ellipse(screen, out_c, (px, py, wr((rx + 3) * 2), wr((ry + 3) * 2)))
        for dx, dy, rx, ry, col_lv in liver_lobes:
            px, py = w2s(lcx + dx - rx, lcy + dy - ry)
            pygame.draw.ellipse(screen, col_lv, (px, py, wr(rx * 2), wr(ry * 2)))
            hx_l, hy_l = w2s(lcx + dx - rx * 0.5, lcy + dy - ry * 0.6)
            pygame.draw.ellipse(screen, (184, 76, 68), (hx_l, hy_l, wr(rx * 0.95), wr(ry * 0.62)))

        # Междолевые границы печени
        for sx_d in (-78, -8, 68):
            pygame.draw.line(screen, (84, 20, 24),
                             w2s(lcx + sx_d, lcy - 24), w2s(lcx + sx_d - 4, lcy + 28), max(2, wr(3)))
        _organ_label(tr("organ_liver"), (735, 630 + 4 * breath), (245, 180, 150), align='left')

        # 5. Жёлчный пузырь — вложен прямо в выемку между долями печени над привратником (схема №4)
        gx, gy = w2s(lcx - 32, lcy + 34)
        gb_pts = [
            (gx, gy - wr(18)),
            (gx + wr(11), gy - wr(4)),
            (gx + wr(12), gy + wr(9)),
            (gx, gy + wr(18)),
            (gx - wr(12), gy + wr(9)),
            (gx - wr(11), gy - wr(4)),
        ]
        pygame.draw.polygon(screen, out_c, [(int(px), int(py)) for px, py in gb_pts])
        pygame.draw.ellipse(screen, (108, 162, 54), (gx - wr(10), gy - wr(14), wr(20), wr(30)))
        pygame.draw.ellipse(screen, (148, 202, 82), (gx - wr(5), gy - wr(8), wr(9), wr(16)))
        # Короткий жёлчный проток уходит вниз в верхний изгиб ДПК
        bile_pts = [(gx, gy + wr(14)), w2s(505, 765), w2s(472, 875)]
        pygame.draw.lines(screen, (72, 108, 36), False, bile_pts, max(3, wr(5)))
        pygame.draw.lines(screen, (156, 204, 86), False, bile_pts, max(2, wr(3)))
        _organ_label(tr("organ_gallbladder"), (505, 685 + 4 * breath), (190, 230, 140), align='right')

        # 6. Серповидная селезёнка (справа от желудка, как на схеме №4)
        spleen_arc = []
        for k in range(25):
            t = k / 24.0
            ang = -0.68 + t * 1.36
            sx_w = 660 + math.cos(ang) * 124
            sy_w = 796 + math.sin(ang) * 116
            rad_w = 12 + 9 * math.sin(t * math.pi)
            spleen_arc.append((w2s(sx_w, sy_w), wr(rad_w)))
        for pos, r_s in spleen_arc:
            pygame.draw.circle(screen, out_c, pos, r_s + wr(3))
        for pos, r_s in spleen_arc:
            pygame.draw.circle(screen, (124, 42, 62), pos, r_s)
        for pos, r_s in spleen_arc[3:-3]:
            pygame.draw.circle(screen, (156, 66, 86), (pos[0] + wr(2), pos[1] - wr(1)), max(1, int(r_s * 0.52)))
        _organ_label(tr("organ_spleen"), (815, 795), (225, 155, 175), align='left')

        # 7. V-образная поджелудочная железа
        px_, py_ = w2s(502, 862)
        panc_nodes = [
            (0, 0, 11), (-6, 15, 11), (-11, 31, 10), (-14, 47, 10), (-16, 63, 9), (-16, 79, 8),
            (13, 8, 11), (26, 17, 10), (40, 25, 10), (54, 32, 9), (67, 38, 8)
        ]
        for dx, dy, rad_p in panc_nodes:
            pygame.draw.circle(screen, out_c, (px_ + wr(dx), py_ + wr(dy)), wr(rad_p + 2))
        for dx, dy, rad_p in panc_nodes:
            pygame.draw.circle(screen, (226, 174, 118), (px_ + wr(dx), py_ + wr(dy)), wr(rad_p))
            pygame.draw.circle(screen, (244, 204, 152), (px_ + wr(dx - 2), py_ + wr(dy - 2)), max(1, wr(rad_p * 0.55)))

        pygame.draw.lines(screen, (248, 228, 198), False, [
            (px_ + wr(67), py_ + wr(38)),
            (px_ + wr(54), py_ + wr(32)),
            (px_ + wr(40), py_ + wr(25)),
            (px_ + wr(26), py_ + wr(17)),
            (px_ + wr(13), py_ + wr(8)),
            (px_, py_),
            w2s(472, 872)
        ], max(2, wr(3)))
        pygame.draw.lines(screen, (248, 228, 198), False, [
            (px_ + wr(-16), py_ + wr(79)),
            (px_ + wr(-16), py_ + wr(63)),
            (px_ + wr(-14), py_ + wr(47)),
            (px_ + wr(-11), py_ + wr(31)),
            (px_ + wr(-6),  py_ + wr(15)),
            (px_, py_)
        ], max(1, wr(2)))
        _organ_label(tr("organ_pancreas"), (490, 920), (240, 190, 180), align='right')

def draw_gates():
    for name, gs, band, open_ in gates_now():
        if name == tr('gate_ileocecal'):
            ix = PATH[19][0] + (PATH[20][0] - PATH[19][0]) * 0.88
            iy = PATH[19][1] + (PATH[20][1] - PATH[19][1]) * 0.88
            sx, sy = w2s(ix, iy)
        else:
            p = path_point(gs); sx, sy = w2s(p.x, p.y)
        col = (90,200,90) if open_ else (165,32,44)
        pygame.draw.circle(screen, col, (sx, sy), wr(34), 5)
        pygame.draw.circle(screen, (40,100,40) if open_ else (120,20,30), (sx, sy), wr(28), 2)
        screen.blit(FS.render(name, True, (255,200,160)), (sx-60, sy-wr(52)))
    p = path_point(S_ANUS); sx, sy = w2s(p.x, p.y)
    col = (90,200,90) if anus_open else (150,60,110)
    pygame.draw.circle(screen, col, (sx, sy), wr(36), 6)
    pygame.draw.circle(screen, (110,40,80), (sx, sy), wr(28), 4)
    screen.blit(FS.render(tr("gate_anal"), True, (255,190,220)), (sx-90, sy-wr(56)))
    if 0 < pressure < 1 or anus_open:
        pygame.draw.arc(screen, (255,230,120), pygame.Rect(sx-46, sy-46, 92, 92),
                        -math.pi/2, -math.pi/2 + pressure*6.283, 6)

def draw_gates_chyme():
    for name, gs, band, _ in gates_now():
        p = path_point(gs); sx, sy = w2s(p.x, p.y)
        if name == tr('gate_pylorus') and not chyme_released:
            pygame.draw.circle(screen, (165,32,44), (sx, sy), wr(34), 5)
            pygame.draw.circle(screen, (120,20,30), (sx, sy), wr(28), 2)
            pygame.draw.arc(screen, (255,230,120), pygame.Rect(sx-46, sy-46, 92, 92),
                            -math.pi/2, -math.pi/2 + chyme_digest*6.283, 6)
        else:
            pygame.draw.circle(screen, (90,200,90), (sx, sy), wr(34), 5)
            pygame.draw.circle(screen, (40,100,40), (sx, sy), wr(28), 2)
        screen.blit(FS.render(name, True, (255,200,160)), (sx-60, sy-wr(52)))
    p = path_point(S_ANUS); sx, sy = w2s(p.x, p.y)
    open_ = chyme_s > S_ANUS - 80
    col = (90,200,90) if open_ else (150,60,110)
    pygame.draw.circle(screen, col, (sx, sy), wr(36), 6)
    pygame.draw.circle(screen, (110,40,80), (sx, sy), wr(28), 4)
    screen.blit(FS.render(tr("gate_anal"), True, (255,190,220)), (sx-90, sy-wr(56)))

@_bound_state
def draw_intro():
    global state, t_play
    t = t_intro
    if t < 2.5:
        screen.fill((120, 180, 230))
        pygame.draw.rect(screen, (90, 160, 80), (0, 470, W, 250))
        draw_player_blob(320, 480, 16, look_dir=1)
        fx = 1150 - min(t / 2.2, 1) * 650
        draw_fox(fx, 500, 1.2, facing=-1, mouth=max(0.0, min(1.0, (t - 1.5) / 0.5)), is_moving=(t < 1.8))
        if t < 2.0:
            screen.blit(F.render(tr("intro_stalk"), True, (255, 255, 255)), (20, 20))
        if t > 2.0:
            prog = (t - 2.0) / 0.5
            ov = pygame.Surface((W, H))
            ov.fill((25, 5, 8))
            ov.set_alpha(int(prog * 255))
            screen.blit(ov, (0, 0))
    else:
        screen.fill((34, 8, 14))
        throat_x, throat_y = W - 135, H // 2 + 5

        # 1. Глубокий зев глотки с мягким туннельным градиентом
        for k in range(8, 0, -1):
            rw = int(165 + k * 28)
            rh = int(135 + k * 22)
            col_t = (max(6, 36 - k * 4), max(2, 10 - k), max(4, 15 - k * 2))
            pygame.draw.ellipse(screen, col_t, (throat_x - rw, throat_y - rh, rw * 2, rh * 2))
        pygame.draw.ellipse(screen, (8, 1, 3), (throat_x - 135, throat_y - 110, 270, 220))

        chew_offset = math.sin(t * 14) * 16 if t > 3.0 else 0
        upper_y_front = H // 2 - 165
        upper_y_back  = H // 2 - 68
        lower_y_front = H // 2 + 128 + chew_offset
        lower_y_back  = H // 2 + 48 + chew_offset

        # 2. Нити слюны с капельками между челюстями
        if t < 4.7:
            sal_surf = pygame.Surface((W, H), pygame.SRCALPHA)
            for sx_s, w_s in ((240, 3), (420, 2), (610, 4), (760, 3)):
                frac = sx_s / (W * 0.75)
                y_top = upper_y_front + frac * (upper_y_back - upper_y_front) + 18
                y_bot = lower_y_front + frac * (lower_y_back - lower_y_front) - 18
                mid_y = (y_top + y_bot) * 0.5
                sag = math.sin(t * 5.0 + sx_s * 0.02) * 8
                pts_s = [(sx_s, int(y_top)), (sx_s + int(sag), int(mid_y)), (sx_s, int(y_bot))]
                pygame.draw.lines(sal_surf, (220, 238, 255, 95), False, pts_s, w_s)
                pygame.draw.circle(sal_surf, (235, 248, 255, 130), (sx_s + int(sag), int(mid_y)), w_s + 1)
            screen.blit(sal_surf, (0, 0))

        # 3. Мускулистый язык с волной глотания, бликом и продольной бороздкой
        if t < 3.2:
            lift = math.sin(t * 4.0) * 5
            t_pts = [(80, H // 2 + 48 + lift), (280, H // 2 + 38 + lift), (520, H // 2 + 46 + lift),
                     (740, H // 2 + 65), (740, H // 2 + 135), (80, H // 2 + 125)]
        else:
            prog = min(1.0, (t - 3.2) / 1.5)
            arc_y = H // 2 + 42 - math.sin(prog * math.pi) * 68
            t_pts = [(80, H // 2 + 62), (260, arc_y + 10), (460, arc_y - 12),
                     (760, H // 2 + 78), (760, H // 2 + 145), (80, H // 2 + 135)]
        pygame.draw.polygon(screen, (158, 52, 68), t_pts)
        pygame.draw.polygon(screen, (206, 84, 102), [(p[0], p[1] + 5) for p in t_pts[:4]] + t_pts[4:])
        pygame.draw.lines(screen, (238, 132, 146), False, [(p[0], p[1] + 10) for p in t_pts[:4]], 8)
        pygame.draw.lines(screen, (145, 42, 58), False, [(p[0], p[1] + 22) for p in t_pts[:4]], 3)
        pygame.draw.lines(screen, OUTLINE, False, t_pts[:4], 4)

        # 4. Верхнее нёбо с рельефными нёбными складками (rugae) и мягким язычком
        upper_pts = [(0, 0), (W, 0), (W, upper_y_back),
                     (W * 0.72, upper_y_back), (W * 0.28, upper_y_front + 18), (0, upper_y_front)]
        pygame.draw.polygon(screen, (138, 34, 46), upper_pts)
        pygame.draw.polygon(screen, (168, 48, 60), [(0, 0), (W, 0), (W, upper_y_back - 18),
                                                   (W * 0.72, upper_y_back - 18), (W * 0.28, upper_y_front), (0, upper_y_front - 18)])
        for r_i in range(6):
            rx_r = int(110 + r_i * 115)
            frac_r = rx_r / (W * 0.72)
            ry_r = int(upper_y_front + frac_r * (upper_y_back - upper_y_front))
            pygame.draw.arc(screen, (118, 26, 38), (rx_r - 36, ry_r - 18, 72, 34), 0.15, 3.0, 5)
            pygame.draw.arc(screen, (196, 72, 84), (rx_r - 32, ry_r - 15, 64, 28), 0.2, 2.9, 2)

        # Нёбный язычок (uvula)
        uv_x = int(W * 0.73)
        uv_y = int(upper_y_back)
        uv_sway = int(math.sin(t * 6.0) * 6)
        pygame.draw.polygon(screen, (125, 28, 40), [(uv_x - 16, uv_y - 4), (uv_x + 16, uv_y - 4), (uv_x + uv_sway, uv_y + 34)])
        pygame.draw.polygon(screen, (198, 76, 90), [(uv_x - 11, uv_y - 4), (uv_x + 11, uv_y - 4), (uv_x + uv_sway, uv_y + 28)])

        # 5. Верхний ряд анатомичных зубов (клыки спереди, острые резцы и коренные с дёснами)
        for i in range(11):
            frac = (i + 0.35) / 11.0
            tx = W * 0.05 + frac * (W * 0.65)
            ty = upper_y_front + (tx / (W * 0.72)) * (upper_y_back - upper_y_front + 18)
            is_fang = (i in (1, 2))
            t_w = 18 if is_fang else 14
            t_h = 56 if is_fang else 34
            curve = 6 if is_fang else 2
            pygame.draw.ellipse(screen, (214, 88, 102), (int(tx - t_w - 3), int(ty - 8), (t_w + 3) * 2, 18))
            tooth_poly = [(tx - t_w, ty), (tx + t_w, ty), (tx + curve, ty + t_h)]
            pygame.draw.polygon(screen, (246, 240, 228), tooth_poly)
            pygame.draw.polygon(screen, (222, 214, 198), [(tx, ty), (tx + t_w, ty), (tx + curve, ty + t_h)])
            pygame.draw.lines(screen, OUTLINE, False, [(tx - t_w, ty), (tx + curve, ty + t_h), (tx + t_w, ty)], 2)

        pygame.draw.lines(screen, OUTLINE, False, upper_pts[3:], 5)

        # 6. Нижняя челюсть
        lower_pts = [(0, H), (W, H), (W, lower_y_back),
                     (W * 0.72, lower_y_back), (W * 0.28, lower_y_front - 18), (0, lower_y_front)]
        pygame.draw.polygon(screen, (138, 34, 46), lower_pts)
        for i in range(11):
            frac = (i + 0.55) / 11.0
            tx = W * 0.05 + frac * (W * 0.65)
            ty = lower_y_front + (tx / (W * 0.72)) * (lower_y_back - lower_y_front - 18)
            is_fang = (i in (1, 2))
            t_w = 17 if is_fang else 13
            t_h = 50 if is_fang else 30
            curve = 5 if is_fang else 2
            pygame.draw.ellipse(screen, (214, 88, 102), (int(tx - t_w - 3), int(ty - 10), (t_w + 3) * 2, 18))
            tooth_poly = [(tx - t_w, ty), (tx + t_w, ty), (tx + curve, ty - t_h)]
            pygame.draw.polygon(screen, (246, 240, 228), tooth_poly)
            pygame.draw.polygon(screen, (222, 214, 198), [(tx, ty), (tx + t_w, ty), (tx + curve, ty - t_h)])
            pygame.draw.lines(screen, OUTLINE, False, [(tx - t_w, ty), (tx + curve, ty - t_h), (tx + t_w, ty)], 2)

        pygame.draw.lines(screen, OUTLINE, False, lower_pts[3:], 5)

        # 7. Объёмный игрок на языке -> плавное втягивание в центр зева глотки
        sq_x, sq_y = 1.0, 1.0
        if t < 3.2:
            px, py, scale = 340, H // 2 + 22 + math.sin(t * 5) * 4, 1.15
            sq_x = 1.05 + 0.05 * math.sin(t * 8)
            sq_y = 0.95 - 0.05 * math.sin(t * 8)
        elif t < 4.5:
            prog = (t - 3.2) / 1.3
            px = 340 + prog * (throat_x - 340)
            py = (H // 2 + 22) + prog * (throat_y - (H // 2 + 22)) - math.sin(prog * math.pi) * 65
            scale = 1.15 - 0.30 * prog
            sq_x, sq_y = 1.24, 0.80
        else:
            prog = min(1.0, (t - 4.5) / 0.8)
            px = throat_x + prog * 35
            py = throat_y
            scale = max(0.01, 0.85 * ((1.0 - prog) ** 1.35))
            sq_x, sq_y = 1.35, 0.72

        draw_player_blob(px, py, 16 * scale, squash_x=sq_x, squash_y=sq_y, look_dir=1)

        if t < 3.0:   msg = tr("intro_jaws")
        elif t < 4.7: msg = tr("intro_tongue")
        else:         msg = tr("intro_gulp")
        screen.blit(F.render(msg, True, (255, 220, 200)), (30, 30))
        if t > 5.0:
            prog = min(1, (t - 5.0) / 0.5)
            ov = pygame.Surface((W, H))
            ov.fill((25, 5, 8))
            ov.set_alpha(int(prog * 255))
            screen.blit(ov, (0, 0))
    if t > 5.5:
        state = 'play'
        t_play = 0
        set_msg(tr("msg_in_mouth"))



def _food_bolus_scale(r):
    """Коэффициент объёма пищевого комка: ~0.22 для ягоды, ~1.0 для кролика (или по размеру модовой добычи)."""
    if getattr(r, "berry_type", None) is not None:
        return 0.22
    fill_w = float(getattr(r, "stool_fill", 0.25))
    return max(0.65, min(1.35, fill_w / 0.25))

def _eso_r_mod(s_cur):
    mod = 1.0
    if state == 'feed':
        for r in feed_rabbits:
            if r.state == 'mouth' and r.s > CUM[1] - 95.0:
                b_sc = _food_bolus_scale(r)
                is_berry = getattr(r, "berry_type", None) is not None
                spread = 420.0 if is_berry else 1150.0
                d = s_cur - r.s
                if -70 < d < 65:
                    mod += (0.30 * b_sc) * math.exp(-(d * d) / spread)
                elif -165 <= d <= -70:
                    shift_back = -52.0 if is_berry else -105.0
                    mod -= (0.18 * b_sc) * math.exp(-((d - shift_back) ** 2) / spread)
    elif state == 'play':
        if CUM[1] <= s_cur <= S_CARD - 16.0 and CUM[1] <= track_s <= S_CARD + 10.0:
            d = s_cur - track_s
            if -45 < d < 35:
                mod += 0.16 * math.exp(-(d * d) / 700.0)
            elif -115 <= d <= -45:
                mod -= 0.12 * math.exp(-((d + 78) ** 2) / 900.0)

    dist_v = abs(s_cur - S_CARD)
    if dist_v < 58.0:
        if state == 'chyme':
            v_open = 0.95 if abs(chyme_s - S_CARD) < 65.0 else 0.0
        else:
            v_open = globals().get("cardia_open_amt", 0.0)
        pinch = (0.66 - 0.62 * v_open) * math.exp(-(dist_v * dist_v) / 850.0)
        mod -= pinch
    return max(0.32, mod)

def draw_tube_layer(indices, dim=False):
    def get_r_mod(idx, t):
        s_cur = CUM[idx] + t * SEGLEN[idx]
        if idx in (1, 2, 3):
            return _eso_r_mod(s_cur)
        elif idx == 4:
            phase = t * math.pi * 3.0 - t_play * 5.0
            ring = (0.5 + 0.5 * math.cos(phase)) ** 4
            return max(0.88, 1.0 - 0.12 * stomach_squeeze * ring)
        elif 6 <= idx <= 27:
            wave = math.sin(s_cur * 0.015 - intestine_wave) * 0.08
            dist = tract_focus_s - s_cur
            if 0 < dist < 120:
                local_pinch = math.exp(-((dist - 50)**2) / 1000) * (0.5 + 0.5 * math.sin(intestine_wave * 2)) * 0.35
                wave -= local_pinch
            return 1.0 + wave
        elif idx in (28, 29):
            fill = globals().get("rectum_fill", 0.0) if state == 'feed' else 0.0
            squat_t = globals().get("fox_squat_timer", 0.0) if state == 'feed' else 0.0
            s_bottom = S_ANUS - 12.0
            s_top = S_ANUS - 26.0 - fill * 135.0
            stretch = 0.0
            if fill > 0.02 and (s_top - 25.0) <= s_cur <= (s_bottom + 15.0):
                center_s = (s_bottom + s_top) * 0.5
                half_len = max(25.0, (s_bottom - s_top) * 0.65)
                dist_n = abs(s_cur - center_s) / half_len
                if dist_n < 1.0:
                    stretch = (0.10 + 0.26 * fill) * math.cos(dist_n * math.pi * 0.5)

            relax_t = globals().get("rectum_relax_timer", 0.0) if state == 'feed' else 0.0
            push_wave = 0.0
            if squat_t <= 0.0 and relax_t > 0.0:
                u_rel = relax_t / 0.65
                ease_rel = u_rel * u_rel * (3.0 - 2.0 * u_rel)
                push_wave -= 0.07 * ease_rel
            if squat_t > 0.0:
                prog = 1.0 - (squat_t / 2.2)
                # Плавное затухание сокращения стенки после выхода массы (0.74 -> 1.0)
                relax_f = 1.0 if prog < 0.74 else max(0.0, 1.0 - ((prog - 0.74) / 0.26))
                relax_ease = relax_f * relax_f * (3.0 - 2.0 * relax_f)

                # Волна сокращения циркулярных мышц бежит сверху (CUM[28]) к сфинктеру (S_ANUS)
                wave_front = CUM[28] + min(1.0, prog / 0.85) * (S_ANUS - CUM[28] + 20.0)
                dist_w = s_cur - wave_front
                if dist_w < 0.0:
                    # Выше волны стенка спадается (сужается), толкая массу вниз, а затем плавно расправляется
                    collapse = min(1.0, abs(dist_w) / 55.0) * min(1.0, prog * 2.2) * relax_ease
                    push_wave -= 0.26 * collapse
                # Глубокий пережим прямо в кольце перистальтики (плавно исчезает в конце)
                pinch_ring = math.exp(-((dist_w + 14.0) ** 2) / 520.0) * relax_ease
                push_wave -= 0.22 * pinch_ring
                # Небольшое распирание в анальном канале при прохождении массы
                if abs(s_cur - S_ANUS) < 26.0 and 0.12 < prog < 0.84:
                    push_wave += 0.14 * math.sin(((prog - 0.12) / 0.72) * math.pi)
            elif fill > 0.05:
                push_wave = math.sin(s_cur * 0.035 - t_play * 2.2) * 0.03 * fill
            return max(0.62, 1.0 + stretch + push_wave)
        return 1.0

    for i in indices:
        if i >= len(SEGS) or i == 0: continue
        a, b = SEGS[i]
        dist = SEGLEN[i]
        if dist == 0: continue
        steps = max(2, int(dist / 4.0))
        j_start = max(1, int(steps * 0.15)) if i == 1 else 1
        t0 = (j_start - 1) / steps
        prev_x, prev_y = w2s(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        col = OUTLINE if not dim else (25, 5, 10)
        for j in range(j_start, steps + 1):
            t = j / steps
            cx = a[0] + (b[0]-a[0])*t; cy = a[1] + (b[1]-a[1])*t
            r = a[2] + (b[2]-a[2])*t
            
            r_mod = get_r_mod(i, t)
            r *= r_mod

            rad = wr(r) + 9
            nx, ny = w2s(cx, cy)
            pygame.draw.line(screen, col, (prev_x, prev_y), (nx, ny), rad*2)
            if not (i == 1 and j == j_start):
                pygame.draw.circle(screen, col, (nx, ny), rad)
            prev_x, prev_y = nx, ny

    for i in indices:
        if i >= len(SEGS) or i == 0: continue
        a, b = SEGS[i]
        dist = SEGLEN[i]
        if dist == 0: continue
        steps = max(2, int(dist / 4.0))
        j_start = max(1, int(steps * 0.15)) if i == 1 else 1
        t0 = (j_start - 1) / steps
        prev_x, prev_y = w2s(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        base_c = seg_color(i)
        if dim: base_c = shade(base_c, 0.45)
        edge_c = shade(base_c, 0.72)
        hi_c   = shade(base_c, 1.24 if not dim else 1.12)
        z_name = PATH[i][3]

        for j in range(j_start, steps + 1):
            t = j / steps
            cx = a[0] + (b[0]-a[0])*t; cy = a[1] + (b[1]-a[1])*t
            r = a[2] + (b[2]-a[2])*t
            r *= get_r_mod(i, t)
            if z_name == 'li':
                r *= 1.0 + 0.06 * math.sin(t * math.pi * 3.0)

            rad = wr(r)
            nx, ny = w2s(cx, cy)
            is_top_cap = (i == 1 and j == j_start)
            # 1. Тёмная мышечная каёмка цилиндра
            pygame.draw.line(screen, edge_c, (prev_x, prev_y), (nx, ny), rad * 2)
            if not is_top_cap:
                pygame.draw.circle(screen, edge_c, (nx, ny), rad)
            # 2. Основной объём стенки
            r_mid = max(1, int(rad * 0.82))
            pygame.draw.line(screen, base_c, (prev_x, prev_y), (nx, ny), r_mid * 2)
            if not is_top_cap:
                pygame.draw.circle(screen, base_c, (nx, ny), r_mid)
            # 3. Влажный блик слизистой вдоль оси (с плавным закруглением на концах)
            if not dim and rad > 6:
                r_hi = max(1, int(rad * 0.34))
                off_h = max(1, int(rad * 0.22))
                pygame.draw.line(screen, hi_c, (prev_x - off_h, prev_y - off_h), (nx - off_h, ny - off_h), r_hi * 2)
                if not is_top_cap:
                    pygame.draw.circle(screen, hi_c, (nx - off_h, ny - off_h), r_hi)
            prev_x, prev_y = nx, ny

    # Извилистые складки слизистой желудка (gastric folds)
    if 4 in indices and not dim:
        gcx, gcy, gr, _ = PATH[4]
        sq = 1.0 - 0.10 * stomach_squeeze
        fold_c1 = shade(ZONE_COL['stomach'], 0.74)
        fold_c2 = shade(ZONE_COL['stomach'], 1.15)
        for row in (-42, -18, 6, 30, 52):
            pts_f = []
            for k in range(11):
                u = (k / 10.0) * 2.0 - 1.0
                max_w = math.sqrt(max(0.0, 1.0 - (row / max(1.0, gr * 0.85)) ** 2)) * gr * 0.72 * sq
                fx = gcx + u * max_w
                fy = gcy + row + math.sin(u * 4.5 + row * 0.1) * 5.0
                pts_f.append(w2s(fx, fy))
            if len(pts_f) >= 2:
                pygame.draw.lines(screen, fold_c1, False, pts_f, max(2, wr(4)))
                pygame.draw.lines(screen, fold_c2, False, [(p[0], p[1] - wr(1)) for p in pts_f], max(1, wr(2)))

    # S-образный завиток слепой кишки (cecum) с живой перистальтикой сбоку от стыка
    if 20 in indices:
        cx_c, cy_c, _, _ = PATH[20]
        c_col = seg_color(20) if not dim else shade(seg_color(20), 0.45)
        c_out = OUTLINE if not dim else (25, 5, 10)
        c_edge = shade(c_col, 0.72)
        c_hi = shade(c_col, 1.24 if not dim else 1.1)

        s_nodes = []
        for k in range(30):
            t = k / 29.0
            # Волна перистальтики пробегает по завитку слепой кишки
            wave_c = math.sin(t * 6.0 - intestine_wave * 1.1)
            sway_x = wave_c * 2.5 * t
            sway_y = math.cos(t * 5.0 - intestine_wave * 1.1) * 2.2 * t
            if t < 0.55:
                u = t / 0.55
                ang = math.pi * 1.15 - u * math.pi * 1.25
                sx_c = (cx_c + 44) + math.cos(ang) * 28.0 + sway_x
                sy_c = (cy_c + 24) + math.sin(ang) * 24.0 + sway_y
            else:
                u = (t - 0.55) / 0.45
                ang = math.pi * 0.95 + u * math.pi * 1.20
                sx_c = (cx_c + 82) + math.cos(ang) * (20.0 * (1.0 - 0.35 * u)) + sway_x
                sy_c = (cy_c + 14) + math.sin(ang) * (18.0 * (1.0 - 0.35 * u)) + sway_y
            pinch = 1.0 - 0.14 * abs(math.sin(t * math.pi * 5.0 - intestine_wave * 0.8))
            rt = wr((22.0 - 11.0 * (t ** 1.15)) * pinch)
            s_nodes.append((w2s(sx_c, sy_c), max(3, rt)))

        for pos, rt in s_nodes:
            pygame.draw.circle(screen, c_out, pos, rt + 8)
        for pos, rt in s_nodes:
            pygame.draw.circle(screen, c_edge, pos, rt)
        for pos, rt in s_nodes:
            pygame.draw.circle(screen, c_col, pos, max(1, int(rt * 0.80)))
        if not dim:
            for pos, rt in s_nodes[:-2]:
                pygame.draw.circle(screen, c_hi, (pos[0] - max(1, rt // 4), pos[1] - max(1, rt // 4)), max(1, int(rt * 0.35)))

    for cx, cy, ox, oy, rad, r, t, idx in MUCUS:
        if idx in indices and idx != 0:
            if idx == 1 and t < 0.08:
                continue
            r_mod = get_r_mod(idx, t)
            r_vis = rad * r_mod
            mx = cx + ox * r_vis
            my = cy + oy * r_vis
            pos_m = w2s(mx, my)
            rm = wr(r)
            c = (235, 140, 140) if not dim else (105, 63, 63)
            pygame.draw.circle(screen, c, pos_m, rm)
            if not dim and rm >= 2:
                pygame.draw.circle(screen, (255, 225, 225), (pos_m[0] - max(1, rm // 3), pos_m[1] - max(1, rm // 3)), max(1, rm // 3))
            r_mod = get_r_mod(idx, t)
            r_vis = rad * r_mod
            mx = cx + ox * r_vis
            my = cy + oy * r_vis
            pos_m = w2s(mx, my)
            rm = wr(r)
            c = (235, 140, 140) if not dim else (105, 63, 63)
            pygame.draw.circle(screen, c, pos_m, rm)
            if not dim and rm >= 2:
                pygame.draw.circle(screen, (255, 225, 225), (pos_m[0] - max(1, rm // 3), pos_m[1] - max(1, rm // 3)), max(1, rm // 3))

    if not dim:
        for cx, cy, nx, ny, rad, t, idx in FOLDS:
            if idx in indices and 0.08 < t < 0.92:
                r_mod = get_r_mod(idx, t)
                r_vis = rad * r_mod
                x1, y1 = cx - nx*(r_vis-6), cy - ny*(r_vis-6)
                x2, y2 = cx + nx*(r_vis-6), cy + ny*(r_vis-6)
                c1 = shade(seg_color(idx), 0.72)
                c2 = shade(seg_color(idx), 1.15)
                pygame.draw.line(screen, c1, w2s(x1,y1), w2s(x2,y2), max(2, wr(4)))
                pygame.draw.line(screen, c2, w2s(x1,y1), w2s(x2,y2), max(1, wr(2)))

        for cx, cy, nx, ny, rad, t, idx in VILLI:
            if idx in indices:
                r_mod = get_r_mod(idx, t)
                r_vis = rad * r_mod
                bx, by = cx + nx*(r_vis-3), cy + ny*(r_vis-3)
                tx, ty = cx + nx*max(2, r_vis-10), cy + ny*max(2, r_vis-10)
                pygame.draw.line(screen, (242, 165, 175), w2s(bx,by), w2s(tx,ty), max(1, wr(2)))

def draw_world_layers(idx, override_layer=None, dim_all=False,
                      show_front=True, show_back=True):
    is_in_si = (6 <= idx <= 19) if override_layer is None else (override_layer == 'si')
    is_in_li = (20 <= idx <= 27) if override_layer is None else (override_layer == 'li')
    is_in_rectum = (override_layer is None) and (idx >= 28)

    if override_layer is None and idx <= 5:
        # В пасти, пищеводе и желудке (режимы Soft/Hard): кишечник на заднем плане, желудок сверху
        if show_back:
            draw_tube_layer(list(range(6, 28)), dim=True)
        if show_front:
            draw_tube_layer(list(range(28, 30)), dim=dim_all)
            draw_tube_layer(list(range(0, 6)), dim=dim_all)
    elif is_in_si:
        # Тонкая кишка: толстая и прямая кишка затемнены на заднем плане
        if show_back:
            draw_tube_layer(list(range(20, 30)), dim=True)
        if show_front:
            draw_tube_layer(list(range(0, 6)), dim=dim_all)
            draw_tube_layer(list(range(6, 20)), dim=dim_all)
    elif is_in_li:
        # Толстая кишка: тонкая затемнена на заднем плане
        if show_back:
            draw_tube_layer(list(range(6, 20)), dim=True)
        if show_front:
            draw_tube_layer(list(range(0, 6)), dim=dim_all)
            draw_tube_layer(list(range(20, 30)), dim=dim_all)
    elif is_in_rectum:
        # Камера прямой кишки: весь остальной ЖКТ уходит на задний план и затемняется
        if show_back:
            draw_tube_layer(list(range(0, 28)), dim=True)
        if show_front:
            draw_tube_layer(list(range(28, 30)), dim=dim_all)
    else:
        if show_front:
            draw_tube_layer(list(range(0, 6)), dim=dim_all)
        if show_back:
            draw_tube_layer(list(range(6, 20)), dim=dim_all)
        if show_front:
            draw_tube_layer(list(range(20, 30)), dim=dim_all)

def draw_acid_pool():
    cx, cy, radius, _ = PATH[4]
    rx = radius * max(0.82, 0.98 - 0.10 * stomach_squeeze)
    ry = radius * 0.98

    surface_y = max(cy - ry + 6, min(cy + ry - 3, acid_level))
    if surface_y >= cy + ry - 4:
        return

    sin_a = max(-1.0, min(1.0, (surface_y - cy) / ry))
    ang_right = math.asin(sin_a)
    ang_left = math.pi - ang_right
    half = rx * math.cos(ang_right)
    if half < 4:
        return

    left_x = cx - half
    right_x = cx + half

    pts = []
    for k in range(33):
        frac = k / 32
        x = left_x + (right_x - left_x) * frac
        wobble = (2.0 * math.sin(x * 0.035 + t_play * 2.4) + 1.2 * stomach_squeeze * math.sin(x * 0.07))
        edge_fade = math.sin(frac * math.pi)
        pts.append((x, surface_y + wobble * edge_fade))

    steps = 36
    for k in range(steps + 1):
        ang = ang_right + (ang_left - ang_right) * (k / steps)
        pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))

    pool = pygame.Surface((W, H), pygame.SRCALPHA)
    screen_pts = [w2s(*p) for p in pts]
    if len(screen_pts) >= 3:
        pygame.draw.polygon(pool, (178, 202, 76, 175), screen_pts)
        screen.blit(pool, (0, 0))

    surface_pts = screen_pts[:33]
    if len(surface_pts) >= 2:
        pygame.draw.lines(screen, (224, 242, 145), False, surface_pts, max(1, wr(2)))

    for j in range(5):
        bx = left_x + (right_x - left_x) * (0.2 + 0.15 * j) + math.sin(t_play * 1.7 + j * 2.1) * 12
        by = surface_y + 12 + (j % 3) * 8 + math.sin(t_play * 2 + j) * 3
        if by < cy + ry - 8:
            pygame.draw.circle(screen, (218, 235, 132), w2s(bx, by), max(1, wr(2 + j % 2)))

def _draw_sphincter_ring(sx_p, sy_p, outer_r, open_amt, deep_col, mid_col=None,
                         lobes=10, dim=False):
    open_amt = max(0.0, min(1.0, open_amt))
    pulse = 1.0 + 0.035 * math.sin(t_play * 5.0) * (0.25 + 0.75 * open_amt)
    outer_r = max(4, int(outer_r * pulse))
    hole_r = max(1, int(outer_r * (0.07 + 0.44 * open_amt)))

    out_col  = (34, 8, 12)   if dim else (68, 15, 22)
    rim_col  = (72, 20, 28)  if dim else (135, 36, 48)
    edge_col = (44, 10, 16)  if dim else (84, 18, 28)
    fold_col = (98, 34, 42)  if dim else (186, 62, 74)
    hi_col   = (122, 52, 60) if dim else (222, 98, 108)
    if dim:
        deep_col = shade(deep_col, 0.55)
        if mid_col is not None:
            mid_col = shade(mid_col, 0.55)

    pygame.draw.circle(screen, out_col, (sx_p, sy_p), outer_r)
    pygame.draw.circle(screen, rim_col, (sx_p, sy_p), max(2, outer_r - wr(3)))

    mid_r = (outer_r + hole_r) * 0.5
    lobe_thick = max(2, int((outer_r - hole_r) * 0.52))
    for k in range(lobes):
        ang = (k / lobes) * math.tau + 0.06 * math.sin(t_play * 2.5 + k)
        lx = sx_p + int(math.cos(ang) * mid_r)
        ly = sy_p + int(math.sin(ang) * mid_r)
        pygame.draw.circle(screen, edge_col, (lx, ly), lobe_thick + wr(1))
        pygame.draw.circle(screen, fold_col, (lx, ly), lobe_thick)
        if not dim:
            hx = sx_p + int(math.cos(ang - 0.14) * (mid_r - wr(1)))
            hy = sy_p + int(math.sin(ang - 0.14) * (mid_r - wr(1)))
            pygame.draw.circle(screen, hi_col, (hx, hy), max(1, int(lobe_thick * 0.55)))

    pygame.draw.circle(screen, out_col, (sx_p, sy_p), hole_r + wr(2))
    pygame.draw.circle(screen, deep_col, (sx_p, sy_p), hole_r)
    if open_amt > 0.20 and hole_r > 3:
        c2 = mid_col if mid_col is not None else shade(deep_col, 1.35)
        pygame.draw.circle(screen, c2, (sx_p, sy_p), max(1, int(hole_r * 0.68)))


def draw_cardia_sphincter(view='stomach', dim=False):
    """Сужающий мышечный клапан (жомовый перехват) на входе из пищевода в желудок."""
    if state == 'chyme':
        near_chyme = abs(chyme_s - S_CARD) < 65.0
        open_amt = 0.95 if near_chyme else 0.0
    else:
        open_amt = globals().get("cardia_open_amt", 0.0)

    # Позиция сужения строго в шейке перехода пищевода (PATH[3] = 615, 645)
    valve_s = CUM[3] - 10.0
    p = path_point(valve_s)
    p_prev = path_point(valve_s - 12.0)
    p_next = path_point(valve_s + 12.0)

    tang = p_next - p_prev
    if tang.length() > 0:
        tang.normalize_ip()
    else:
        tang = pygame.Vector2(0, 1)
    norm = pygame.Vector2(-tang.y, tang.x)

    sx_p, sy_p = w2s(p.x, p.y)

    # Расстояние створок от оси: в покое сдвинуты к центру (пережимают канал), при открытии уходят к стенкам
    half_wall = 42.0 * (0.34 + 0.62 * open_amt)
    lobe_rx = wr(13.0 - 4.0 * open_amt)
    lobe_ry = wr(22.0 - 4.0 * open_amt)

    out_col  = (28, 6, 10)    if dim else (56, 13, 20)
    musc_col = (78, 22, 30)   if dim else (148, 42, 54)
    fold_col = (104, 34, 42)  if dim else (198, 76, 88)
    hi_col   = (126, 52, 60)  if dim else (234, 118, 128)
    slit_col = (24, 5, 9)     if dim else (48, 10, 16)

    # 1. Продольные складки слизистой пищевода (Z-линия), сходящиеся в горловине клапана
    n_folds = 5
    for idx_f in range(n_folds):
        u = (idx_f / (n_folds - 1)) * 2.0 - 1.0  # -1 .. +1
        top_pt = p - tang * 26.0 + norm * (u * 30.0)
        mid_pt = p + norm * (u * (half_wall * 0.68))
        bot_pt = p + tang * 22.0 + norm * (u * (28.0 + 10.0 * open_amt))
        pts_f = [w2s(top_pt.x, top_pt.y), w2s(mid_pt.x, mid_pt.y), w2s(bot_pt.x, bot_pt.y)]
        pygame.draw.lines(screen, slit_col, False, pts_f, max(2, wr(3)))
        if not dim:
            pts_hi = [(pt[0] + wr(1), pt[1]) for pt in pts_f]
            pygame.draw.lines(screen, hi_col, False, pts_hi, max(1, wr(1.5)))

    # 2. Сомкнутая линия перехвата по центру (исчезает, когда клапан раскрыт)
    if open_amt < 0.45:
        pinch_w = half_wall * (1.0 - open_amt * 1.8)
        p_l = p - norm * pinch_w
        p_r = p + norm * pinch_w
        pygame.draw.line(screen, slit_col, w2s(p_l.x, p_l.y), w2s(p_r.x, p_r.y), max(2, wr(3.5)))

    # 3. Парные утолщения круговой мышцы сфинктера по бокам стенки (как на анатомической схеме)
    for side in (-1, 1):
        c_pos = p + norm * (side * (half_wall + 4.0))
        cx_l, cy_l = w2s(c_pos.x, c_pos.y)
        pygame.draw.ellipse(screen, out_col,
                            (cx_l - lobe_rx - wr(2), cy_l - lobe_ry - wr(2),
                             (lobe_rx + wr(2)) * 2, (lobe_ry + wr(2)) * 2))
        pygame.draw.ellipse(screen, musc_col,
                            (cx_l - lobe_rx, cy_l - lobe_ry, lobe_rx * 2, lobe_ry * 2))
        if not dim:
            pygame.draw.ellipse(screen, fold_col,
                                (cx_l - int(lobe_rx * 0.65), cy_l - int(lobe_ry * 0.72),
                                 max(2, int(lobe_rx * 1.2)), max(3, int(lobe_ry * 1.3))))


def draw_pylorus_sphincter(view='stomach', dim=False):
    if state in ('play', 'chyme'):
        is_open = any(name == tr('gate_pylorus') and open_ for name, _, _, open_ in gates_now())
        if state == 'chyme':
            is_open = chyme_released
        open_amt = 0.85 if is_open else 0.0
    else:
        open_amt = pylorus_open_amt

    if view == 'intestine':
        px, py, _, _ = PATH[6]
        sx_p, sy_p = w2s(px - 2, py + 16)
        outer_r = wr(26)
        deep_col = shade(ZONE_COL['stomach'], 0.55)
        mid_col = (158, 178, 68) if open_amt > 0.25 else shade(ZONE_COL['stomach'], 0.80)
    else:
        px, py, _, _ = PATH[5]
        sx_p, sy_p = w2s(px - 10, py + 6)
        outer_r = wr(34)
        deep_col = shade(seg_color(6), 0.58)
        mid_col = shade(seg_color(6), 0.90)

    _draw_sphincter_ring(sx_p, sy_p, outer_r, open_amt, deep_col, mid_col, lobes=10, dim=dim)


def draw_ileocecal_sphincter(view='si', dim=False):
    if state == 'play':
        open_amt = 0.06 + 0.79 * globals().get("ileocecal_open_amt", 0.0)
    elif state == 'chyme':
        open_amt = 0.85
    else:
        passing = any(r.state == 'intestine' and (CUM[18] <= r.s <= CUM[21]) for r in feed_rabbits)
        open_amt = (0.72 + 0.22 * math.sin(t_play * 6.0)) if passing else 0.06

    if view == 'li':
        # В толстой кишке: сидит строго внутри левой стенки слепой кишки (PATH[20] = 850, 1420, R=66),
        # не выпирая за её наружный контур
        cx_c, cy_c, _, _ = PATH[20]
        sx_p, sy_p = w2s(cx_c - 26, cy_c + 6)
        outer_r = wr(24)
        # Просвет из толстой кишки в тонкую: тёплый розоватый канал подвздошной кишки
        deep_col = shade(seg_color(19), 0.50)
        mid_col = shade(seg_color(19), 0.92)
    else:
        # В тонкой кишке: сдвигаем к самому торцу подвздошной кишки (PATH[19] = 750, 1455, R=34),
        # чтобы он закрывал выход в слепую кишку, а не болтался посередине
        ix = PATH[19][0] + (PATH[20][0] - PATH[19][0]) * 0.88
        iy = PATH[19][1] + (PATH[20][1] - PATH[19][1]) * 0.88
        sx_p, sy_p = w2s(ix, iy)
        outer_r = wr(27)
        # Просвет из тонкой кишки в толстую: глубокая коричневатая полость слепой/ободочной кишки
        deep_col = shade(seg_color(20), 0.36)
        mid_col = shade(seg_color(20), 0.68)

    _draw_sphincter_ring(sx_p, sy_p, outer_r, open_amt, deep_col, mid_col, lobes=8, dim=dim)


def _get_anal_open_amount():
    idle_amt = 0.03 + 0.015 * math.sin(t_play * 2.8)
    squat_t = globals().get("fox_squat_timer", 0.0) if state == 'feed' else 0.0
    if state in ('play', 'chyme'):
        return 0.92 if (anus_open or state == 'chyme') else max(0.04, pressure * 0.45)
    if squat_t > 0.0:
        prog = max(0.0, min(1.0, (2.2 - squat_t) / 2.2))
        # Плавное раскрытие (0..0.18), удержание при выходе массы (0.18..0.72) и мягкое смыкание (0.72..1.0)
        if prog < 0.18:
            u = prog / 0.18
            ease_in = u * u * (3.0 - 2.0 * u)
            return idle_amt + (0.94 - idle_amt) * ease_in
        if prog < 0.72:
            return 0.94 + 0.06 * math.sin(((prog - 0.18) / 0.54) * math.pi)
        u = max(0.0, min(1.0, (1.0 - prog) / 0.28))
        ease_out = u * u * (3.0 - 2.0 * u)
        return idle_amt + (0.94 - idle_amt) * ease_out
    return idle_amt


def draw_anal_sphincter(view='rectum', dim=False, layer='all'):
    """Анатомический разрез анального канала: внутренний сфинктер, наружный сфинктер и параанальные синусы."""
    canal_s = S_ANUS + 10.0
    p = path_point(canal_s)
    p_prev = path_point(canal_s - 12.0)
    p_next = path_point(canal_s + 12.0)
    tang = p_next - p_prev
    if tang.length() > 0:
        tang.normalize_ip()
    else:
        tang = pygame.Vector2(0, 1)
    norm = pygame.Vector2(-tang.y, tang.x)

    open_amt = _get_anal_open_amount()
    sx_p, sy_p = w2s(p.x, p.y)

    # Расстояние от оси канала до валиков сфинктера (в покое сведены к центру, при дефекации расходятся к стенкам)
    half_gap = 6.0 + 23.0 * open_amt

    out_c    = (28, 6, 10)    if dim else (56, 13, 20)
    int_col  = (108, 34, 44)  if dim else (208, 86, 98)    # внутренний сфинктер (гладкомышечный, светло-розовый)
    int_hi   = (132, 54, 64)  if dim else (240, 126, 136)
    ext_col  = (76, 18, 24)   if dim else (152, 34, 44)    # наружный сфинктер (поперечнополосатый, тёмно-красный)
    ext_hi   = (98, 28, 34)   if dim else (188, 54, 64)
    slit_col = (22, 4, 8)     if dim else (44, 10, 16)

    # 1. Задний слой: продольные складки слизистой (морганиевы столбы) и линия сомкнутого канала
    if layer in ('all', 'back'):
        n_folds = 5
        for idx_f in range(n_folds):
            u = (idx_f / (n_folds - 1)) * 2.0 - 1.0
            top_pt = p - tang * 26.0 + norm * (u * 26.0)
            mid_pt = p + norm * (u * (half_gap * 0.72))
            bot_pt = p + tang * 22.0 + norm * (u * (14.0 + 16.0 * open_amt))
            pts_f = [w2s(top_pt.x, top_pt.y), w2s(mid_pt.x, mid_pt.y), w2s(bot_pt.x, bot_pt.y)]
            pygame.draw.lines(screen, slit_col, False, pts_f, max(2, wr(2.5)))
            if not dim:
                pygame.draw.lines(screen, int_hi, False, [(pt[0] + wr(1), pt[1]) for pt in pts_f], max(1, wr(1.2)))

        if open_amt < 0.35:
            pinch_w = half_gap * (1.0 - open_amt * 2.2)
            p_l = p - norm * pinch_w
            p_r = p + norm * pinch_w
            pygame.draw.line(screen, slit_col, w2s(p_l.x, p_l.y), w2s(p_r.x, p_r.y), max(2, wr(3.5)))

    # 2. Передний слой: парные валики внутреннего и наружного сфинктеров + параанальные железы
    if layer in ('all', 'front'):
        # Внутренний анальный сфинктер (прилегает к просвету канала)
        in_rx = wr(10.5 - 2.5 * open_amt)
        in_ry = wr(20.0 - 3.0 * open_amt)
        # Наружный анальный сфинктер (охватывает внутренний снаружи)
        ex_rx = wr(11.5 - 2.0 * open_amt)
        ex_ry = wr(23.0 - 2.5 * open_amt)

        squeeze_sac = 1.0 - 0.36 * open_amt
        sac_rx = max(4, wr(10.5 * squeeze_sac))
        sac_ry = max(5, wr(15.0 * (1.0 - 0.16 * open_amt)))

        for side in (-1, 1):
            # Координаты внутреннего сфинктера
            pos_in = p + norm * (side * (half_gap + 6.5))
            ix_s, iy_s = w2s(pos_in.x, pos_in.y)

            # Координаты наружного сфинктера (чуть латеральнее и ниже)
            pos_ex = p + norm * (side * (half_gap + 15.5)) + tang * 2.0
            ex_s, ey_s = w2s(pos_ex.x, pos_ex.y)

            # Параанальный мешочек (синус) на позиции 4 и 8 часов с выводным протоком в канал
            pos_sac = p + norm * (side * (half_gap + 28.0)) + tang * 4.0
            gx, gy = w2s(pos_sac.x, pos_sac.y)
            duct_target = p + norm * (side * (half_gap + 2.0)) + tang * 1.0
            dx_end, dy_end = w2s(duct_target.x, duct_target.y)

            pygame.draw.line(screen, (36, 10, 12) if dim else (68, 20, 24), (gx, gy - wr(2)), (dx_end, dy_end), max(2, wr(5)))
            pygame.draw.line(screen, (96, 70, 38) if dim else (186, 138, 76), (gx, gy - wr(2)), (dx_end, dy_end), max(1, wr(3)))

            # Мешочек железы
            pygame.draw.ellipse(screen, (30, 8, 12) if dim else (58, 16, 22),
                                (gx - sac_rx - wr(2), gy - sac_ry - wr(2), (sac_rx + wr(2)) * 2, (sac_ry + wr(2)) * 2))
            pygame.draw.ellipse(screen, (96, 68, 38) if dim else (182, 130, 72),
                                (gx - sac_rx, gy - sac_ry, sac_rx * 2, sac_ry * 2))
            if not dim:
                pygame.draw.ellipse(screen, (224, 180, 110),
                                    (gx - int(sac_rx * 0.65), gy - int(sac_ry * 0.65), int(sac_rx * 1.2), int(sac_ry * 1.1)))

            def _draw_angled_oval(cx_o, cy_o, rx_o, ry_o, col_o, steps_o=18):
                pts_o = []
                for k_o in range(steps_o):
                    ang_o = (k_o / steps_o) * math.tau
                    lx = math.cos(ang_o) * rx_o
                    ly = math.sin(ang_o) * ry_o
                    pts_o.append((
                        int(cx_o + norm.x * lx + tang.x * ly),
                        int(cy_o + norm.y * lx + tang.y * ly),
                    ))
                pygame.draw.polygon(screen, col_o, pts_o)

            # Наружный сфинктер (красный мышечный валик вдоль оси канала)
            _draw_angled_oval(ex_s, ey_s, ex_rx + wr(2), ex_ry + wr(2), out_c)
            _draw_angled_oval(ex_s, ey_s, ex_rx, ex_ry, ext_col)
            if not dim:
                _draw_angled_oval(ex_s - int(norm.x * wr(1.5)), ey_s - int(tang.y * wr(2)),
                                  max(2, int(ex_rx * 0.52)), max(3, int(ex_ry * 0.62)), ext_hi)

            # Внутренний сфинктер (розовый гладкомышечный валик вдоль оси канала)
            _draw_angled_oval(ix_s, iy_s, in_rx + wr(2), in_ry + wr(2), out_c)
            _draw_angled_oval(ix_s, iy_s, in_rx, in_ry, int_col)
            if not dim:
                _draw_angled_oval(ix_s - int(norm.x * wr(1.5)), iy_s - int(tang.y * wr(2)),
                                  max(2, int(in_rx * 0.52)), max(3, int(in_ry * 0.62)), int_hi)

            # Капли секрета параанальных желез, выделяющиеся при дефекации
            if open_amt > 0.30 and not dim:
                flow_p = (t_play * 3.8 + (0.0 if side == -1 else 0.5)) % 1.0
                drop_x = dx_end - side * int(wr(5) * flow_p)
                drop_y = dy_end + int(wr(14) * flow_p)
                pygame.draw.circle(screen, (218, 178, 86), (drop_x, drop_y), max(2, wr(2.8 * (1.0 - 0.35 * flow_p))))

def draw_chyme_blob():
    col, liq, rad, name = chyme_look(chyme_s)
    rad *= chyme_mass
    p = path_point(chyme_s); sx, sy = w2s(p.x, p.y); r = wr(rad)
    w = math.sin(chyme_t*6)
    
    base_r = r * max(0.65, 1.0 - chyme_digest * 0.35)
    
    if liq > 0.55:   
        rx = int(base_r*(1+0.22*w*liq)); ry = int(base_r*(1-0.22*w*liq))
        pygame.draw.ellipse(screen, shade(col,0.7), (sx-rx-2, sy-ry-2, rx*2+4, ry*2+4))
        pygame.draw.ellipse(screen, col, (sx-rx, sy-ry, rx*2, ry*2))
    else:            
        pygame.draw.circle(screen, shade(col,0.7), (sx, sy), int(base_r)+2)
        pygame.draw.circle(screen, col, (sx, sy), int(base_r))
        for k in range(int(3*(1-liq))+1):
            ang = k*2.2 + 0.7
            pygame.draw.circle(screen, col, (sx+int(math.cos(ang)*base_r*0.5), sy+int(math.sin(ang)*base_r*0.5)), max(2, int(base_r*0.4)))
    
    if chyme_digest > 0.1 and chyme_s < CUM[6]:
        n_parts = int(8 + chyme_digest * 12)
        for k in range(n_parts):
            ang = chyme_t * 2 + k * (6.283 / n_parts)
            dist = base_r * (1.0 + 0.5 * math.sin(chyme_t * 3 + k))
            px = sx + int(math.cos(ang) * dist)
            py = sy + int(math.sin(ang) * dist)
            pr = max(2, int(base_r * 0.2 * (1.0 + 0.5 * math.sin(k))))
            pygame.draw.circle(screen, shade(col, 0.8), (px, py), pr)

    if chyme_digest < 1.0:
        core_r = wr(max(0.0, 8*(1 - chyme_digest)))
        if core_r > 0:
            pygame.draw.circle(screen, (30,60,140), (sx, sy), core_r+1)
            pygame.draw.circle(screen, (80,140,255), (sx, sy), core_r)
    return name

@_bound_state

def _get_daylight_overlay(wt):
    """Возвращает (R, G, B, alpha) цветового фильтра неба и силу ночи (0.0..1.0) для часа wt (0..24)."""
    stops = [
        (0.0,  10, 16, 46, 155, 1.0),
        (4.5,  12, 18, 50, 150, 1.0),
        (6.0,  210, 120, 75, 55, 0.35),
        (7.5,  255, 240, 210, 0,  0.0),
        (17.0, 255, 240, 210, 0,  0.0),
        (18.8, 215, 95,  65, 65,  0.30),
        (20.5, 28,  26,  68, 130, 0.85),
        (22.0, 10,  16,  46, 155, 1.0),
        (24.0, 10,  16,  46, 155, 1.0),
    ]
    for i in range(len(stops) - 1):
        t0, r0, g0, b0, a0, n0 = stops[i]
        t1, r1, g1, b1, a1, n1 = stops[i + 1]
        if t0 <= wt <= t1:
            f = (wt - t0) / max(0.001, t1 - t0)
            r = int(r0 + (r1 - r0) * f)
            g = int(g0 + (g1 - g0) * f)
            b = int(b0 + (b1 - b0) * f)
            a = int(a0 + (a1 - a0) * f)
            nf = n0 + (n1 - n0) * f
            return (r, g, b, a), nf
    return (0, 0, 0, 0), 0.0

def draw_day_night_atmosphere(ox, oy, is_moving=False):
    wt = globals().get("world_time", 8.0)
    facing = globals().get("fox_facing", -1)
    is_sleep = globals().get("fox_sleeping", False)
    (r, g, b, alpha), night_f = _get_daylight_overlay(wt)

    # 1. Ночные светлячки (генерируются вокруг текущей позиции камеры в бесконечном мире)
    if night_f > 0.15:
        ff_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        cell = 420
        gx0 = int(math.floor((-ox - 60) / cell))
        gx1 = int(math.floor((-ox + W + 60) / cell))
        gy0 = int(math.floor((-oy - 60) / cell))
        gy1 = int(math.floor((-oy + H + 60) / cell))
        for gy_c in range(gy0, gy1 + 1):
            for gx_c in range(gx0, gx1 + 1):
                h_id = (gx_c * 73856093 ^ gy_c * 19349663) & 0xFFFF
                for k_f in range(3):
                    seed_f = h_id + k_f * 997
                    bx = gx_c * cell + ((seed_f * 137) % cell) + math.sin(t_play * 0.9 + seed_f) * 28
                    by = gy_c * cell + ((seed_f * 251) % cell) + math.cos(t_play * 0.7 + seed_f * 1.3) * 22
                    sx, sy = int(bx + ox), int(by + oy)
                    if -20 < sx < W + 20 and -20 < sy < H + 20:
                        pulse = max(0.0, 0.45 + 0.55 * math.sin(t_play * 3.2 + seed_f * 1.7))
                        a_glow = max(0, min(255, int(170 * night_f * pulse)))
                        pygame.draw.circle(ff_surf, (210, 255, 110, a_glow // 3), (sx, sy), 9)
                        pygame.draw.circle(ff_surf, (240, 255, 165, a_glow), (sx, sy), 3)
        screen.blit(ff_surf, (0, 0))

    # 2. Реалистичный ночной обзор: направленный вперёд овал взгляда + бесшовный градиент
    if alpha > 2:
        tint = pygame.Surface((W, H), pygame.SRCALPHA)
        tint.fill((r, g, b, alpha))

        if night_f > 0.15:
            # Во сне обзор сужается; в бодрствовании вытянут вперёд по направлению взгляда
            gaze_shift = 0 if is_sleep else facing * 135
            cx = W // 2 + gaze_shift
            cy = H // 2 - 10
            rx_max = 150 if is_sleep else 420
            ry_max = 130 if is_sleep else 275

            cut_surf = pygame.Surface((W, H), pygame.SRCALPHA)
            steps = 26
            # Вычитаем прозрачность плавными слоями, чтобы не было резких колец
            step_sub = max(1, int((alpha * 0.82 * night_f) / steps))
            for i in range(steps):
                frac = 1.0 - (i / steps)
                rx = max(4, int(rx_max * frac))
                ry = max(4, int(ry_max * frac))
                pygame.draw.ellipse(cut_surf, (0, 0, 0, step_sub),
                                    (cx - rx, cy - ry, rx * 2, ry * 2))

            # Небольшой ближний ореол вокруг самой лисы (слух и обоняние)
            if not is_sleep:
                for i in range(12):
                    frac = 1.0 - (i / 12)
                    r_ear = max(4, int(145 * frac))
                    pygame.draw.circle(cut_surf, (0, 0, 0, max(1, int(alpha * 0.35 / 12))),
                                       (W // 2, H // 2), r_ear)

            tint.blit(cut_surf, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)

        screen.blit(tint, (0, 0))

        # 3. Лёгкое отражение тапетума в глазах лисы глубокой ночью (когда не спит)
        if night_f > 0.65 and not is_sleep:
            eye_surf = pygame.Surface((W, H), pygame.SRCALPHA)
            if fox_squat_timer > 0:
                eye_dx, eye_dy = 53, -33
            elif fox_idle_timer > 3.5 and not is_moving:
                eye_dx, eye_dy = 25, -53
            else:
                eye_dx, eye_dy = 57, -42
            ex = W // 2 + facing * eye_dx
            ey = H // 2 + eye_dy
            glow_a = int(95 * ((night_f - 0.65) / 0.35))
            pygame.draw.circle(eye_surf, (210, 250, 120, glow_a // 2), (ex, ey), 3)
            pygame.draw.circle(eye_surf, (245, 255, 180, glow_a), (ex, ey), 1)
            screen.blit(eye_surf, (0, 0))

def draw_clock_hud():
    wt = globals().get("world_time", 8.0)
    is_paused = bool(globals().get("time_paused", False))
    hh = int(wt)
    mm = int((wt - hh) * 60)
    if 5 <= hh < 11:
        phase_lbl, icon_col = tr("time_morning"), (255, 210, 110)
    elif 11 <= hh < 18:
        phase_lbl, icon_col = tr("time_day"), (255, 235, 120)
    elif 18 <= hh < 21:
        phase_lbl, icon_col = tr("time_evening"), (245, 145, 95)
    else:
        phase_lbl, icon_col = tr("time_night"), (140, 175, 255)

    box = pygame.Rect(W - 230, 84, 210, 42)
    panel = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
    border_c = (255, 215, 110, 220) if is_paused else (190, 205, 225, 180)
    pygame.draw.rect(panel, (20, 24, 34, 175), (0, 0, box.w, box.h), border_radius=10)
    pygame.draw.rect(panel, border_c, (0, 0, box.w, box.h), 2, border_radius=10)
    screen.blit(panel, box.topleft)

    ic_x, ic_y = box.x + 22, box.centery
    pygame.draw.circle(screen, icon_col, (ic_x, ic_y), 9)
    if phase_lbl == tr("time_night"):
        pygame.draw.circle(screen, (20, 24, 34), (ic_x + 4, ic_y - 3), 7)

    txt_col = (255, 225, 130) if is_paused else (245, 245, 250)
    txt = FS.render(f"{hh:02d}:{mm:02d} · {phase_lbl}", True, txt_col)
    screen.blit(txt, (box.x + 40, box.centery - txt.get_height() // 2))

    if is_paused:
        px_i = box.right - 20
        py_i = box.centery - 6
        pygame.draw.rect(screen, (255, 215, 110), (px_i, py_i, 4, 12), border_radius=1)
        pygame.draw.rect(screen, (255, 215, 110), (px_i + 6, py_i, 4, 12), border_radius=1)

def draw_minimap_hud():
    """Рисует компактную миникарту (радиус ~1400 px) и координаты лисы в правом нижнем углу."""
    map_size = 164
    pad = 18
    box = pygame.Rect(W - map_size - pad, H - map_size - pad - 24, map_size, map_size)
    scale = map_size / 2800.0  # охват 2800x2800 вокруг лисы

    surf = pygame.Surface((map_size, map_size), pygame.SRCALPHA)
    pygame.draw.rect(surf, (38, 66, 36, 205), (0, 0, map_size, map_size), border_radius=12)

    cx_m = map_size * 0.5
    cy_m = map_size * 0.5

    def to_m(wx, wy):
        return int(cx_m + (wx - fox_x) * scale), int(cy_m + (wy - fox_y) * scale)

    # 1. Границы чанков (1000x1000)
    from world import CHUNK_SIZE
    c_x0 = int(math.floor((fox_x - 1400) / CHUNK_SIZE))
    c_x1 = int(math.floor((fox_x + 1400) / CHUNK_SIZE)) + 1
    c_y0 = int(math.floor((fox_y - 1400) / CHUNK_SIZE))
    c_y1 = int(math.floor((fox_y + 1400) / CHUNK_SIZE)) + 1
    for gx in range(c_x0, c_x1 + 1):
        mx, _ = to_m(gx * CHUNK_SIZE, fox_y)
        if 0 <= mx <= map_size:
            pygame.draw.line(surf, (95, 135, 90, 55), (mx, 0), (mx, map_size), 1)
    for gy in range(c_y0, c_y1 + 1):
        _, my = to_m(fox_x, gy * CHUNK_SIZE)
        if 0 <= my <= map_size:
            pygame.draw.line(surf, (95, 135, 90, 55), (0, my), (map_size, my), 1)

    # 2. Водоёмы
    for wx, wy, rx, ry in water_puddles:
        mx, my = to_m(wx, wy)
        rw = max(3, int(rx * scale))
        rh = max(2, int(ry * scale))
        if -20 <= mx <= map_size + 20 and -20 <= my <= map_size + 20:
            pygame.draw.ellipse(surf, (66, 148, 215, 225), (mx - rw, my - rh, rw * 2, rh * 2))

    # 3. Деревья и ягодные кусты
    for t_item in trees:
        mx, my = to_m(t_item[0], t_item[1])
        if 2 <= mx <= map_size - 2 and 2 <= my <= map_size - 2:
            pygame.draw.circle(surf, (24, 54, 24, 210), (mx, my), 2)

    b_cols = ((225, 55, 65, 240), (85, 110, 230, 240), (245, 160, 45, 240))
    for b in globals().get("bushes", []):
        if len(b) >= 4 and b[2] > 0:
            mx, my = to_m(b[0], b[1])
            if 2 <= mx <= map_size - 2 and 2 <= my <= map_size - 2:
                pygame.draw.circle(surf, b_cols[b[3] % 3], (mx, my), 2)

    # 4. Кроличьи норы
    for hx, hy in globals().get("burrows", []):
        mx, my = to_m(hx, hy)
        if 3 <= mx <= map_size - 3 and 3 <= my <= map_size - 3:
            pygame.draw.circle(surf, (130, 92, 56, 230), (mx, my), 3)

    # 5. Следы мочи и помёта
    for u in urine_piles:
        mx, my = to_m(u[0], u[1])
        if 2 <= mx <= map_size - 2 and 2 <= my <= map_size - 2:
            pygame.draw.circle(surf, (235, 215, 75, 220), (mx, my), 2)

    for p in poop_piles:
        mx, my = to_m(p[0], p[1])
        if 2 <= mx <= map_size - 2 and 2 <= my <= map_size - 2:
            pygame.draw.circle(surf, (115, 72, 42, 240), (mx, my), 2)

    # 6. Кролики снаружи
    for r in feed_rabbits:
        if r.state == 'outside':
            mx, my = to_m(r.x, r.y)
            if 2 <= mx <= map_size - 2 and 2 <= my <= map_size - 2:
                pygame.draw.circle(surf, (248, 248, 248, 250), (mx, my), 2)

    # 7. Лиса в центре миникарты
    icx, icy = int(cx_m), int(cy_m)
    tip_x = icx + int(fox_facing * 7)
    pygame.draw.polygon(surf, (255, 145, 55, 255), [
        (tip_x, icy),
        (icx - fox_facing * 4, icy - 4),
        (icx - fox_facing * 4, icy + 4),
    ])
    pygame.draw.circle(surf, (255, 245, 225, 255), (icx, icy), 2)

    pygame.draw.rect(surf, (190, 205, 225, 195), (0, 0, map_size, map_size), 2, border_radius=12)
    screen.blit(surf, box.topleft)

    # Подпись мировых координат под миникартой
    coord_txt = FS.render(f"X: {int(fox_x)}  Y: {int(fox_y)}", True, (240, 245, 240))
    c_bg = pygame.Surface((map_size, 22), pygame.SRCALPHA)
    pygame.draw.rect(c_bg, (20, 24, 34, 175), (0, 0, map_size, 22), border_radius=7)
    screen.blit(c_bg, (box.x, box.bottom + 4))
    screen.blit(coord_txt, (box.centerx - coord_txt.get_width() // 2, box.bottom + 5))

@_bound_state
def draw_loading():
    screen.fill((20, 14, 18))
    prog = globals().get("load_progress", 0.0)
    status = globals().get("load_status", tr("load_prep"))

    title = FMID.render(tr("load_title"), True, (255, 160, 80))
    screen.blit(title, (W // 2 - title.get_width() // 2, H // 2 - 135))

    # Бегущая лиса над полосой загрузки
    draw_fox(W // 2, H // 2 - 25, 1.05, facing=1, is_moving=True, anim_state='walk')

    # Прогресс-бар
    bar_w, bar_h = 540, 28
    bx = W // 2 - bar_w // 2
    by = H // 2 + 45
    pygame.draw.rect(screen, (42, 26, 30), (bx, by, bar_w, bar_h), border_radius=8)
    fill_w = int((bar_w - 6) * max(0.0, min(1.0, prog)))
    if fill_w > 0:
        pygame.draw.rect(screen, (234, 126, 54), (bx + 3, by + 3, fill_w, bar_h - 6), border_radius=6)
    pygame.draw.rect(screen, (255, 210, 140), (bx, by, bar_w, bar_h), 2, border_radius=8)

    pct_txt = FS.render(f"{int(prog * 100)}%", True, (255, 245, 225))
    screen.blit(pct_txt, (W // 2 - pct_txt.get_width() // 2, by + bar_h // 2 - pct_txt.get_height() // 2))

    st_txt = F.render(status, True, (220, 205, 195))
    screen.blit(st_txt, (W // 2 - st_txt.get_width() // 2, by + 44))

@_bound_state
def draw_feed():
    _update_shake()
    screen.fill((25,5,10))
    
    if feed_camera == 0:
        ox = W/2 - fox_x
        oy = H/2 - fox_y
        cw = globals().get("chunk_world")
        if cw is not None:
            from world import CHUNK_SIZE
            for ch in cw.get_active_chunks(fox_x, fox_y, radius_chunks=1):
                screen.blit(ch["bg_surf"], (int(ch["cx"] * CHUNK_SIZE + ox), int(ch["cy"] * CHUNK_SIZE + oy)))
        else:
            bg = globals().get("world_bg")
            if bg is not None:
                screen.blit(bg, (int(ox), int(oy)))
            else:
                screen.fill((86, 148, 74))

        # Живая рябь поверх запечённой воды
        for wx, wy, rx, ry in water_puddles:
            sx, sy = int(wx + ox), int(wy + oy)
            if -200 < sx < W + 200 and -200 < sy < H + 200:
                wave_shift = int(math.sin(t_play * 1.8 + wx * 0.01) * 7)
                pygame.draw.ellipse(screen, (155, 205, 242),
                                    (sx - rx // 2 + wave_shift, sy - ry // 2,
                                     rx // 2, ry // 3))

        wt_cur = globals().get("world_time", 8.0)
        _, night_f = _get_daylight_overlay(wt_cur)
        # Суточный ход температуры: прохладнее всего перед рассветом (~04:30), теплее всего днём (~14:30)
        chill_f = max(0.0, min(1.0, 0.5 + 0.5 * math.cos(((wt_cur - 4.5) / 24.0) * math.tau)))
        cold_mult = 0.72 + chill_f * 1.35  # в дневную жару пар слабый (0.72x), ночью и на рассвете густой (2.07x)

        _draw_poop_shadows(screen, poop_piles, ox, oy, W, H)

        # Единый слой теней на земле: деревья, кусты, брёвна и валуны всегда лежат ПОД лисой и её тенью
        for t_item in trees:
            tx, ty = t_item[0], t_item[1]
            sc_t = (t_item[3] if len(t_item) > 3 else 1.0) * 1.55
            sx_t, sy_t = int(tx + ox), int(ty + oy)
            if -220 < sx_t < W + 220 and -180 < sy_t < H + 400:
                pygame.draw.ellipse(screen, (54, 96, 46),
                                    (int(sx_t - 64 * sc_t), int(sy_t - 16 * sc_t), int(128 * sc_t), int(38 * sc_t)))

        for b in globals().get("bushes", []):
            sx_b, sy_b = int(b[0] + ox), int(b[1] + oy)
            if -100 < sx_b < W + 100 and -100 < sy_b < H + 120:
                pygame.draw.ellipse(screen, (52, 92, 44), (sx_b - 48, sy_b - 13, 96, 28))

        for l_item in globals().get("logs", []):
            sx_l, sy_l = int(l_item[0] + ox), int(l_item[1] + oy)
            if -120 < sx_l < W + 120 and -100 < sy_l < H + 100:
                pygame.draw.ellipse(screen, (52, 92, 44), (sx_l - 72, sy_l - 6, 144, 22))

        for rx, ry, rr, rvar in globals().get("rocks", []):
            sx_r, sy_r = int(rx + ox), int(ry + oy)
            if -120 < sx_r < W + 120 and -120 < sy_r < H + 120:
                if rr >= 24:
                    pygame.draw.ellipse(screen, (52, 92, 44), (sx_r - int(rr * 1.15), sy_r - int(rr * 0.42), int(rr * 2.3), int(rr * 0.85)))
                else:
                    # Мелкие камни лежат прямо на земле под ногами лисы
                    rock_col = ((112, 112, 108), (132, 126, 116), (94, 103, 105))[rvar % 3]
                    pygame.draw.ellipse(screen, (54, 94, 46), (sx_r - rr - 2, sy_r - rr // 2 + 2, (rr + 2) * 2, rr))
                    pygame.draw.ellipse(screen, rock_col, (sx_r - rr, sy_r - int(rr * 0.65), rr * 2, int(rr * 1.25)))
                    pygame.draw.ellipse(screen, (174, 172, 158), (sx_r - rr // 2, sy_r - int(rr * 0.55), rr, max(3, int(rr * 0.45))))

        _draw_urine_piles(screen, urine_piles, ox, oy, t_play, chill_f, cold_mult, W, H)

        ents = []
        for rx, ry, rr, rvar in globals().get("rocks", []):
            if rr >= 24:
                ents.append(('rock', rx, ry, rr, rvar))
        for lx, ly, lang, has_mush in globals().get("logs", []):
            ents.append(('log', lx, ly, lang, has_mush))
        hiding_bushes = set()
        for r in feed_rabbits:
            if r.state == 'outside':
                hb = getattr(r, "hiding_bush", None)
                is_hidden = (hb is not None and math.hypot(r.x - hb[0], r.y - hb[1]) < 26.0)
                if is_hidden:
                    hiding_bushes.add(id(hb))
                sort_r = (hb[1] - 1.0) if is_hidden else r.y
                ents.append(('rabbit', r.x, r.y, r, sort_r))
        for b in globals().get("bushes", []):
            bx, by = b[0], b[1]
            b_cnt = b[2] if len(b) > 2 else (3 if (len(b) > 2 and b[2]) else 0)
            b_type = b[3] if len(b) > 3 else 0
            ents.append(('bush', bx, by, b_cnt, b_type, id(b) in hiding_bushes))
        for t_item in trees:
            tx, ty = t_item[0], t_item[1]
            t_type = t_item[2] if len(t_item) > 2 else 0
            t_sc = t_item[3] if len(t_item) > 3 else 1.0
            ents.append(('tree', tx, ty, t_type, t_sc))
        for p in poop_piles:
            p_age = p[3] if len(p) > 3 else 10.0
            p_diet = p[4] if len(p) > 4 else {}
            sort_y = (fox_y + 41.0) if p_age < 1.8 else p[1]
            ents.append(('poop', p[0], p[1], p[2], p_age, sort_y, p_diet))

        keys = pygame.key.get_pressed()
        is_moving = (keys[pygame.K_d] or keys[pygame.K_RIGHT] or keys[pygame.K_a] or keys[pygame.K_LEFT] or keys[pygame.K_s] or keys[pygame.K_DOWN] or keys[pygame.K_w] or keys[pygame.K_UP])
        is_peeing = peeing_timer > 0
        berry_anim = globals().get("eating_berry_anim")
        eat_berry_t = berry_anim["t"] if berry_anim is not None else -1.0
        eat_berry_type = berry_anim.get("berry_type", 0) if berry_anim is not None else 0
        is_drinking = (drinking_timer > 0) and (eat_berry_t < 0.0)
            
        prey_anim = globals().get("eating_prey_anim")
        eat_prey_t = prey_anim["t"] if prey_anim is not None else -1.0
        eat_bolus = prey_anim.get("bolus", 1.0) if prey_anim is not None else 1.0

        mouth_open = 0.0
        stomach_load = sum(1 for r in feed_rabbits if r.state in ('mouth', 'stomach'))
        can_open_mouth = (
            stomach_load < 30
            and fox_squat_timer <= 0
            and peeing_timer <= 0
            and drinking_timer <= 0
            and eat_prey_t < 0.0
            and eat_berry_t < 0.0
            and not fox_sleeping
            and (fox_idle_timer <= 3.5 or is_moving)
        )
        if can_open_mouth:
            for r in feed_rabbits:
                if r.state == 'outside':
                    d = math.hypot(r.x - fox_x, r.y - fox_y)
                    if d < 200:
                        mouth_open = max(mouth_open, 1.0 - d / 200)
                    
        ents.append(('fox', fox_x, fox_y, mouth_open, is_moving, is_peeing, is_drinking, eat_prey_t, eat_bolus))
        ents.sort(key=lambda e: e[5] if e[0] == 'poop' else (e[4] if e[0] == 'rabbit' else ((e[2] + 42.0) if e[0] == 'fox' else e[2])))
        
        for e in ents:
            ex, ey = e[1], e[2]
            sx, sy = int(ex + ox), int(ey + oy)
            if -220 < sx < W+220 and -180 < sy < H+400:
                if e[0] == 'tree':
                    t_type, sc_t = e[3], e[4] * 1.55
                    if t_type == 1:  # Высокая мощная ель
                        pygame.draw.rect(screen, (78, 52, 34), (int(sx - 11 * sc_t), int(sy - 56 * sc_t), int(22 * sc_t), int(60 * sc_t)))
                        tiers = (
                            (80, -38, 58, (34, 78, 42)),
                            (65, -80, 56, (42, 92, 50)),
                            (50, -120, 52, (50, 106, 58)),
                            (34, -158, 48, (60, 120, 66)),
                        )
                        for w_t, y_t, h_t, col_t in tiers:
                            pts_t = [
                                (sx, int(sy + (y_t - h_t) * sc_t)),
                                (int(sx - w_t * sc_t), int(sy + y_t * sc_t)),
                                (int(sx + w_t * sc_t), int(sy + y_t * sc_t)),
                            ]
                            pygame.draw.polygon(screen, col_t, pts_t)
                    elif t_type == 2:  # Высокая стройная берёза
                        pygame.draw.rect(screen, (232, 228, 220), (int(sx - 9 * sc_t), int(sy - 96 * sc_t), int(18 * sc_t), int(100 * sc_t)))
                        for by_m in (-18, -34, -50, -66, -82):
                            pygame.draw.line(screen, (45, 42, 40), (int(sx - 8 * sc_t), int(sy + by_m * sc_t)), (int(sx + 6 * sc_t), int(sy + by_m * sc_t)), max(2, int(2.8 * sc_t)))
                        pygame.draw.circle(screen, (64, 124, 50), (sx, int(sy - 124 * sc_t)), int(62 * sc_t))
                        pygame.draw.circle(screen, (78, 142, 60), (int(sx - 30 * sc_t), int(sy - 140 * sc_t)), int(46 * sc_t))
                        pygame.draw.circle(screen, (88, 152, 66), (int(sx + 28 * sc_t), int(sy - 144 * sc_t)), int(44 * sc_t))
                        pygame.draw.circle(screen, (104, 168, 76), (int(sx - 2 * sc_t), int(sy - 170 * sc_t)), int(42 * sc_t))
                    else:  # Высокий раскидистый дуб
                        pygame.draw.rect(screen, (88, 58, 36), (int(sx - 13 * sc_t), int(sy - 84 * sc_t), int(26 * sc_t), int(88 * sc_t)))
                        pygame.draw.circle(screen, (44, 88, 38), (sx, int(sy - 112 * sc_t)), int(74 * sc_t))
                        pygame.draw.circle(screen, (56, 108, 46), (int(sx - 36 * sc_t), int(sy - 126 * sc_t)), int(52 * sc_t))
                        pygame.draw.circle(screen, (64, 120, 52), (int(sx + 38 * sc_t), int(sy - 122 * sc_t)), int(50 * sc_t))
                        pygame.draw.circle(screen, (76, 136, 62), (int(sx - 18 * sc_t), int(sy - 156 * sc_t)), int(46 * sc_t))
                        pygame.draw.circle(screen, (86, 148, 70), (int(sx + 20 * sc_t), int(sy - 158 * sc_t)), int(42 * sc_t))
                elif e[0] == 'log':
                    has_mush = e[4]
                    # Крупное массивное поваленное бревно (тень уже отрисована в общем слое теней)
                    pygame.draw.rect(screen, (88, 58, 36), (sx - 66, sy - 24, 132, 28), border_radius=9)
                    pygame.draw.line(screen, (118, 82, 52), (sx - 58, sy - 18), (sx + 52, sy - 18), 4)
                    pygame.draw.line(screen, (64, 42, 26), (sx - 56, sy - 6), (sx + 48, sy - 6), 3)
                    pygame.draw.polygon(screen, (82, 54, 34), [(sx - 22, sy - 22), (sx - 10, sy - 36), (sx - 2, sy - 33), (sx - 10, sy - 22)])
                    pygame.draw.ellipse(screen, (66, 124, 52), (sx + 8, sy - 25, 32, 10))
                    pygame.draw.ellipse(screen, (176, 144, 102), (sx + 54, sy - 23, 18, 26))
                    pygame.draw.ellipse(screen, (132, 100, 66), (sx + 59, sy - 17, 9, 14), 2)
                    if has_mush:
                        for mx_o, my_o, r_m in ((-36, -26, 8), (-24, -30, 9), (-12, -25, 7)):
                            pygame.draw.rect(screen, (235, 228, 215), (sx + mx_o - 2, sy + my_o, 4, 8))
                            pygame.draw.ellipse(screen, (205, 52, 48), (sx + mx_o - r_m, sy + my_o - 5, r_m * 2, 9))
                            pygame.draw.circle(screen, (250, 245, 238), (sx + mx_o - 3, sy + my_o - 2), 1)
                            pygame.draw.circle(screen, (250, 245, 238), (sx + mx_o + 3, sy + my_o - 1), 1)
                elif e[0] == 'rock':
                    rr, rvar = e[3], e[4]
                    # Крупный валун выше лисы (перекрывает лису, если она стоит за ним)
                    rock_col = ((108, 110, 106), (128, 122, 114), (92, 100, 104))[rvar % 3]
                    rock_sh = ((78, 80, 78), (94, 88, 82), (66, 72, 76))[rvar % 3]
                    pygame.draw.ellipse(screen, rock_sh, (sx - rr, sy - int(rr * 1.45), rr * 2, int(rr * 1.65)))
                    pygame.draw.ellipse(screen, rock_col, (sx - rr + 2, sy - int(rr * 1.45), rr * 2 - 4, int(rr * 1.50)))
                    pygame.draw.ellipse(screen, (168, 166, 154), (sx - int(rr * 0.55), sy - int(rr * 1.32), int(rr * 1.1), max(6, int(rr * 0.55))))
                elif e[0] == 'bush':
                    b_cnt, b_type = e[3], e[4]
                    rustle = int(math.sin(t_play * 18.0 + ex) * 2) if (len(e) > 5 and e[5]) else 0
                    sx_b = sx + rustle
                    # Пышный куст выше лисы (перекрывает лису сзади, но лиса спереди перекрывает его)
                    pygame.draw.circle(screen, (38, 96, 44), (sx_b - 22, sy - 22), 26)
                    pygame.draw.circle(screen, (46, 114, 50), (sx_b + 22, sy - 20), 24)
                    pygame.draw.circle(screen, (52, 124, 54), (sx_b, sy - 34), 32)
                    pygame.draw.circle(screen, (66, 140, 62), (sx_b - 12, sy - 42), 22)
                    pygame.draw.circle(screen, (74, 150, 68), (sx_b + 14, sy - 38), 20)
                    if b_cnt > 0:
                        b_cols = ((210, 44, 52), (58, 76, 168), (235, 142, 34))
                        b_col = b_cols[b_type % 3]
                        b_spots = ((-18, -28), (6, -46), (22, -22), (-4, -24), (12, -34))
                        for bxoff, byoff in b_spots[:b_cnt]:
                            pygame.draw.circle(screen, b_col, (sx_b + bxoff, sy + byoff), 4)
                            pygame.draw.circle(screen, (255, 235, 220), (sx_b + bxoff - 1, sy + byoff - 1), 1)
                elif e[0] == 'poop':
                    _draw_poop_pile_entity(
                        screen, ex, ey, sx, sy,
                        e[3], e[4] if len(e) > 4 else 10.0, e[6] if len(e) > 6 else {},
                        fox_facing, t_play, chill_f, cold_mult, night_f
                    )

                elif e[0] == 'rabbit':
                    r = e[3]
                    speed_r = math.hypot(r.vx, r.vy)
                    if speed_r > 4.0:
                        scared = (math.hypot(r.x - fox_x, r.y - fox_y) < 185) and (not fox_sleeping)
                        hop_freq = 3.6 if scared else 2.15
                        hop_cycle = (t_play * hop_freq + r.tint * 0.73 + (r.x + r.y) * 0.005) % 1.0
                        h = math.sin((hop_cycle / 0.58) * math.pi) ** 0.75 if hop_cycle < 0.58 else 0.0
                        stand = False
                    else:
                        h = 0.0
                        stand = getattr(r, "stand_up", False)

                    if r.sprite_r is not None:
                        spr = r.sprite_r if r.facing == 1 else r.sprite_l
                        hop_y = int(h * 14)
                        screen.blit(spr, (sx - spr.get_width()//2, sy - spr.get_height() + 8 - hop_y))
                    else:
                        draw_rabbit(sx, sy, facing=r.facing, hop=h, tint=r.tint, stand_up=stand)

                elif e[0] == 'fox':
                    ep_t = e[7] if len(e) > 7 else -1.0
                    ep_bol = e[8] if len(e) > 8 else 1.0
                    if fox_squat_timer > 0:
                        fox_anim = 'pooped_sit'
                    elif e[4]:
                        fox_anim = 'walk'
                    elif fox_sleeping and ep_t < 0.0 and eat_berry_t < 0.0:
                        fox_anim = 'sleep_idle'
                    elif fox_idle_timer > 3.5 and ep_t < 0.0 and eat_berry_t < 0.0:
                        fox_anim = 'sit_idle'
                    else:
                        fox_anim = 'idle'
                    draw_fox(sx, sy, 1.2, facing=fox_facing, mouth=e[3],
                             squat=1.0 if fox_squat_timer > 0 else 0.0,
                             is_moving=e[4], peeing=e[5], drinking=e[6],
                             eat_berry_t=eat_berry_t, eat_berry_type=eat_berry_type,
                             eat_prey_t=ep_t, eat_bolus=ep_bol,
                             anim_state=fox_anim,
                             urine_conc=globals().get("urine_conc", 0.45),
                             chill=chill_f)

                    # В первые 0.36 сек кролик подтягивается в раскрытую пасть и исчезает внутри до смыкания челюстей
                    prey_a = globals().get("eating_prey_anim")
                    if prey_a is not None and 0.0 <= prey_a["t"] < 0.36:
                        pull_p = prey_a["t"] / 0.36
                        ease_p = pull_p * pull_p * (3.0 - 2.0 * pull_p)
                        mouth_wx = fox_x + fox_facing * 64.0
                        mouth_wy = fox_y - 24.0
                        cur_wx = prey_a["start_x"] + (mouth_wx - prey_a["start_x"]) * ease_p
                        cur_wy = prey_a["start_y"] + (mouth_wy - prey_a["start_y"]) * ease_p - math.sin(pull_p * math.pi) * 14.0
                        rsx, rsy = int(cur_wx + ox), int(cur_wy + oy)
                        sc_pull = max(0.32, 1.0 - 0.68 * (pull_p ** 1.3))
                        tilt_pull = -fox_facing * (28.0 * pull_p)
                        if prey_a.get("sprite_r") is not None:
                            spr_p = prey_a["sprite_r"] if fox_facing == 1 else prey_a["sprite_l"]
                            sw = max(4, int(spr_p.get_width() * sc_pull))
                            sh = max(4, int(spr_p.get_height() * sc_pull))
                            rot_p = pygame.transform.rotate(pygame.transform.smoothscale(spr_p, (sw, sh)), tilt_pull)
                            screen.blit(rot_p, (rsx - rot_p.get_width() // 2, rsy - rot_p.get_height() // 2))
                        else:
                            tmp_r = pygame.Surface((int(72 * sc_pull), int(72 * sc_pull)), pygame.SRCALPHA)
                            old_scr = config.screen
                            import sprites as _spr_mod
                            _spr_mod.screen = tmp_r
                            draw_rabbit(tmp_r.get_width() // 2, int(tmp_r.get_height() * 0.72),
                                        facing=fox_facing, scale=sc_pull, hop=0.35 * (1.0 - pull_p),
                                        tint=prey_a.get("tint", 0), digest=0.0)
                            _spr_mod.screen = old_scr
                            rot_p = pygame.transform.rotate(tmp_r, tilt_pull)
                            screen.blit(rot_p, (rsx - rot_p.get_width() // 2, rsy - rot_p.get_height() // 2))

        trigger_hook("on_draw_world", screen, ox, oy)
        draw_day_night_atmosphere(ox, oy, is_moving)
        hold_b_now = math.sin(((eat_berry_t - 0.92) / 0.73) * math.pi) if 0.92 <= eat_berry_t < 1.65 else 0.0
        hold_p_now = math.sin(((eat_prey_t - 1.38) / 1.27) * math.pi) if 1.38 <= eat_prey_t < 2.65 else 0.0
        breath_hold_now = min(1.0, max(hold_b_now, hold_p_now) * 1.45)
        can_steam_eat = (eat_prey_t < 0.0 or eat_prey_t >= 1.38) and (eat_berry_t < 0.0 or eat_berry_t >= 0.92)
        if can_steam_eat:
            if fox_squat_timer > 0:
                cur_fox_anim = 'pooped_sit'
            elif is_moving:
                cur_fox_anim = 'walk'
            elif fox_sleeping and eat_prey_t < 0.0 and eat_berry_t < 0.0:
                cur_fox_anim = 'sleep_idle'
            elif fox_idle_timer > 3.5 and eat_prey_t < 0.0 and eat_berry_t < 0.0:
                cur_fox_anim = 'sit_idle'
            else:
                cur_fox_anim = 'idle'
            from sprites import draw_fox_breath_steam
            draw_fox_breath_steam(int(fox_x + ox), int(fox_y + oy), 1.2, facing=fox_facing, anim_state=cur_fox_anim, chill=chill_f, drinking=is_drinking, breath_hold=breath_hold_now)
  
    else:
        if organ_layer in ('all', 'digestive'):
            draw_mesentery()
        draw_organs(organ_layer)
        
        idx = 1 if feed_camera == 1 else 4 if feed_camera == 2 else 12 if feed_camera == 3 else 29
        
        show_urinary = organ_layer in ('all', 'urinary')
        show_tract = organ_layer in ('all', 'digestive')
        
        # === ЛОГИКА СЛОЕВ ===
        if urinary_front:
            if show_tract:
                draw_world_layers(idx, override_layer=intestine_toggle if feed_camera==3 else None,
                                  dim_all=True, show_front=feed_front_visible, show_back=feed_back_visible)
            if show_urinary:
                draw_urinary_system(is_front=True)
        else:
            if show_urinary:
                draw_urinary_system(is_front=False)
            if show_tract:
                draw_world_layers(idx, override_layer=intestine_toggle if feed_camera==3 else None,
                                  show_front=feed_front_visible, show_back=feed_back_visible)
        
        if feed_front_visible and show_tract:
            if feed_camera == 1:
                swallowing = any(r.state == 'mouth' and r.s < CUM[1] for r in feed_rabbits)
                jaw_anim = (0.5 + 0.5 * math.sin(t_play * 10.0)) * 0.45 if swallowing else 0.0
                draw_mouth_details(jaw_open=jaw_anim, show_throat_ring=False, dim=urinary_front, layer='back')
                draw_cardia_sphincter(view='throat', dim=urinary_front)
            elif feed_camera == 2:
                draw_cardia_sphincter(view='stomach', dim=urinary_front)
                draw_pylorus_sphincter(view='stomach', dim=urinary_front)
            elif feed_camera == 3 and intestine_toggle == 'si':
                draw_acid_pool()
                draw_pylorus_sphincter(view='intestine', dim=urinary_front)
                draw_ileocecal_sphincter(view='si', dim=urinary_front)
            elif feed_camera == 3 and intestine_toggle == 'li':
                draw_ileocecal_sphincter(view='li', dim=urinary_front)
                draw_anal_sphincter(view='colon', dim=urinary_front, layer='all')
            elif feed_camera == 4:
                draw_anal_sphincter(view='rectum', dim=urinary_front, layer='back')
                
            for r in feed_rabbits:
                if (feed_camera == 1 and r.state == 'mouth') or \
                   (feed_camera == 2 and r.state == 'stomach') or \
                   (feed_camera == 3 and r.state == 'intestine') or \
                   (feed_camera == 4 and r.state == 'rectum'):
                    
                    def _smooth_mouth_pt(s_val):
                        bend_s = CUM[1]
                        if abs(s_val - bend_s) < 65.0:
                            u = (s_val - (bend_s - 65.0)) / 130.0
                            p_a = path_point(bend_s - 65.0)
                            p_b = path_point(bend_s)
                            p_c = path_point(bend_s + 65.0)
                            return p_a * ((1.0 - u) ** 2) + p_b * (2.0 * (1.0 - u) * u) + p_c * (u * u)
                        return path_point(s_val)

                    p = _smooth_mouth_pt(r.s) if r.state == 'mouth' else path_point(r.s)
                    if r.state == 'stomach':
                        p.x += r.stomach_dx
                        p.y += r.stomach_dy
                    sx, sy = w2s(p.x, p.y)

                    b_tp = getattr(r, "berry_type", None)
                    if r.state == 'mouth':
                        if b_tp is not None:
                            b_cols = ((210, 44, 52), (58, 76, 168), (235, 142, 34))
                            b_col = b_cols[int(b_tp) % 3]
                            br_m = max(3, wr(6.5))
                            pygame.draw.circle(screen, (48, 16, 20), (sx, sy), br_m + max(1, wr(1.5)))
                            pygame.draw.circle(screen, b_col, (sx, sy), br_m)
                            pygame.draw.circle(screen, (255, 235, 225), (sx - max(1, br_m // 3), sy - max(1, br_m // 3)), max(1, br_m // 3))
                        else:
                            p_prev = _smooth_mouth_pt(max(0.0, r.s - 10.0))
                            p_next = _smooth_mouth_pt(min(TOTAL, r.s + 10.0))
                            ang_deg = math.degrees(math.atan2(p_next.y - p_prev.y, p_next.x - p_prev.x))
                            tilt = -ang_deg * 0.72 if r.facing == 1 else (180.0 - ang_deg) * 0.72
                            tilt = max(-68.0, min(68.0, tilt))

                            dist_c = abs(r.s - S_CARD)
                            squeeze_m = 1.0 - 0.22 * math.exp(-(dist_c * dist_c) / 900.0)
                            sc_m = 0.72 * zoom

                            if r.sprite_r is not None:
                                spr = r.sprite_r if r.facing == 1 else r.sprite_l
                                sw = max(4, int(spr.get_width() * sc_m * (1.0 + 0.14 * (1.0 - squeeze_m))))
                                sh = max(4, int(spr.get_height() * sc_m * squeeze_m))
                                scaled = pygame.transform.smoothscale(spr, (sw, sh))
                                rot = pygame.transform.rotate(scaled, tilt)
                                screen.blit(rot, (sx - rot.get_width() // 2, sy - rot.get_height() // 2))
                            else:
                                tmp = pygame.Surface((int(68 * sc_m), int(68 * sc_m)), pygame.SRCALPHA)
                                old_scr = config.screen
                                import sprites as _spr_mod
                                _spr_mod.screen = tmp
                                draw_rabbit(tmp.get_width() // 2, int(tmp.get_height() * 0.72),
                                            facing=r.facing, scale=sc_m, hop=0.0, tint=r.tint, digest=0.0)
                                _spr_mod.screen = old_scr
                                if squeeze_m < 0.99:
                                    nw = max(4, int(tmp.get_width() * (1.0 + 0.16 * (1.0 - squeeze_m))))
                                    nh = max(4, int(tmp.get_height() * squeeze_m))
                                    tmp = pygame.transform.smoothscale(tmp, (nw, nh))
                                rot = pygame.transform.rotate(tmp, tilt)
                                screen.blit(rot, (sx - rot.get_width() // 2, sy - rot.get_height() // 2))
                            
                    elif r.state == 'stomach':
                        d = max(0.0, min(1.0, r.digest))
                        if b_tp is not None:
                            b_cols = ((210, 44, 52), (58, 76, 168), (235, 142, 34))
                            b_col = b_cols[int(b_tp) % 3]
                            # Ягода плавно уменьшается и растворяется в желудочном соке
                            shrink_b = max(0.15, 1.0 - 0.78 * d)
                            br_s = max(2, wr(7.0 * shrink_b))
                            cur_col = _mix_rgb(b_col, (165, 130, 68), d * 0.75)
                            pygame.draw.circle(screen, (52, 20, 22), (sx, sy), br_s + max(1, wr(1.2)))
                            pygame.draw.circle(screen, cur_col, (sx, sy), br_s)
                            if d < 0.65 and br_s >= 3:
                                pygame.draw.circle(screen, (255, 235, 225),
                                                   (sx - max(1, br_s // 3), sy - max(1, br_s // 3)),
                                                   max(1, br_s // 3))
                        elif d < 0.72:
                            if r.sprite_r is not None:
                                spr = r.sprite_r if r.facing == 1 else r.sprite_l
                                sc = 0.76 * (1.0 - 0.28 * d) * zoom
                                sw = max(4, int(spr.get_width() * sc))
                                sh = max(4, int(spr.get_height() * sc))
                                scaled = pygame.transform.smoothscale(spr, (sw, sh))
                                tinted = scaled.copy()
                                red_val = max(80, int(255 - 175 * (d / 0.72)))
                                tinted.fill((255, red_val, red_val), special_flags=pygame.BLEND_RGBA_MULT)
                                screen.blit(tinted, (sx - sw//2, sy - sh//2))
                            else:
                                rabbit_scale = 0.76 * (1.0 - 0.28 * d) * zoom
                                st_hop = max(0.0, min(1.0, -r.vy / 85.0)) if d < 0.65 else 0.0
                                draw_rabbit(sx, sy, facing=r.facing, scale=rabbit_scale,
                                            hop=st_hop, tint=r.tint, digest=d / 0.72)
                        else:
                            q = min(1.0, (d-0.72)/0.28)
                            # Сгусток сжимается и проваливается строго внутрь отверстия сфинктера.
                            shrink = max(0.0, 1.0 - 0.92 * q)
                            body_w = max(1, wr(17 * shrink))
                            body_h = max(1, wr(10 * shrink))
                            if body_w > 1:
                                pygame.draw.ellipse(screen, (83, 25, 32),
                                                     (sx-body_w-2, sy-body_h-2, 2*body_w+4, 2*body_h+4))
                                pygame.draw.ellipse(screen, (190+int(25*q), 65-int(15*q), 67-int(18*q)),
                                                     (sx-body_w, sy-body_h, 2*body_w, 2*body_h))
                            for k in range(3):
                                ox = int(((k - 1) * 6) * wr(1 - q) * shrink)
                                oy = int(((k % 2) * 3) * wr(1 - q) * shrink)
                                rr = max(1, wr((3.5 + (k % 2)) * shrink))
                                if shrink > 0.08:
                                    pygame.draw.ellipse(screen, (211, 105, 83), (sx + ox - rr, sy + oy - rr, rr * 2, rr * 2))

                    elif r.state == 'intestine':
                        # Определяем отдел по координате сгустка и затемняем его,
                        # если сейчас он скрыт переключателем тонкой/толстой кишки.
                        in_si = r.s < S_ILEO
                        is_dim = (feed_camera == 3) and (
                            (in_si and intestine_toggle == 'li') or
                            (not in_si and intestine_toggle == 'si')
                        )
                        c_out = (68, 54, 32) if is_dim else (151, 119, 70)
                        c_in = (88, 70, 40) if is_dim else (194, 157, 88)
                        pygame.draw.ellipse(screen, c_out, (sx-wr(8), sy-wr(5), wr(16), wr(10)))
                        pygame.draw.ellipse(screen, c_in, (sx-wr(6), sy-wr(3), wr(12), wr(6)))
                    elif r.state == 'rectum':
                        is_dim_r = (feed_camera == 3 and intestine_toggle == 'si')
                        diet_cur = globals().get("rectum_diet", {})
                        lump_out, lump_base, lump_hi = _get_rectum_lump_colors(diet_cur)

                        if is_dim_r:
                            lump_out, lump_base, lump_hi = shade(lump_out, 0.45), shade(lump_base, 0.45), shade(lump_hi, 0.45)

                        merge_f = max(0.0, min(1.0, 1.0 - r.digest))
                        rx_l = wr(15 + 6 * merge_f)
                        ry_l = wr(14 - 4 * merge_f)
                        pygame.draw.ellipse(screen, lump_out, (sx - rx_l - wr(2), sy - ry_l - wr(2), (rx_l + wr(2)) * 2, (ry_l + wr(2)) * 2))
                        pygame.draw.ellipse(screen, lump_base, (sx - rx_l, sy - ry_l, rx_l * 2, ry_l * 2))
                        pygame.draw.ellipse(screen, lump_hi, (sx - int(rx_l * 0.5), sy - int(ry_l * 0.55), rx_l, int(ry_l * 0.6)))
            if feed_camera == 1:
                swallowing = any(r.state == 'mouth' and r.s < CUM[1] for r in feed_rabbits)
                jaw_anim = (0.5 + 0.5 * math.sin(t_play * 10.0)) * 0.45 if swallowing else 0.0
                draw_mouth_details(jaw_open=jaw_anim, show_throat_ring=False, dim=urinary_front, layer='front')
                        
            if feed_camera == 2:
                draw_acid_pool()

            if feed_camera == 4 and rectum_fill > 0.01:
                squat_t = globals().get("fox_squat_timer", 0.0)
                diet = globals().get("rectum_diet_pooping", {}) if squat_t > 0.0 else globals().get("rectum_diet", {})
                orig_fill = max(rectum_fill, globals().get("rectum_fill_start", rectum_fill)) if squat_t > 0.0 else rectum_fill
                _draw_rectum_stool_column(
                    screen, rectum_fill, squat_t, orig_fill, diet, feed_rabbits,
                    _get_anal_open_amount(), t_play, w2s, wr, path_point, CUM, SEGS, SEGLEN, S_ANUS, TOTAL
                )

            if feed_camera == 4:
                draw_anal_sphincter(view='rectum', dim=urinary_front, layer='front')

    # === Кнопки и UI ===
    if feed_camera == 0:
        can_poop = rectum_fill > 0.05
        hovered = can_poop and POOP_BTN.collidepoint(pygame.mouse.get_pos())
        if not can_poop:
            btn_col, border_col, text_col = (70, 55, 40), (110, 90, 70), (160, 140, 120)
        elif hovered:
            btn_col, border_col, text_col = (220, 150, 80), (255, 230, 140), (255, 255, 255)
        else:
            btn_col, border_col, text_col = (180, 120, 60), (255, 220, 120), (255, 255, 255)
        pygame.draw.rect(screen, btn_col, POOP_BTN, border_radius=10)
        pygame.draw.rect(screen, border_col, POOP_BTN, 3, border_radius=10)
        btn_text = F.render(tr("btn_poop"), True, text_col)
        draw_clock_hud()
        if globals().get("show_minimap", True):
            draw_minimap_hud()
        screen.blit(btn_text, (POOP_BTN.centerx - btn_text.get_width()//2,
                               POOP_BTN.centery - btn_text.get_height()//2))
                               
    if feed_camera == 3:
        hovered = LAYER_BTN.collidepoint(pygame.mouse.get_pos())
        btn_col = (100, 100, 100) if not urinary_front else (150, 50, 50)
        border_col = (200, 200, 200) if not urinary_front else (255, 100, 100)
        if hovered:
            btn_col = (120, 120, 120) if not urinary_front else (180, 70, 70)
            border_col = (255, 255, 255)
            
        pygame.draw.rect(screen, btn_col, LAYER_BTN, border_radius=10)
        pygame.draw.rect(screen, border_col, LAYER_BTN, 3, border_radius=10)
        text = tr("btn_layer_intestine") if not urinary_front else tr("btn_layer_urinary")
        btn_text = FS.render(text, True, (255, 255, 255))
        screen.blit(btn_text, (LAYER_BTN.centerx - btn_text.get_width()//2,
                               LAYER_BTN.centery - btn_text.get_height()//2))

    if feed_camera != 0:
        pygame.draw.rect(screen, (85, 95, 115), ORGAN_BTN, border_radius=10)
        pygame.draw.rect(screen, (205, 215, 230), ORGAN_BTN, 2, border_radius=10)
        layer_names = {
            'all': tr('layer_all'), 'digestive': tr('layer_digestive'),
            'thoracic': tr('layer_thoracic'), 'urinary': tr('layer_urinary'),
            'off': tr('layer_off')
        }
        organ_text = FS.render(tr("btn_organs", layer=layer_names[organ_layer]), True, (255,255,255))
        screen.blit(organ_text, (ORGAN_BTN.centerx-organ_text.get_width()//2,
                                 ORGAN_BTN.centery-organ_text.get_height()//2))
        for rect, label, enabled in (
            (FRONT_BTN, tr("btn_front", state=tr("state_on") if feed_front_visible else tr("state_off")), feed_front_visible),
            (BACK_BTN, tr("btn_back", state=tr("state_on") if feed_back_visible else tr("state_off")), feed_back_visible)):
            pygame.draw.rect(screen, (65, 105, 85) if enabled else (75, 55, 60), rect, border_radius=8)
            pygame.draw.rect(screen, (190, 235, 205) if enabled else (170, 135, 140), rect, 2, border_radius=8)
            txt = FS.render(label, True, (255,255,255))
            screen.blit(txt, (rect.centerx-txt.get_width()//2, rect.centery-txt.get_height()//2))
        if config.SHOW_HINTS:
            hint = FS.render(tr("hint_cam_controls"), True, (245,225,190))
            screen.blit(hint, (20, 92))


    bar_x, bar_y, bar_w, bar_h = 20, H - 60, 300, 30
    pygame.draw.rect(screen, (40, 20, 20), (bar_x, bar_y, bar_w, bar_h))
    pygame.draw.rect(screen, (200, 160, 80), (bar_x+4, bar_y+4, int((bar_w-8)*rectum_fill), bar_h-8))
    pygame.draw.rect(screen, (255, 220, 200), (bar_x, bar_y, bar_w, bar_h), 2)
    screen.blit(F.render(tr("ui_gut_fill", val=int(rectum_fill*100)), True, (255, 220, 200)), (bar_x, bar_y - 25))

    bar_y2 = H - 120
    pygame.draw.rect(screen, (20, 30, 50), (bar_x, bar_y2, bar_w, bar_h))
    pygame.draw.rect(screen, (80, 160, 240), (bar_x+4, bar_y2+4, int((bar_w-8)*bladder_fill), bar_h-8))
    pygame.draw.rect(screen, (220, 240, 255), (bar_x, bar_y2, bar_w, bar_h), 2)
    screen.blit(F.render(tr("ui_bladder", val=int(bladder_fill*100)), True, (220, 240, 255)), (bar_x, bar_y2 - 25))
    
    cam_names = [tr("cam_0"), tr("cam_1"), tr("cam_2"), tr("cam_3"), tr("cam_4")]
    screen.blit(F.render(tr("ui_camera", cam=cam_names[feed_camera]), True, (255, 255, 255)), (20, 20))
    
    if config.SHOW_HINTS:
        if feed_camera == 0:
            screen.blit(F.render(tr("hint_feed_outside"), True, (255, 255, 255)), (20, 60))
            
            near_water = False
            snout_x_w = fox_x + fox_facing * 72.0
            snout_y_w = fox_y + 42.0
            body_y_w = fox_y + 36.0
            for wx, wy, rx, ry in water_puddles:
                d_snout_w = ((snout_x_w - wx) / max(1.0, rx)) ** 2 + ((snout_y_w - wy) / max(1.0, ry)) ** 2
                d_body_w = ((fox_x - wx) / max(1.0, rx)) ** 2 + ((body_y_w - wy) / max(1.0, ry)) ** 2
                if d_snout_w <= 1.06 and d_snout_w < d_body_w:
                    near_water = True
                    break
            mouth_busy = any(r.state == 'mouth' and r.s < CUM[1] for r in feed_rabbits)
            near_rabbit = (not mouth_busy) and any(r.state == 'outside' and math.hypot(r.x - fox_x, r.y - fox_y) < 68.0 for r in feed_rabbits)
            head_x_b = fox_x + fox_facing * 44
            head_y_b = fox_y + 18
            near_berry = any(len(b) >= 4 and b[2] > 0 and math.hypot(head_x_b - b[0], head_y_b - b[1]) < 48 for b in globals().get("bushes", []))
            if not mouth_busy:
                if near_rabbit:
                    screen.blit(F.render(tr("hint_eat_rabbit"), True, (255, 210, 130)), (20, 90))
                elif near_water:
                    screen.blit(F.render(tr("hint_drink"), True, (120, 200, 255)), (20, 90))
                elif near_berry:
                    screen.blit(F.render(tr("hint_eat_berry"), True, (255, 165, 175)), (20, 90))
                
            if bladder_fill > 0.1:
                screen.blit(F.render(tr("hint_pee"), True, (240, 240, 100)), (20, 120))
                
        elif feed_camera == 3:
            screen.blit(F.render(tr("hint_feed_intestine"), True, (255, 255, 255)), (20, 60))
        
    if MSG_T > 0:
        s = F.render(MSG, True, (255, 255, 160))
        screen.blit(s, (W/2 - s.get_width()/2, 160))

    trigger_hook("on_draw_ui", screen)

def draw_mouth_details(jaw_open=0.0, show_throat_ring=False, dim=False, layer='all'):
    """Анатомический разрез пасти и глотки лисы (по эндоскопическим фото псовых: арка мягкого нёба, лепесток надгортанника, черпаловидные хрящи и вход в пищевод)."""
    mx, my, mr, _ = PATH[0]
    jaw_drop = jaw_open * 42.0
    out_c = (25, 5, 10) if dim else (42, 12, 16)

    def _c(rgb):
        return shade(rgb, 0.45) if dim else rgb

    swallowing = False
    swallow_prog = 0.0
    if state == 'feed':
        for r in feed_rabbits:
            if r.state == 'mouth' and r.s < CUM[2] + 35:
                swallowing = True
                b_sc = _food_bolus_scale(r)
                d_g = abs(r.s - CUM[1])
                swallow_prog = max(swallow_prog, b_sc * math.exp(-(d_g * d_g) / 6500.0))
    elif state == 'play' and tongue_pos is not None and t_play >= TONGUE_T and not swallowed:
        swallowing = True
        d_g = abs(track_s - CUM[1])
        swallow_prog = max(0.35, math.exp(-(d_g * d_g) / 6500.0))

    swallow_f = swallow_prog * (0.85 + 0.15 * math.sin(t_play * 10.0)) if swallowing else 0.0
    # Лёгкое дыхательное раскрытие голосовой щели в покое
    glottis_breath = (0.35 + 0.65 * (0.5 + 0.5 * math.sin(t_play * 1.6))) * (1.0 - swallow_f)

    p1_x, p1_y, p1_r, _ = PATH[1]   # (560, 210, 50)
    p2_x, p2_y, p2_r, _ = PATH[2]   # (610, 420, 42)
    gx, gy = p1_x, p1_y

    dx_e, dy_e = p2_x - p1_x, p2_y - p1_y
    len_e = math.hypot(dx_e, dy_e) or 1.0
    r_nx, r_ny = dy_e / len_e, -dx_e / len_e

    def _eso_wall_pt(t_seg, side):
        cx = p1_x + dx_e * t_seg
        cy = p1_y + dy_e * t_seg
        base_r = p1_r + (p2_r - p1_r) * t_seg
        r_cur = base_r * _eso_r_mod(CUM[1] + t_seg * SEGLEN[1])
        rim_pad = 4.5 / max(0.5, zoom)
        return w2s(cx + side * r_nx * (r_cur + rim_pad), cy + side * r_ny * (r_cur + rim_pad)), r_cur

    (j_r0, eso_r0) = _eso_wall_pt(0.00,  1.0)
    (j_r1, _)      = _eso_wall_pt(0.10,  1.0)
    (j_r2, _)      = _eso_wall_pt(0.20,  1.0)
    (j_l2, _)      = _eso_wall_pt(0.20, -1.0)
    (j_l1, _)      = _eso_wall_pt(0.10, -1.0)
    (j_l0, _)      = _eso_wall_pt(0.00, -1.0)
    pharynx_expand = eso_r0 - p1_r

    # === ЗАДНИЙ СЛОЙ ===
    if layer in ('all', 'back'):
        upper_jaw_pts = [
            w2s(mx - 124, my + 12),
            w2s(mx - 138, my - 4),
            w2s(mx - 116, my - 66),
            w2s(mx - 36,  my - 96),
            w2s(mx + 56,  my - 86 - pharynx_expand * 0.45),
            j_r0, j_r1, j_r2,
        ]
        lower_jaw_pts = [
            j_l2, j_l1, j_l0,
            w2s(mx + 42,  my + 58 + jaw_drop * 0.2 + pharynx_expand * 0.25),
            w2s(mx - 8,   my + 74 + jaw_drop * 0.55),
            w2s(mx - 82,  my + 68 + jaw_drop * 0.85),
            w2s(mx - 126, my + 48 + jaw_drop),
            w2s(mx - 114, my + 28 + jaw_drop),
            w2s(mx - 38,  my + 22 + jaw_drop * 0.42),
        ]
        outer_poly = upper_jaw_pts + lower_jaw_pts
        pygame.draw.polygon(screen, _c((118, 30, 42)), outer_poly)
        pygame.draw.lines(screen, out_c, False, upper_jaw_pts, max(4, wr(8)))
        pygame.draw.lines(screen, out_c, False, lower_jaw_pts + [upper_jaw_pts[0]], max(4, wr(8)))

        # Тёмно-пигментированная кайма губ
        pygame.draw.lines(screen, _c((44, 24, 28)), False, [
            w2s(mx - 134, my + 2),
            w2s(mx - 88,  my - 8),
            w2s(mx - 36,  my + 18 + jaw_drop * 0.42),
            w2s(mx - 88,  my + 44 + jaw_drop * 0.85),
            w2s(mx - 124, my + 44 + jaw_drop),
        ], max(3, wr(5)))

        # 2. Внутренняя полость рта и верхний канал пищевода
        cavity_poly = [
            w2s(mx - 116, my + 6),
            w2s(mx - 90,  my - 50),
            w2s(mx - 30,  my - 72),
            w2s(mx + 46,  my - 64 - pharynx_expand * 0.4),
            w2s(gx + r_nx * max(6.0, eso_r0 - 9.0), gy + r_ny * max(6.0, eso_r0 - 9.0)),
            w2s(gx - r_nx * max(6.0, eso_r0 - 9.0), gy - r_ny * max(6.0, eso_r0 - 9.0)),
            w2s(mx + 38,  my + 44 + jaw_drop * 0.25),
            w2s(mx - 18,  my + 50 + jaw_drop * 0.6),
            w2s(mx - 106, my + 34 + jaw_drop * 0.92),
            w2s(mx - 44,  my + 20 + jaw_drop * 0.42),
        ]
        pygame.draw.polygon(screen, _c((76, 22, 32)), cavity_poly)
        # 3. Ребристые поперечные складки твёрдого нёба (rugae palatinae)
        for k in range(8):
            frac = k / 7.0
            rx_p = mx - 96 + frac * 116
            ry_p = my - 22 - math.sin((0.15 + frac * 0.78) * math.pi) * 44
            px_r, py_r = w2s(rx_p, ry_p)
            pygame.draw.arc(screen, _c((52, 14, 22)),
                            (px_r - wr(9), py_r - wr(6), wr(18), wr(16)), 0.15, 3.0, max(2, wr(3.5)))
            if not dim:
                pygame.draw.arc(screen, (148, 64, 76),
                                (px_r - wr(7), py_r - wr(4), wr(14), wr(12)), 0.25, 2.9, max(1, wr(2)))

        sp_lift = swallow_f * 14.0
        sp_pts = [
            w2s(mx + 38, my - 66),
            w2s(mx + 74, my - 54 - sp_lift * 0.5),
            w2s(gx + 14 + pharynx_expand * 0.5, gy - 24 - sp_lift),
            w2s(gx + 18 + pharynx_expand * 0.5, gy - 36 - sp_lift * 0.4),
            w2s(mx + 56, my - 78),
        ]
        pygame.draw.polygon(screen, _c((156, 48, 62)), sp_pts)
        pygame.draw.lines(screen, out_c, False, sp_pts[:3], max(2, wr(3)))
        # 5. Нежно-розовый язык с центральной бороздкой
        swallow_wave = math.sin(t_play * 9.0) * 10.0 if swallow_f > 0 else 0.0
        root_lift = swallow_f * 14.0
        t_base_y = my + 32 + jaw_drop * 0.80
        tongue_top = [
            w2s(mx - 102, t_base_y + 3),
            w2s(mx - 66,  t_base_y - 13 - swallow_wave * 0.35),
            w2s(mx - 14,  t_base_y - 17 + swallow_wave * 0.45 - root_lift * 0.4),
            w2s(mx + 36,  t_base_y - 12 - swallow_wave * 0.35 - root_lift),
            w2s(gx - 46,  gy + 16 - root_lift * 0.6),
        ]
        tongue_bot = [
            w2s(gx - 38,  gy + 30 - root_lift * 0.4),
            w2s(mx + 24,  t_base_y + 23),
            w2s(mx - 54,  t_base_y + 23),
            w2s(mx - 98,  t_base_y + 12),
        ]
        pygame.draw.polygon(screen, _c((168, 62, 82)), tongue_top + tongue_bot)
        pygame.draw.polygon(screen, _c((234, 118, 138)),
                            [(pt[0], pt[1] + wr(2)) for pt in tongue_top] + tongue_bot)
        if not dim:
            pygame.draw.lines(screen, (250, 158, 174), False,
                              [(pt[0], pt[1] + wr(5)) for pt in tongue_top[:-1]], max(2, wr(5)))
            pygame.draw.lines(screen, (176, 68, 88), False,
                              [(pt[0], pt[1] + wr(10)) for pt in tongue_top[:-1]], max(1, wr(2)))
        pygame.draw.lines(screen, out_c, False, tongue_top, max(2, wr(3)))

        # Слизь и блестящие капли слюны внутри новой пасти (привязаны к нёбу, щеке и языку)
        c_mucus = _c((235, 140, 140))
        for cx, cy, ox, oy, rad, r, t, idx in MUCUS:
            if idx != 0:
                continue
            # Переводим случайные параметры (t, ox, oy) в координаты новой полости рта
            u = 0.08 + 0.84 * t                      # от передней части пасти (0.08) к зеву глотки (0.92)
            v = 0.5 + 0.5 * (oy / 0.75)              # 0.0 = верхнее нёбо, 1.0 = язык/дно пасти
            mx_p = (mx - 104) + u * (gx - (mx - 104) - 18)

            # Верхняя граница (свод твёрдого и мягкого нёба)
            arch_h = math.sin(min(1.0, u * 1.05) * math.pi) * 48.0
            y_roof = my - 16.0 - arch_h + u * (gy - my + 4.0)

            # Нижняя граница (поверхность подвижного языка, с отступом от переднего края)
            y_floor = (my + 16.0 + jaw_drop * 0.72) * (1.0 - u) + (gy + 10.0 - root_lift * 0.5) * u
            y_floor -= math.sin(u * math.pi) * 14.0

            my_p = y_roof + (y_floor - y_roof) * max(0.08, min(0.92, v))
            pos_m = w2s(mx_p, my_p)
            rm = max(1, wr(r * 0.85))
            pygame.draw.circle(screen, c_mucus, pos_m, rm)
            if not dim and rm >= 2:
                pygame.draw.circle(screen, (255, 225, 225),
                                   (pos_m[0] - max(1, rm // 3), pos_m[1] - max(1, rm // 3)),
                                   max(1, rm // 3))

    # === ПЕРЕДНИЙ СЛОЙ ===
    if layer in ('all', 'front'):
        if jaw_open > 0.05 and not dim:
            sal_surf = pygame.Surface((W, H), pygame.SRCALPHA)
            sal_alpha = int(min(145, jaw_open * 260))
            for sx_w, w_s in ((mx - 88, 2), (mx - 44, 3), (mx - 2, 2)):
                p_top = w2s(sx_w, my - 40)
                p_bot = w2s(sx_w + 6, my + 24 + jaw_drop * 0.72)
                sag = int(math.sin(t_play * 4.5 + sx_w * 0.05) * wr(4))
                mid = ((p_top[0] + p_bot[0]) // 2 + sag, (p_top[1] + p_bot[1]) // 2)
                pygame.draw.lines(sal_surf, (225, 242, 255, sal_alpha), False, [p_top, mid, p_bot], max(1, wr(w_s)))
                pygame.draw.circle(sal_surf, (240, 250, 255, min(255, sal_alpha + 40)), mid, max(1, wr(w_s)))
            screen.blit(sal_surf, (0, 0))

        upper_teeth = [
            (mx - 118, my + 4,  5,  13, 1),
            (mx - 98,  my - 12, 10, 39, 5),
            (mx - 66,  my - 32, 7,  16, 2),
            (mx - 44,  my - 44, 9,  21, 1),
            (mx - 18,  my - 54, 14, 26, 0),
            (mx + 12,  my - 56, 10, 16, -1),
        ]
        for idx_t, (tx_w, ty_w, tw, th, slant) in enumerate(upper_teeth):
            gum_p = w2s(tx_w, ty_w - 2)
            pygame.draw.ellipse(screen, _c((196, 68, 82)),
                                (gum_p[0] - wr(tw + 2), gum_p[1] - wr(5), wr((tw + 2) * 2), wr(11)))
            p1 = w2s(tx_w - tw * 0.75, ty_w)
            p2 = w2s(tx_w + tw * 0.75, ty_w)
            tip = w2s(tx_w + slant, ty_w + th)
            mid_b = w2s(tx_w + slant * 0.3, ty_w)
            pygame.draw.polygon(screen, _c((250, 246, 236)), [p1, p2, tip])
            pygame.draw.polygon(screen, _c((218, 210, 194)), [mid_b, p2, tip])
            if idx_t >= 4 and not dim:
                pygame.draw.line(screen, (95, 78, 66), p1, p2, max(2, wr(3)))
            pygame.draw.lines(screen, out_c, False, [p1, tip, p2], max(1, wr(2)))

        lower_teeth = [
            (mx - 110, my + 34 + jaw_drop * 0.96, 5,  12, 1),
            (mx - 90,  my + 37 + jaw_drop * 0.90, 9,  35, 3),
            (mx - 60,  my + 43 + jaw_drop * 0.80, 7,  15, 1),
            (mx - 36,  my + 47 + jaw_drop * 0.70, 9,  19, 0),
            (mx - 10,  my + 49 + jaw_drop * 0.58, 13, 24, -1),
        ]
        for idx_t, (tx_w, ty_w, tw, th, slant) in enumerate(lower_teeth):
            gum_p = w2s(tx_w, ty_w + 2)
            pygame.draw.ellipse(screen, _c((196, 68, 82)),
                                (gum_p[0] - wr(tw + 2), gum_p[1] - wr(5), wr((tw + 2) * 2), wr(11)))
            p1 = w2s(tx_w - tw * 0.75, ty_w)
            p2 = w2s(tx_w + tw * 0.75, ty_w)
            tip = w2s(tx_w + slant, ty_w - th)
            mid_b = w2s(tx_w + slant * 0.3, ty_w)
            pygame.draw.polygon(screen, _c((250, 246, 236)), [p1, p2, tip])
            pygame.draw.polygon(screen, _c((218, 210, 194)), [mid_b, p2, tip])
            if idx_t >= 4 and not dim:
                pygame.draw.line(screen, (95, 78, 66), p1, p2, max(2, wr(3)))
            pygame.draw.lines(screen, out_c, False, [p1, tip, p2], max(1, wr(2)))


    # 7. Пульсирующий ориентир зева глотки (для режима побега)
    if show_throat_ring and layer in ('all', 'front'):
        gp = path_point(S_ESO - 12)
        pulse_r = 34 - int(5 * math.sin(t_play * 5.0)) if t_play < TONGUE_T else 38
        pygame.draw.circle(screen, (130, 35, 48), w2s(gp.x, gp.y), wr(pulse_r + 4))
        pygame.draw.circle(screen, (220, 110, 130), w2s(gp.x, gp.y), wr(pulse_r))
        pygame.draw.circle(screen, (150, 60, 80), w2s(gp.x, gp.y), wr(pulse_r), 4)

@_bound_state
def draw_play():
    _update_shake()
    screen.fill((25,5,10))
    draw_mesentery()
    draw_urinary_system()
    draw_organs()
    draw_world_layers(track_idx)

    jaw_open = 0.0
    for st, tg, cl in CHEWS:
        if st <= t_play < st + tg:
            jaw_open = max(jaw_open, (t_play - st) / tg)
        elif st + tg <= t_play < st + tg + cl:
            jaw_open = max(jaw_open, 1.0 - (t_play - (st + tg)) / cl)

    draw_mouth_details(jaw_open=jaw_open, show_throat_ring=False)
    score,i,cx,cy,d,lim,t = locate(player.x, player.y, track_idx, stomach_squeeze, intestine_wave, tract_focus_s); zone = PATH[i][3]
    s_now = CUM[i] + t*SEGLEN[i]
    draw_acid_pool()
    draw_cardia_sphincter(view='stomach')
    draw_pylorus_sphincter(view='stomach')
    draw_ileocecal_sphincter(view='si')
    draw_gates()
    ex = PATH[-1]; pul = 6*math.sin(t_play*6)
    pygame.draw.circle(screen,(255,230,120), w2s(ex[0],ex[1]), wr(30+pul), 5)
    for p in particles: pygame.draw.circle(screen,p[5],w2s(p[0],p[1]),wr(4))
    px_s, py_s = w2s(player.x, player.y)
    pvel = globals().get("player_vel", pygame.Vector2(0, 0))
    vy_stretch = min(0.24, abs(pvel.y) / 1400.0)
    sq_x = 1.0 - vy_stretch * 0.5 + (0.14 if d >= lim - 1.5 and pvel.y > 40 else 0.0)
    sq_y = 1.0 + vy_stretch - (0.14 if d >= lim - 1.5 and pvel.y > 40 else 0.0)
    look_d = 1 if pvel.x >= -15 else -1
    draw_player_blob(px_s, py_s, wr(PLAYER_R), squash_x=sq_x, squash_y=sq_y, look_dir=look_d)
    pygame.draw.rect(screen,(60,10,15),(20,20,220,22))
    pygame.draw.rect(screen,(220,60,60),(22,22,int(216*max(0,hp)/100),18))
    label = get_zone_name(zone)
    sub = sub_name(zone, s_now)
    if sub: label += " · " + sub
    screen.blit(F.render(tr("msg_zone", zone=label), True, (255,220,200)), (20,50))
    screen.blit(FS.render(tr("ui_mode", mode=("SOFT" if MODE=='soft' else "HARD")), True, (200,170,170)), (20,80))
    if MSG_T > 0:
        s = F.render(MSG,True,(255,255,160)); screen.blit(s,(W/2-s.get_width()/2,90))
    if config.SHOW_HINTS and t_play < 9:
        screen.blit(F.render(tr("hint_wasd"),True,(200,200,200)),(20,H-40))

@_bound_state
def draw_chyme():
    _update_shake()
    screen.fill((25,5,10))
    draw_mesentery()
    draw_urinary_system()
    draw_organs()
    idx = zone_idx_at(chyme_s)
    draw_world_layers(idx)
    draw_acid_pool()
    draw_cardia_sphincter(view='stomach')
    draw_pylorus_sphincter(view='stomach')
    draw_ileocecal_sphincter(view='si')
    draw_gates_chyme()
    for p in particles: pygame.draw.circle(screen,p[5],w2s(p[0],p[1]),wr(4))
    name = draw_chyme_blob()
    pygame.draw.rect(screen,(60,10,15),(20,20,220,22))
    pygame.draw.rect(screen,(200,160,80),(22,22,int(216*min(1,chyme_s/TOTAL)),18))
    screen.blit(F.render(tr("ui_digestion", val=int(100*chyme_s/TOTAL)), True, (255,220,200)), (20,50))
    zone = PATH[idx][3]
    screen.blit(F.render(tr("msg_zone", zone=get_zone_name(zone)), True, (255,220,200)), (20,80))
    screen.blit(FS.render(name, True, (230,200,150)), (20,108))
    if zone == 'stomach' and not chyme_released:
        screen.blit(FS.render(tr("ui_remnant", val=int(chyme_digest*100)), True, (255,230,120)), (20,132))

    # Кнопка пропуска этапа переваривания в кишечнике
    mpos = pygame.mouse.get_pos()
    hovered = SKIP_CHYME_BTN.collidepoint(mpos)
    pygame.draw.rect(screen, (95, 55, 45) if hovered else (65, 35, 30), SKIP_CHYME_BTN, border_radius=10)
    pygame.draw.rect(screen, (255, 220, 140) if hovered else (190, 145, 110), SKIP_CHYME_BTN, 2, border_radius=10)
    skip_txt = FS.render(tr("btn_skip"), True, (255, 240, 210))
    screen.blit(skip_txt, (SKIP_CHYME_BTN.centerx - skip_txt.get_width()//2,
                           SKIP_CHYME_BTN.centery - skip_txt.get_height()//2))
    
    if MSG_T > 0:
        s = F.render(MSG,True,(255,255,160)); screen.blit(s,(W/2-s.get_width()/2,90))

@_bound_state
def draw_poop():
    t = poop_t
    screen.fill((120, 180, 230))
    pygame.draw.rect(screen, (90, 160, 80), (0, 470, W, 250))

    if   t < 1.0: squat = 0.0
    elif t < 4.0: squat = min(1.0, t - 1.0)
    elif t < 5.0: squat = max(0.0, 1.0 - (t - 4.0))
    else:         squat = 0.0

    strain = 1.0 if 2.0 <= t < 4.0 else 0.0
    FSX = 1.45
    moving_away = t > 5.0
    fx = 800 - (0 if not moving_away else min(190, (t - 5.0) * 130))
    fy = 498

    # Точка строго под тазом / основанием хвоста лисы
    pile_x   = 800 + int(41 * FSX)
    ground_y = fy + int(39 * FSX)
    diet_cut = globals().get("rectum_diet", {})
    _draw_poop_cutscene_pile(screen, t, fy, FSX, pile_x, ground_y, diet_cut)

    draw_fox(fx, fy, FSX, facing=-1, mouth=0.0, squat=squat, strain=strain)

    if   t < 1.0: msg = tr("poop_1")
    elif t < 2.0: msg = tr("poop_2")
    elif t < 4.0: msg = tr("poop_3")
    elif t < 5.0: msg = tr("poop_4")
    else:         msg = ""
    if msg:
        screen.blit(F.render(msg, True, (255, 255, 255)), (30, 30))

    if t > 5.5:
        s = FMID.render(tr("poop_done_title"), True, (255, 255, 120))
        screen.blit(s, (W / 2 - s.get_width() / 2, 120))
        screen.blit(F.render(tr("poop_done_sub"), True, (255, 255, 255)), (W / 2 - 260, 190))
        screen.blit(F.render(tr("hint_restart"), True, (220, 220, 220)), (20, H - 40))

@_bound_state
def draw_end(win):
    if win:
        screen.fill((120,180,230)); pygame.draw.rect(screen,(90,160,80),(0,470,W,250))
        draw_fox(880, 500, 1.0, facing=-1, mouth=0.0)
        q = min(win_t, 1.2)
        px = 960 + q*150; py = 500 - math.sin(min(q/1.2,1)*math.pi)*150
        draw_player_blob(px, py - 16, 16)
        s = FBIG.render(tr("win_title"),True,(255,255,120)); screen.blit(s,(W/2-s.get_width()/2,140))
        screen.blit(F.render(tr("win_sub"),True,(255,255,255)),(W/2-320,240))
    else:
        screen.fill((60,8,14))
        s = FBIG.render(tr("dead_title"),True,(255,120,120)); screen.blit(s,(W/2-s.get_width()/2,260))
    screen.blit(F.render(tr("hint_restart"),True,(220,220,220)),(20,H-40))

def get_menu_options():
    return [
        (tr("opt3_title"), [tr("opt3_l1"), tr("opt3_l2"), tr("opt3_l3")]),
        (tr("opt1_title"), [tr("opt1_l1"), tr("opt1_l2")]),
        (tr("opt2_title"), [tr("opt2_l1"), tr("opt2_l2"), tr("opt2_l3")]),
        (tr("opt4_title"), [tr("opt4_l1")])
    ]

def menu_item_rect(k):
    y_positions = (145, 280, 395, 530)
    heights     = (122, 102, 122, 82)
    return pygame.Rect(140, y_positions[k], W - 280, heights[k])

@_bound_state
def draw_menu():
    screen.fill((20, 6, 12))
    s = FBIG.render(tr("menu_title"), True, (255, 120, 60))
    screen.blit(s, (W/2 - s.get_width()/2, 22))
    s = F.render(tr("menu_sub"), True, (230, 200, 190))
    screen.blit(s, (W/2 - s.get_width()/2, 96))

    mpos = pygame.mouse.get_pos()
    opts = get_menu_options()
    for k, (title, lines) in enumerate(opts):
        rect = menu_item_rect(k)
        hovered = rect.collidepoint(mpos)
        active = (sel == k) or hovered

        bg_col = (52, 16, 26) if active else (36, 10, 18)
        border_col = (255, 220, 120) if sel == k else ((190, 130, 110) if hovered else (110, 55, 65))
        pygame.draw.rect(screen, bg_col, rect, border_radius=10)
        pygame.draw.rect(screen, border_col, rect, 3 if sel == k else 2, border_radius=10)

        pre = "> " if sel == k else "  "
        title_surf = F.render(pre + title, True, (255, 240, 200) if active else (200, 170, 160))
        screen.blit(title_surf, (rect.x + 22, rect.y + 12))

        for j, ln in enumerate(lines):
            ln_surf = FS.render(ln, True, (215, 195, 190) if active else (180, 160, 155))
            screen.blit(ln_surf, (rect.x + 48, rect.y + 44 + j * 22))

    if config.SHOW_HINTS_WARN and not config.SHOW_HINTS and menu_item_rect(0).collidepoint(mpos):
        warn_surf = FS.render(tr("menu_hints_warn"), True, (255, 225, 120))
        pad_x, pad_y = 16, 8
        wb_w = warn_surf.get_width() + pad_x * 2
        wb_h = warn_surf.get_height() + pad_y * 2
        wb_x = min(W - wb_w - 20, max(20, mpos[0] + 16))
        wb_y = max(20, mpos[1] - wb_h - 10)
        panel = pygame.Surface((wb_w, wb_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (36, 18, 22, 235), (0, 0, wb_w, wb_h), border_radius=8)
        pygame.draw.rect(panel, (255, 200, 90, 230), (0, 0, wb_w, wb_h), 2, border_radius=8)
        screen.blit(panel, (wb_x, wb_y))
        screen.blit(warn_surf, (wb_x + pad_x, wb_y + pad_y))

    ver_surf = FS.render(f"{config.GAME_VERSION} · by {config.GAME_AUTHOR}", True, (165, 145, 140))
    screen.blit(ver_surf, (24, 24))

    # Лиса в правом нижнем углу — не перекрывает карточки
    draw_fox(W - 110, H - 45, 0.72, facing=-1, mouth=0.35)
    hint_surf = FS.render(tr("menu_hint"), True, (200, 190, 185))
    screen.blit(hint_surf, (24, H - 34))

@_bound_state
def draw_settings():
    screen.fill((20, 6, 12))
    s = FBIG.render(tr("settings_title"), True, (255, 120, 60))
    screen.blit(s, (W/2 - s.get_width()/2, 60))

    mpos = pygame.mouse.get_pos()
    hints_lbl = tr("settings_hints", state=tr("state_on") if config.SHOW_HINTS else tr("state_off"))
    items = [
        (SETTINGS_LANG_RECT, tr("settings_lang")),
        (SETTINGS_HINTS_RECT, hints_lbl),
        (SETTINGS_MODS_RECT, tr("settings_mods")),
        (SETTINGS_BACK_RECT, tr("settings_back"))
    ]
    for k, (rect, label) in enumerate(items):
        hovered = rect.collidepoint(mpos)
        active = (settings_sel == k) or hovered

        bg_col = (52, 16, 26) if active else (35, 10, 18)
        border_col = (255, 220, 120) if settings_sel == k else ((190, 130, 110) if hovered else (120, 60, 70))

        pygame.draw.rect(screen, bg_col, rect, border_radius=10)
        pygame.draw.rect(screen, border_col, rect, 3 if settings_sel == k else 2, border_radius=10)
        txt = F.render(("> " if settings_sel == k else "  ") + label, True,
                       (255, 240, 200) if active else (190, 160, 150))
        screen.blit(txt, (rect.centerx - txt.get_width()//2, rect.centery - txt.get_height()//2))

    ver_surf = FS.render(f"{config.GAME_VERSION} · by {config.GAME_AUTHOR}", True, (165, 145, 140))
    screen.blit(ver_surf, (W/2 - ver_surf.get_width()//2, H - 82))

    hint = FS.render(tr("settings_hint"), True, (200, 200, 200))
    screen.blit(hint, (W/2 - hint.get_width()//2, H - 48))
