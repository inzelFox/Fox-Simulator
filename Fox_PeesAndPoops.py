import pygame
import math
import random

# Палитры помёта: (контур, основа, блик, складка, частота_сегментов, глубина_перетяжек)
STOOL_PALETTES = [
    ((38, 24, 14), (74, 46, 26), (102, 66, 38), (50, 30, 17), 13.0, 0.16),   # 0: обычный коричневый
    ((24, 16, 12), (48, 32, 22), (72, 50, 34), (34, 22, 15), 9.0, 0.09),     # 1: тёмный мягкий (вода)
    ((48, 22, 16), (92, 46, 32), (122, 66, 46), (64, 30, 20), 16.0, 0.26),   # 2: красно-бурый (мод)
    ((54, 48, 38), (98, 88, 70), (128, 116, 94), (68, 60, 48), 18.0, 0.54),  # 3: светлый кальциевый (кости)
    ((52, 18, 24), (104, 36, 46), (138, 56, 68), (72, 24, 32), 11.0, 0.12),  # 4: бордовый (брусника)
    ((26, 20, 38), (54, 42, 78), (78, 62, 108), (38, 28, 56), 11.0, 0.12),   # 5: тёмно-фиолетовый (черника)
    ((58, 34, 14), (118, 72, 28), (154, 98, 42), (82, 48, 18), 11.0, 0.12),  # 6: рыже-охристый (облепиха)
]

# Варианты мочи по концентрации (0.0 -> 1.0): от почти прозрачной водной до концентрированной янтарной
URINE_VARIANTS = [
    (0.00, (195, 225, 145), (235, 248, 195), (246, 244, 172), (255, 252, 215)),  # разбавленная (много воды)
    (0.45, (201, 176, 64),  (236, 210, 98),  (224, 191, 106), (246, 220, 150)),  # стандартная соломенная
    (0.75, (211, 156, 43),  (244, 194, 66),  (210, 156, 63),  (240, 198, 106)),  # насыщенная жёлтая
    (1.00, (220, 140, 25),  (250, 180, 40),  (198, 126, 26),  (235, 180, 70)),   # концентрированная тёмно-янтарная
]

def mix_rgb(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))

def palette_from_rgb(rgb):
    r, g, b = rgb[0], rgb[1], rgb[2]
    c_out  = (max(0, int(r * 0.48)), max(0, int(g * 0.48)), max(0, int(b * 0.48)))
    c_base = (int(r), int(g), int(b))
    c_hi   = (min(255, int(r * 1.32 + 12)), min(255, int(g * 1.32 + 12)), min(255, int(b * 1.32 + 12)))
    c_fold = (max(0, int(r * 0.65)), max(0, int(g * 0.65)), max(0, int(b * 0.65)))
    return c_out, c_base, c_hi, c_fold

COMPONENT_COLORS = {
    "rabbit":  ((38, 24, 14), (74, 46, 26),  (102, 66, 38), (50, 30, 17)),
    "bone":    ((56, 50, 40), (112, 102, 82),(144, 132, 108),(74, 66, 52)),
    "mod":     ((48, 22, 16), (92, 46, 32),  (122, 66, 46), (64, 30, 20)),
    "berry_0": ((54, 16, 22), (112, 34, 44), (148, 54, 66), (76, 22, 30)),
    "berry_1": ((24, 18, 38), (50, 38, 76),  (74, 58, 106), (36, 26, 54)),
    "berry_2": ((62, 34, 12), (126, 74, 24), (164, 102, 38),(88, 50, 16)),
    "bile":       ((46, 54, 18), (104, 118, 36),(142, 158, 56),(68, 78, 24)),
    "tar":        ((14, 12, 12), (28, 24, 24),  (48, 42, 42),  (18, 15, 15)),
    "fatty":      ((68, 44, 16), (146, 96, 34), (186, 132, 54),(98, 62, 22)),
    "green_herb": ((24, 46, 20), (48, 88, 38),  (74, 126, 58), (34, 62, 26)),
    "ochre_clay": ((82, 62, 32), (168, 132, 74),(206, 168, 104),(118, 88, 46)),
    "fur_felt":   ((58, 52, 46), (118, 108, 96),(154, 142, 128),(82, 74, 66)),
}

def compute_layer_visuals(lyr, global_water=0.0, total_rabbits=0):
    kind = lyr.get("kind", "rabbit")
    rgb = lyr.get("rgb")
    age_h = float(lyr.get("age", 0.0))
    transit_h = float(lyr.get("transit_h", 1.2))
    berry_ratio = float(lyr.get("berry_ratio", 1.0 if kind.startswith("berry_") else 0.0))
    bone_ratio = float(lyr.get("bone_ratio", 0.35 if kind == "rabbit" else 0.0))

    raw_moist = float(lyr.get("moisture", 0.45)) + global_water * 0.45 + berry_ratio * 0.22
    absorbed_transit = max(0.0, (transit_h - 0.8) * 0.14)
    absorbed_rectum = age_h * 0.16
    moist = max(0.05, min(1.0, raw_moist - absorbed_transit - absorbed_rectum))

    if rgb and len(rgb) == 3:
        pal = palette_from_rgb(rgb)
    else:
        pal = COMPONENT_COLORS.get(kind, COMPONENT_COLORS["rabbit"])
        mix_berry = lyr.get("mix_berry_kind")
        if mix_berry in COMPONENT_COLORS and kind == "rabbit":
            b_pal = COMPONENT_COLORS[mix_berry]
            pal = tuple(mix_rgb(pal[i], b_pal[i], min(0.55, berry_ratio * 0.75)) for i in range(4))

    all_cons = (
        "liquid", "soft", "normal", "dry_dark", "dry_chalk",
        "bile", "tar", "fatty", "mucus", "pellets",
        "green_berry", "ochre_clay", "foamy", "seed_crust", "fur_plug", "ribbon"
    )
    force_cons = lyr.get("consistency")
    if force_cons in all_cons:
        consistency = force_cons
        if consistency == "bile":
            return COMPONENT_COLORS["bile"], consistency, 9.0, 0.08
        if consistency == "tar":
            return COMPONENT_COLORS["tar"], consistency, 15.0, 0.28
        if consistency == "fatty":
            return COMPONENT_COLORS["fatty"], consistency, 11.0, 0.14
        if consistency == "green_berry":
            return COMPONENT_COLORS["green_herb"], consistency, 10.0, 0.11
        if consistency == "ochre_clay":
            return COMPONENT_COLORS["ochre_clay"], consistency, 12.0, 0.16
        if consistency == "fur_plug":
            return COMPONENT_COLORS["fur_felt"], consistency, 16.0, 0.34
        if consistency in ("mucus", "foamy"):
            return pal, consistency, 9.5, 0.10
        if consistency == "seed_crust":
            return tuple(mix_rgb(c, (38, 22, 24), 0.45) for c in pal), consistency, 16.0, 0.30
        if consistency == "ribbon":
            return pal, consistency, 14.0, 0.14
        if consistency == "pellets":
            return pal, consistency, 24.0, 0.72

    if kind == "bile" or (transit_h <= 0.65 and total_rabbits == 0 and berry_ratio < 0.4):
        consistency = "bile"
        seg_freq, seg_depth = 9.0, 0.08
        pal = tuple(mix_rgb(pal[i], COMPONENT_COLORS["bile"][i], 0.78) for i in range(4))
    elif berry_ratio >= 0.65 and transit_h <= 0.75 and global_water >= 0.35:
        consistency = "green_berry"
        seg_freq, seg_depth = 10.0, 0.11
        pal = tuple(mix_rgb(pal[i], COMPONENT_COLORS["green_herb"][i], 0.76) for i in range(4))
    elif berry_ratio >= 0.75 and global_water >= 0.65 and moist >= 0.65:
        consistency = "foamy"
        seg_freq, seg_depth = 9.0, 0.08
        pal = tuple(mix_rgb(c, (165, 155, 130), 0.22) for c in pal)
    elif kind == "berry_2" and 0.32 <= moist <= 0.52 and total_rabbits == 0:
        consistency = "ochre_clay"
        seg_freq, seg_depth = 12.0, 0.16
        pal = tuple(mix_rgb(pal[i], COMPONENT_COLORS["ochre_clay"][i], 0.70) for i in range(4))
    elif transit_h <= 0.75 and total_rabbits >= 2 and moist >= 0.45:
        consistency = "fatty"
        seg_freq, seg_depth = 11.0, 0.14
        pal = tuple(mix_rgb(pal[i], COMPONENT_COLORS["fatty"][i], 0.72) for i in range(4))
    elif moist >= 0.78:
        consistency = "liquid"
        seg_freq, seg_depth = 7.0, 0.05
        pal = tuple(mix_rgb(c, (36, 26, 16), 0.35) for c in pal)
    elif berry_ratio >= 0.70 and age_h >= 2.8 and moist <= 0.36:
        consistency = "seed_crust"
        seg_freq, seg_depth = 16.0, 0.30
        pal = tuple(mix_rgb(c, (38, 22, 24), 0.45) for c in pal)
    elif total_rabbits >= 3 and age_h >= 2.5 and moist <= 0.32:
        consistency = "fur_plug"
        seg_freq, seg_depth = 16.0, 0.34
        pal = tuple(mix_rgb(pal[i], COMPONENT_COLORS["fur_felt"][i], 0.78) for i in range(4))
    elif berry_ratio >= 0.75 and total_rabbits == 0 and moist >= 0.52:
        consistency = "mucus"
        seg_freq, seg_depth = 10.0, 0.12
        pal = tuple(mix_rgb(c, (58, 42, 34), 0.15) for c in pal)
    elif moist >= 0.56 or (berry_ratio >= 0.55 and moist >= 0.38):
        consistency = "soft"
        seg_freq, seg_depth = 10.0, 0.10
        pal = tuple(mix_rgb(c, (44, 30, 20), 0.18) for c in pal)
    elif moist <= 0.16 and age_h >= 3.2 and bone_ratio < 0.45 and total_rabbits < 2:
        consistency = "pellets"
        seg_freq, seg_depth = 24.0, 0.72
        pal = tuple(mix_rgb(c, (34, 24, 16), 0.45) for c in pal)
    elif moist <= 0.24 and (bone_ratio >= 0.45 or total_rabbits >= 2):
        consistency = "dry_chalk"
        seg_freq, seg_depth = 20.0, 0.56
        chalk_f = min(0.85, (0.28 - moist) * 2.5 + age_h * 0.08)
        pal = tuple(mix_rgb(pal[i], COMPONENT_COLORS["bone"][i], chalk_f) for i in range(4))
    elif age_h >= 4.8 and bone_ratio < 0.45:
        consistency = "tar"
        seg_freq, seg_depth = 15.0, 0.28
        pal = tuple(mix_rgb(pal[i], COMPONENT_COLORS["tar"][i], 0.82) for i in range(4))
    elif moist <= 0.28 or age_h >= 2.2:
        consistency = "dry_dark"
        seg_freq, seg_depth = 17.0, 0.40
        dark_f = min(0.65, (0.35 - moist) * 1.4 + age_h * 0.09)
        pal = tuple(mix_rgb(pal[i], (26, 17, 11), dark_f) for i in range(4))
    else:
        consistency = "normal"
        seg_freq, seg_depth = 13.0, 0.18

    return pal, consistency, seg_freq, seg_depth

def get_stool_layer_profiles(diet):
    r_cnt = diet.get("rabbits", 0) + diet.get("mod_prey", 0)
    w_amt = float(diet.get("water", 0.0))
    layers = diet.get("layers", [])

    if "custom_color" in diet and diet["custom_color"] and len(diet["custom_color"]) == 3:
        p = palette_from_rgb(diet["custom_color"])
        return [(p, "normal", float(diet.get("seg_freq", 13.0)), float(diet.get("seg_depth", 0.18)), [])]

    if "palette" in diet and not layers:
        sp = STOOL_PALETTES[diet["palette"] % len(STOOL_PALETTES)]
        cons = "dry_chalk" if diet["palette"] == 3 else ("soft" if diet["palette"] in (1, 4, 5, 6) else "normal")
        return [(sp[:4], cons, sp[4], sp[5], [diet.get("berry_type", 0)] if diet.get("berries", 0) > 0 else [])]

    if layers:
        profiles = []
        for lyr in layers:
            pal, cons, freq, depth = compute_layer_visuals(lyr, global_water=w_amt, total_rabbits=r_cnt)
            if "seg_freq" in diet:
                freq = float(diet["seg_freq"])
            if "seg_depth" in diet:
                depth = float(diet["seg_depth"])
            b_types = list(lyr.get("berry_types", []))
            if not b_types and lyr.get("kind", "").startswith("berry_"):
                try:
                    b_types = [int(lyr["kind"].split("_")[1]) % 3]
                except Exception:
                    b_types = [0]
            profiles.append((pal, cons, freq, depth, b_types))
        return profiles

    synth = {
        "kind": "mod" if diet.get("mod_prey", 0) > 0 else (f"berry_{diet.get('berry_type', 0) % 3}" if (diet.get("berries", 0) > 0 and r_cnt == 0) else "rabbit"),
        "age": float(diet.get("age", 0.0)),
        "moisture": 0.45 + w_amt * 0.45,
        "berry_ratio": 1.0 if (diet.get("berries", 0) > 0 and r_cnt == 0) else (0.35 if diet.get("berries", 0) > 0 else 0.0),
        "bone_ratio": 0.65 if r_cnt >= 2 else (0.35 if r_cnt == 1 else 0.0),
    }
    pal, cons, freq, depth = compute_layer_visuals(synth, global_water=w_amt, total_rabbits=r_cnt)
    b_types = [diet.get("berry_type", 0) % 3] if diet.get("berries", 0) > 0 else []
    return [(pal, cons, freq, depth, b_types)]

def sample_stool_profile(profiles, frac):
    n = len(profiles)
    if n == 1:
        return profiles[0]
    pos = max(0.0, min(1.0, frac)) * (n - 1)
    idx = min(n - 2, int(pos))
    local_t = pos - idx
    blend = max(0.0, min(1.0, (local_t - 0.30) / 0.40))
    p0, c0, f0, d0, b0 = profiles[idx]
    p1, c1, f1, d1, b1 = profiles[idx + 1]
    pal = tuple(mix_rgb(p0[c], p1[c], blend) for c in range(4))
    cons = c1 if blend >= 0.5 else c0
    freq = f0 + (f1 - f0) * blend
    depth = d0 + (d1 - d0) * blend
    b_all = list(dict.fromkeys(b0 + b1))
    return pal, cons, freq, depth, b_all

def get_two_tone_stool(diet):
    profs = get_stool_layer_profiles(diet)
    p_old = profs[0][0]
    p_new = profs[-1][0]
    avg_freq = sum(pr[2] for pr in profs) / len(profs)
    avg_depth = sum(pr[3] for pr in profs) / len(profs)
    return p_old, p_new, avg_freq, avg_depth

def get_rectum_lump_colors(diet_cur):
    custom_c = diet_cur.get("custom_color")
    w_cur = diet_cur.get("water", 0.0)
    r_cur = diet_cur.get("rabbits", 0) + diet_cur.get("mod_prey", 0)
    if custom_c and len(custom_c) == 3:
        out_c, base_c, hi_c, _ = palette_from_rgb(custom_c)
        return out_c, base_c, hi_c
    if diet_cur.get("mod_prey", 0) > 0:
        return (48, 22, 16), (92, 46, 32), (122, 66, 46)
    if diet_cur.get("berries", 0) > 0 and r_cur == 0:
        p = STOOL_PALETTES[4 + (diet_cur.get("berry_type", 0) % 3)]
        return p[0], p[1], p[2]
    if r_cur >= 2:
        return (54, 48, 38), (98, 88, 70), (128, 116, 94)
    if w_cur > 0.55:
        return (24, 16, 12), (48, 32, 22), (72, 50, 34)
    return (36, 22, 14), (68, 42, 24), (94, 62, 38)

def get_urine_colors(conc):
    c = max(0.0, min(1.0, float(conc)))
    for i in range(len(URINE_VARIANTS) - 1):
        c0, po0, pi0, sc0, sh0 = URINE_VARIANTS[i]
        c1, po1, pi1, sc1, sh1 = URINE_VARIANTS[i + 1]
        if c0 <= c <= c1:
            t = (c - c0) / max(0.001, c1 - c0)
            return (
                mix_rgb(po0, po1, t),
                mix_rgb(pi0, pi1, t),
                mix_rgb(sc0, sc1, t),
                mix_rgb(sh0, sh1, t),
            )
    _, po, pi, sc, sh = URINE_VARIANTS[-1]
    return po, pi, sc, sh

def _stool_shape_offset(shape_type, t, sc, consistency="normal", explicit_shape=False):
    eff_shape = shape_type
    if not explicit_shape:
        if consistency in ("liquid", "bile", "foamy"):
            eff_shape = 8
        elif consistency == "pellets":
            eff_shape = 7
        elif consistency == "ribbon":
            eff_shape = 9
        elif consistency in ("soft", "mucus", "fatty", "green_berry", "ochre_clay", "seed_crust") and shape_type not in (3, 4, 5):
            eff_shape = 3
        elif consistency == "dry_chalk" and shape_type not in (1, 5, 6):
            eff_shape = 1

    if eff_shape == 8:
        ang = t * math.tau * 1.35
        rad = (3.5 + 8.5 * math.sqrt(t)) * sc
        lx = math.cos(ang) * rad * 1.35 + math.sin(t * 11.0) * 2.2 * sc
        ly = math.sin(ang) * rad * 0.65
        return lx, ly
    if eff_shape == 7:
        idx_p = int(t * 7.99)
        ang_p = idx_p * 2.35
        rad_p = (3.0 + (idx_p % 4) * 3.2) * sc
        return math.cos(ang_p) * rad_p * 1.3, math.sin(ang_p) * rad_p * 0.65
    if eff_shape == 9:
        return (t - 0.48) * 34.0 * sc, math.sin(t * math.pi * 2.6) * 3.2 * sc
    if eff_shape == 4:
        ang = -math.pi * 0.85 + t * math.pi * 1.55
        return math.cos(ang) * 13.0 * sc, math.sin(ang) * 7.2 * sc
    if eff_shape == 5:
        ang = t * math.tau * 1.15
        lx = (math.cos(ang) * 10.5 + math.cos(ang * 2.0) * 3.5) * sc
        ly = (math.sin(ang) * 5.6 + math.sin(ang * 2.0) * 2.2) * sc
        return lx, ly
    if eff_shape == 6:
        seg_id = int(t * 3.99)
        gap_shift = (seg_id - 1.5) * 3.2 * sc
        lx = (t - 0.48) * 26.0 * sc + gap_shift
        ly = math.sin(seg_id * 1.9 + t * 5.0) * 3.6 * sc
        return lx, ly
    if eff_shape == 3:
        lx = (t - 0.45) * 24.0 * sc + math.sin(t * 9.5) * 2.1 * sc
        ly = math.sin(t * math.pi * 1.6) * 3.8 * sc - (t * 3.2 * sc)
        return lx, ly
    if eff_shape == 1:
        ang = -0.5 + t * 3.8
        lx = math.cos(ang) * (10.5 - 3.5 * t) * sc
        ly = math.sin(ang) * (7.5 - 2.0 * t) * sc * 0.75
        return lx, ly
    if eff_shape == 2:
        return (t - 0.45) * 26.0 * sc, math.sin(t * math.pi * 2.1) * 4.8 * sc
    arc_h = 5.4 if consistency == "dry_dark" else 4.5
    return (t - 0.45) * 28.0 * sc, math.sin(t * math.pi) * arc_h * sc
def draw_urine_piles(screen, urine_piles, ox, oy, t_play, chill_f, cold_mult, screen_w, screen_h):
    for u in urine_piles:
        ux, uy, ur = u[0], u[1], u[2]
        age = u[3] if len(u) > 3 else 0.0
        conc = u[4] if len(u) > 4 else 0.5
        sx_u, sy_u = int(ux + ox), int(uy + oy)
        if -60 < sx_u < screen_w + 60 and -60 < sy_u < screen_h + 60:
            fade = max(0.2, min(1.0, ur / 15.0))
            p_out, p_in, _, _ = get_urine_colors(conc)
            c1 = tuple(int(ch * fade) for ch in p_out)
            c2 = tuple(int(ch * fade) for ch in p_in)
            pygame.draw.ellipse(screen, c1, (int(sx_u - ur), int(sy_u - ur / 2), int(ur * 2), int(ur)))
            pygame.draw.ellipse(screen, c2, (int(sx_u - ur / 2), int(sy_u - ur / 4), int(ur), int(ur / 2)))

            cool_dur = 0.11 + 0.18 * chill_f
            if age < cool_dur:
                warmth = (1.0 - (age / cool_dur)) ** 1.6
                u_steam_a = int(max(0, min(115, warmth * 68 * cold_mult)))
                if u_steam_a > 4:
                    st_surf = pygame.Surface((36, 38), pygame.SRCALPHA)
                    for s_i in range(2):
                        st_p = (t_play * 0.75 + s_i * 0.5 + ux * 0.01) % 1.0
                        st_x = 18 + int(math.sin(t_play * 2.6 + s_i * 2.1 + ux) * 4 * st_p)
                        st_y = 34 - int(st_p * 24)
                        a_cur = int(u_steam_a * math.sin(st_p * math.pi))
                        pygame.draw.circle(st_surf, (235, 240, 235, a_cur),
                                           (st_x, st_y), max(2, int(2.5 + st_p * 2.8)))
                    screen.blit(st_surf, (sx_u - 18, sy_u - 36))

def draw_poop_shadows(screen, poop_piles, ox, oy, screen_w, screen_h):
    for p in poop_piles:
        px_w, py_w, psize = p[0], p[1], p[2]
        p_age = p[3] if len(p) > 3 else 10.0
        diet_sh = p[4] if (len(p) > 4 and isinstance(p[4], dict)) else {}
        crumble_sh = max(0.0, min(1.0, (p_age - 15.0) / 9.0))
        if crumble_sh >= 1.0:
            continue
        sx_p, sy_p = int(px_w + ox), int(py_w + oy)
        if -80 < sx_p < screen_w + 80 and -80 < sy_p < screen_h + 80:
            grow_sh = max(0.05, min(1.0, p_age / 1.55))
            sc_sh = (0.60 + 0.34 * psize) * (1.0 - 0.35 * crumble_sh)
            rng_sh = random.Random(int(px_w * 97 + py_w * 193))
            sh_type = diet_sh.get("shape", rng_sh.randint(0, 6))
            flip_sh = -1 if rng_sh.random() < 0.5 else 1
            ang_sh = rng_sh.uniform(-0.35, 0.35)
            ca_s, sa_s = math.cos(ang_sh), math.sin(ang_sh)
            profs_sh = get_stool_layer_profiles(diet_sh)
            sh_surf = pygame.Surface((160, 120), pygame.SRCALPHA)
            for k in range(31):
                if sh_type == 6 and (k in (7, 8, 15, 16, 23, 24)):
                    continue
                if crumble_sh > 0.25 and ((k * 7 + sh_type) % 5) < int(crumble_sh * 4.5):
                    continue
                t_s = k / 30.0
                t_sp = t_s * 0.72
                if grow_sh < t_sp:
                    continue
                fp = min(1.0, (grow_sh - t_sp) / 0.28)
                _, cons_sh, _, _, _ = sample_stool_profile(profs_sh, t_s)
                lx, ly = _stool_shape_offset(sh_type, t_s, sc_sh, consistency=cons_sh, explicit_shape=("shape" in diet_sh))
                lx *= flip_sh
                rx_s = lx * ca_s - ly * sa_s
                r_mult = 1.25 if cons_sh == "liquid" else (0.90 if cons_sh in ("dry_dark", "dry_chalk") else 1.0)
                r_sh = max(1, int(4.1 * sc_sh * 0.85 * r_mult))
                pygame.draw.circle(sh_surf, (0, 0, 0, 68),
                                   (int(80 + rx_s), int(60 + 2.2 * sc_sh)),
                                   int(r_sh * fp) + 1)
            screen.blit(sh_surf, (sx_p - 80, sy_p - 60))
def draw_poop_pile_entity(screen, ex, ey, sx, sy, psize, age, diet, fox_facing, t_play, chill_f, cold_mult, night_f):
    grow = max(0.05, min(1.0, age / 1.55))
    squash = 1.0 + (0.14 * math.sin((age - 1.4) * 14.0) * math.exp(-(age - 1.4) * 4.5) if age > 1.4 else 0.0)

    profiles = get_stool_layer_profiles(diet)
    dom_cons = profiles[0][1]
    bleach_start = 2.5 if dom_cons == "dry_chalk" else 4.0
    bleach = max(0.0, min(1.0, (age - bleach_start) / 10.0))
    crumble = max(0.0, min(1.0, (age - 15.0) / 9.0))
    if crumble >= 1.0:
        return

    sc = (0.60 + 0.34 * psize) * (1.0 - 0.35 * crumble)
    rng = random.Random(int(ex * 97 + ey * 193))
    shape_type = diet.get("shape", rng.randint(0, 6))
    flip = -1 if rng.random() < 0.5 else 1
    ang_rot = rng.uniform(-0.35, 0.35)
    ca, sa = math.cos(ang_rot), math.sin(ang_rot)

    bleach_targets = ((135, 135, 135), (218, 218, 218), (244, 244, 244), (175, 175, 175))
    total_steps = 30
    pts = []
    base_thick = 4.1 * sc * squash

    exit_off_x = -fox_facing * 2.0 * sc
    exit_off_y = -9.0 * sc

    for k in range(total_steps + 1):
        if shape_type == 6 and (k in (7, 8, 15, 16, 23, 24)):
            continue
        t = k / total_steps
        t_spawn = t * 0.72
        if grow < t_spawn:
            continue

        fall_p = min(1.0, (grow - t_spawn) / 0.28)
        fall_ease = fall_p * fall_p

        pal_k, cons_k, seg_freq, seg_depth, b_types_k = sample_stool_profile(profiles, t)
        pal_k = tuple(mix_rgb(pal_k[c], bleach_targets[c], bleach) for c in range(4))

        lx, ly = _stool_shape_offset(shape_type, t, sc, consistency=cons_k, explicit_shape=("shape" in diet))
        lx *= flip
        target_rx = lx * ca - ly * sa
        target_ry = lx * sa + ly * ca

        cur_rx = exit_off_x + (target_rx - exit_off_x) * fall_p
        cur_ry = exit_off_y + (target_ry - exit_off_y) * fall_ease

        if cons_k == "pellets" and (k % 4 == 3):
            continue
        if cons_k in ("liquid", "bile", "foamy"):
            taper = 1.18 - 0.35 * t
            lump = 0.92 + 0.08 * math.sin(t * 11.0)
        elif cons_k in ("soft", "mucus", "fatty", "green_berry", "ochre_clay"):
            taper = 1.05 - 0.28 * (t ** 1.3)
            lump = 0.90 + 0.10 * math.sin(t * 14.0)
        elif cons_k == "ribbon":
            taper = 0.78
            lump = 0.94 + 0.06 * math.sin(t * 12.0)
        elif cons_k == "pellets":
            taper = 0.82
            lump = 0.85 + 0.25 * math.sin((k % 4) * 1.1)
        else:
            if t < 0.14:
                taper = 0.62 + 0.38 * (t / 0.14)
            elif t < 0.58:
                taper = 1.0 - 0.10 * ((t - 0.14) / 0.44)
            else:
                rem = (t - 0.58) / 0.42
                taper = 0.90 * (max(0.0, 1.0 - rem) ** 1.15)
            wave_l = abs(math.sin(t * seg_freq * math.pi)) ** 0.7
            lump = (1.0 - seg_depth * 0.65) + (seg_depth * 0.65) * wave_l

        thick_mult = 0.88 if cons_k in ("dry_dark", "dry_chalk", "tar") else (1.06 if cons_k == "fur_plug" else 1.0)
        r_pt = max(1, int(base_thick * thick_mult * taper * lump))
        pts.append((int(sx + cur_rx), int(sy + cur_ry), r_pt, t, pal_k, cons_k, b_types_k))

    for k, (px_i, py_i, r_pt, _, pal_k, _, _) in enumerate(pts):
        if crumble > 0.25 and ((k * 7 + shape_type) % 5) < int(crumble * 4.5):
            continue
        pygame.draw.circle(screen, pal_k[0], (px_i, py_i), r_pt + 1)

    for k, (px_i, py_i, r_pt, _, pal_k, _, _) in enumerate(pts):
        if crumble > 0.25 and ((k * 7 + shape_type) % 5) < int(crumble * 4.5):
            continue
        pygame.draw.circle(screen, pal_k[1], (px_i, py_i), r_pt)

    has_fur = diet.get("rabbits", 0) > 0
    seed_palette = ((235, 110, 115), (140, 150, 230), (245, 185, 75))
    for k, (px_i, py_i, r_pt, t, pal_k, cons_k, b_types_k) in enumerate(pts):
        seg_broken = crumble > 0.25 and ((k * 7 + shape_type) % 5) < int(crumble * 4.5)
        if seg_broken:
            dust_rng = random.Random(int(ex * 31 + ey * 17 + k * 13))
            for _ in range(2):
                dx_d = dust_rng.randint(-int(7 * sc), int(7 * sc))
                dy_d = dust_rng.randint(-int(3 * sc), int(4 * sc))
                screen.set_at((px_i + dx_d, py_i + dy_d), (228, 224, 214))
            continue

        if r_pt >= 2:
            c_hi_k = pal_k[2]
            c_fold_k = pal_k[3]
            fold_nodes = (6, 11, 16, 21, 25) if cons_k in ("dry_dark", "dry_chalk") else (8, 15, 21)
            if cons_k != "liquid" and k in fold_nodes:
                pygame.draw.circle(screen, c_fold_k, (px_i, py_i), r_pt)
            bx_o = rng.randint(-1, 1)
            hi_r_mult = 0.68 if cons_k in ("liquid", "bile", "soft", "mucus", "fatty") else 0.48
            pygame.draw.circle(screen, c_hi_k,
                               (px_i + bx_o, py_i - max(1, int(r_pt * 0.45))),
                               max(1, int(r_pt * hi_r_mult)))
            if cons_k == "mucus":
                pygame.draw.circle(screen, (238, 224, 210),
                                   (px_i - 1, py_i - max(1, int(r_pt * 0.52))),
                                   max(1, int(r_pt * 0.34)))
            if cons_k == "foamy" and k % 2 == 0:
                bx_f = px_i + rng.randint(-r_pt // 2, r_pt // 2)
                by_f = py_i + rng.randint(-r_pt // 2, r_pt // 2)
                pygame.draw.circle(screen, (235, 228, 208), (bx_f, by_f), max(1, int(r_pt * 0.28)))
            seed_step = 1 if cons_k == "seed_crust" else 2
            if b_types_k and k % seed_step == 0 and crumble < 0.45:
                b_col_s = seed_palette[b_types_k[k % len(b_types_k)] % 3]
                sx_b = px_i + rng.randint(-r_pt // 2, r_pt // 2)
                sy_b = py_i + rng.randint(-r_pt // 2, r_pt // 2)
                screen.set_at((sx_b, sy_b), b_col_s)
                if cons_k == "seed_crust":
                    screen.set_at((sx_b + 1, sy_b), b_col_s)

            fur_step = 2 if cons_k == "fur_plug" else 6
            if (has_fur or cons_k == "fur_plug") and k % fur_step == 0 and crumble < 0.45 and cons_k not in ("liquid", "foamy"):
                fur_col = (196, 188, 176) if (bleach < 0.4 and cons_k not in ("dry_chalk", "fur_plug")) else (232, 228, 218)
                pygame.draw.line(screen, fur_col,
                                 (px_i, py_i), (px_i + rng.randint(-3, 3), py_i - rng.randint(1, 3)), 1)

            if rng.random() < 0.55 and t < 0.88:
                fx_o = rng.randint(-r_pt // 2, r_pt // 2)
                fy_o = rng.randint(-r_pt // 2, r_pt // 2)
                roll = rng.random()
                speck_col = (165, 155, 138) if roll < 0.45 else ((195, 145, 85) if roll < 0.75 else (215, 205, 185))
                screen.set_at((px_i + fx_o, py_i + fy_o), speck_col)

    poop_steam_dur = 0.30 + 0.42 * chill_f
    poop_cool_time = 2.0 + poop_steam_dur
    if age < poop_cool_time:
        warmth = 1.0 - max(0.0, (age - 2.0) / poop_steam_dur)
        steam_a = int(max(0, min(140, warmth * 85 * cold_mult)))
        steam_surf = pygame.Surface((40, 44), pygame.SRCALPHA)
        for s_i in range(2):
            st_p = (t_play * 0.85 + s_i * 0.5) % 1.0
            st_x = 20 + int(math.sin(t_play * 3.0 + s_i * 2.1 + ex) * 5 * st_p)
            st_y = 38 - int(st_p * 28)
            a_cur = int(steam_a * math.sin(st_p * math.pi))
            pygame.draw.circle(steam_surf, (235, 235, 225, a_cur),
                               (st_x, st_y), max(2, int((3 + st_p * 3) * sc)))
        screen.blit(steam_surf, (sx - 20, sy - 42))

    if age >= (2.0 + 10.0 / 60.0) and bleach < 0.55 and night_f < 0.5:
        for f_i in range(2):
            ang_f = t_play * (4.0 + f_i * 1.3) + f_i * 3.14 + ex * 0.05
            fx_m = sx + int(math.cos(ang_f) * 14 * sc)
            fy_m = sy - int(14 * sc) + int(math.sin(ang_f * 1.5) * 5 * sc)
            pygame.draw.circle(screen, (28, 26, 24), (fx_m, fy_m), 2)
def draw_rectum_stool_column(
    screen, rectum_fill, squat_t, orig_fill, diet, feed_rabbits,
    open_amt_now, t_play, w2s, wr, path_point, CUM, SEGS, SEGLEN, S_ANUS, TOTAL
):
    fill = max(0.0, min(1.0, rectum_fill))
    if fill <= 0.01:
        return

    r_cnt = diet.get("rabbits", 0) + diet.get("mod_prey", 0)
    profiles = get_stool_layer_profiles(diet)

    col_len = 18.0 + orig_fill * 135.0
    prog_poop = max(0.0, min(1.0, (2.2 - squat_t) / 2.2)) if squat_t > 0.0 else 0.0

    if squat_t > 0.0:
        s_bottom = (S_ANUS - 12.0) + prog_poop * (col_len + 54.0)
    else:
        s_bottom = (S_ANUS - 12.0) + math.sin(t_play * 2.2) * 1.8 * fill
    s_top = s_bottom - col_len

    steps = max(22, int(26 + orig_fill * 36))
    incoming_merge = max([1.0 - r.digest for r in feed_rabbits if r.state == 'rectum'], default=0.0)
    canal_limit_r = 5.5 + 22.0 * open_amt_now

    nodes = []
    for k in range(steps + 1):
        frac = k / steps
        s_cur = s_bottom + (s_top - s_bottom) * frac
        if s_cur > S_ANUS + 34.0:
            continue

        pt = path_point(min(TOTAL, s_cur))
        seg_rad = 42.0
        for idx_s in range(27, 30):
            if CUM[idx_s] <= s_cur <= CUM[idx_s + 1]:
                t_seg = (s_cur - CUM[idx_s]) / max(1.0, SEGLEN[idx_s])
                seg_rad = SEGS[idx_s][0][2] + (SEGS[idx_s][1][2] - SEGS[idx_s][0][2]) * t_seg
                break

        pal_k, cons_k, seg_freq, seg_depth, b_types_k = sample_stool_profile(profiles, frac)

        top_buildup = 1.0 + 0.18 * incoming_merge * max(0.0, (frac - 0.65) / 0.35)
        end_taper = math.sin(max(0.06, min(0.94, frac)) * math.pi) ** (0.22 if cons_k in ("liquid", "soft") else 0.34)
        wave_s = abs(math.sin(frac * (seg_freq * (0.55 + 0.55 * orig_fill)) * math.pi)) ** 0.65
        lump = (1.0 - seg_depth) + seg_depth * wave_s
        cons_w = 1.08 if cons_k == "liquid" else (1.03 if cons_k == "soft" else (0.90 if cons_k in ("dry_dark", "dry_chalk") else 1.0))
        wobble_amp = (1.2 if cons_k == "liquid" else (3.6 if cons_k in ("dry_dark", "dry_chalk") else 2.6))
        wobble_x = math.sin(frac * 8.5 + 0.4) * (wobble_amp * orig_fill) * (1.0 - 0.65 * prog_poop)
        rad_w = (seg_rad - 3.5) * (0.46 + 0.54 * orig_fill) * cons_w * end_taper * lump * top_buildup

        dist_canal = abs(s_cur - (S_ANUS + 10.0))
        if dist_canal < 34.0:
            neck_f = math.cos((dist_canal / 34.0) * (math.pi * 0.5)) ** 1.4
            target_r = min(rad_w, canal_limit_r)
            rad_w = rad_w * (1.0 - neck_f) + target_r * neck_f
            wobble_x *= (1.0 - 0.85 * neck_f)

        nodes.append((w2s(pt.x + wobble_x, pt.y), max(3, wr(rad_w)), frac, lump, pal_k, cons_k, seg_depth, b_types_k))

    for pos, r_n, _, _, pal_k, _, _, _ in nodes:
        pygame.draw.circle(screen, pal_k[0], pos, r_n + wr(2))
    for pos, r_n, _, _, pal_k, _, _, _ in nodes:
        pygame.draw.circle(screen, pal_k[1], pos, r_n)

    rng_r = random.Random(int(orig_fill * 100) + r_cnt * 17)
    seed_palette = ((235, 110, 115), (140, 150, 230), (245, 185, 75))
    for k, (pos, r_n, frac, lump, pal_k, cons_k, seg_depth, b_types_k) in enumerate(nodes):
        c_hi_f = pal_k[2]
        c_fold_f = pal_k[3]
        if r_n > 4:
            hi_scale = 0.66 if cons_k in ("liquid", "bile", "soft", "mucus", "fatty") else 0.48
            pygame.draw.circle(screen, c_hi_f,
                               (pos[0] - int(r_n * 0.25), pos[1] - int(r_n * 0.16)),
                               max(2, int(r_n * hi_scale)))
            if cons_k == "mucus":
                pygame.draw.circle(screen, (242, 226, 214),
                                   (pos[0] - int(r_n * 0.32), pos[1] - int(r_n * 0.22)),
                                   max(1, int(r_n * 0.28)))
            if cons_k == "foamy" and k % 2 == 0:
                bx_f = pos[0] + rng_r.randint(-r_n // 2, r_n // 2)
                by_f = pos[1] + rng_r.randint(-r_n // 2, r_n // 2)
                pygame.draw.circle(screen, (238, 232, 214), (bx_f, by_f), max(1, wr(1.8)))
            fur_step_r = 2 if cons_k == "fur_plug" else 4
            if (diet.get("rabbits", 0) > 0 or cons_k == "fur_plug") and k % fur_step_r == 1 and cons_k not in ("liquid", "foamy"):
                hx_r = pos[0] + rng_r.randint(-r_n // 2, r_n // 2)
                hy_r = pos[1] + rng_r.randint(-r_n // 2, r_n // 2)
                pygame.draw.line(screen, (222, 216, 206), (hx_r, hy_r), (hx_r + wr(4), hy_r - wr(2)), 1)
            seed_step_r = 1 if cons_k == "seed_crust" else 2
            if b_types_k and k % seed_step_r == 0:
                b_col_s = seed_palette[b_types_k[k % len(b_types_k)] % 3]
                sx_b = pos[0] + rng_r.randint(-r_n // 2, r_n // 2)
                sy_b = pos[1] + rng_r.randint(-r_n // 2, r_n // 2)
                pygame.draw.circle(screen, b_col_s, (sx_b, sy_b), max(1, wr(1.7)))

        if cons_k != "liquid":
            is_pinch = (seg_depth >= 0.36 and lump < (1.0 - seg_depth * 0.72))
            groove_step = 3 if cons_k in ("dry_dark", "dry_chalk") else (4 if (r_cnt >= 2 or frac > 0.65) else 5)
            if 2 < k < len(nodes) - 2 and (is_pinch or k % groove_step == 0):
                pygame.draw.arc(screen, c_fold_f,
                                (pos[0] - r_n, pos[1] - int(r_n * 0.48), r_n * 2, int(r_n * 0.96)),
                                0.15, 3.0, max(1, wr(2)))

def draw_poop_cutscene_pile(screen, t, fy, fsx, pile_x, ground_y, diet_cut):
    g = max(0.0, min(1.0, (t - 2.0) / 2.0))
    profs = get_stool_layer_profiles(diet_cut)
    c_out0, c_base0, _, _ = profs[0][0]

    if 2.0 <= t < 2.65:
        q = (t - 2.0) / 0.65
        y0 = fy + int(19 * fsx)
        yy = y0 + (ground_y - 12 - y0) * (q ** 1.3)
        pygame.draw.ellipse(screen, c_out0, (pile_x - 8, int(yy) - 6, 16, 13))
        pygame.draw.ellipse(screen, c_base0, (pile_x - 6, int(yy) - 4, 12, 9))

    if g > 0:
        max_steps = max(4, int(34 * g))
        pts = []
        for k in range(max_steps + 1):
            frac = k / 34.0
            pal_k, cons_k, _, _, b_types_k = sample_stool_profile(profs, frac)
            spread_x = 20.0 if cons_k == "liquid" else (17.0 if cons_k == "soft" else 15.0)
            height_y = 12.0 if cons_k == "liquid" else (17.0 if cons_k == "soft" else 22.0)
            lx = math.sin(frac * math.pi * 2.5) * (spread_x * (1.0 - 0.55 * frac))
            ly = -frac * height_y + math.cos(frac * math.pi * 2.5) * 2.2
            rad = max(3, int((8.5 - 4.8 * frac) * (0.55 + 0.45 * min(1.0, g * 1.4))))
            pts.append((int(pile_x + lx), int(ground_y - 3 + ly), rad, frac, pal_k, cons_k, b_types_k))

        for px_i, py_i, r_pt, _, pal_k, _, _ in pts:
            pygame.draw.circle(screen, pal_k[0], (px_i, py_i), r_pt + 2)
        for px_i, py_i, r_pt, _, pal_k, _, _ in pts:
            pygame.draw.circle(screen, pal_k[1], (px_i, py_i), r_pt)

        seed_palette = ((235, 110, 115), (140, 150, 230), (245, 185, 75))
        for k, (px_i, py_i, r_pt, frac, pal_k, cons_k, b_types_k) in enumerate(pts):
            if cons_k != "liquid" and k in (8, 17, 25):
                pygame.draw.circle(screen, pal_k[3], (px_i, py_i), r_pt)
            if r_pt >= 3:
                pygame.draw.circle(screen, pal_k[2],
                                   (px_i - max(1, r_pt // 3), py_i - max(1, r_pt // 3)),
                                   max(1, int(r_pt * 0.52)))
            if b_types_k and k % 3 == 1:
                b_col_s = seed_palette[b_types_k[k % len(b_types_k)] % 3]
                pygame.draw.circle(screen, b_col_s, (px_i + 1, py_i), 1)
            if k % 4 == 1 and frac < 0.85 and cons_k != "liquid":
                pygame.draw.line(screen, (175, 165, 148),
                                 (px_i - 2, py_i), (px_i + 3, py_i - 2), 1)

        if g > 0.45:
            bone_p = min(1.0, (g - 0.45) / 0.35)
            bx1 = pile_x + int(7 * bone_p)
            by1 = ground_y - 10
            bx2 = pile_x + int(22 * bone_p)
            by2 = ground_y - 17
            b_out = (145, 138, 126)
            b_col = (242, 236, 224)

            pygame.draw.line(screen, b_out, (bx1, by1), (bx2, by2), 6)
            pygame.draw.line(screen, b_col, (bx1, by1), (bx2, by2), 4)
            if bone_p > 0.5:
                for dx, dy in ((-1, -2), (2, 1)):
                    pygame.draw.circle(screen, b_out, (bx2 + dx, by2 + dy), 4)
                    pygame.draw.circle(screen, b_col, (bx2 + dx, by2 + dy), 3)

        if g >= 1.0:
            for k in range(2):
                ang = t * 4.2 + k * 3.14
                mx = pile_x + int(math.cos(ang) * 20)
                my = ground_y - 32 + int(math.sin(ang) * 7)
                pygame.draw.circle(screen, (30, 30, 30), (mx, my), 2)

def build_poop_diet_snapshot(rectum_diet):
    pal_id = rectum_diet.get("palette")
    berries_cnt = rectum_diet.get("berries", 0)
    r_cnt = rectum_diet.get("rabbits", 0)
    m_cnt = rectum_diet.get("mod_prey", 0)

    if pal_id is None:
        if m_cnt > 0:
            pal_id = 2
        elif berries_cnt > 0 and (r_cnt + m_cnt) == 0:
            pal_id = 4 + (rectum_diet.get("berry_type", 0) % 3)
        elif (r_cnt + m_cnt) >= 2:
            pal_id = 3
        elif rectum_diet.get("water", 0.0) > 0.55:
            pal_id = 1
        else:
            pal_id = 0

    shape_choices = {
        0: (0, 2, 4, 5),
        1: (3, 8),
        2: (2, 4, 5),
        3: (1, 5, 6),
        4: (3, 4),
        5: (3, 5),
        6: (3, 4),
    }
    chosen_shape = random.choice(shape_choices.get(pal_id, (0, 2, 4, 5)))
    diet_snap = {
        "rabbits": r_cnt,
        "mod_prey": m_cnt,
        "berries": berries_cnt,
        "berry_type": rectum_diet.get("berry_type", 0),
        "water": round(rectum_diet.get("water", 0.0), 2),
        "age": round(rectum_diet.get("age", 0.0), 2),
        "palette": pal_id,
        "shape": rectum_diet.get("shape", chosen_shape),
        "layers": [dict(l) for l in rectum_diet.get("layers", [])],
    }
    if "custom_color" in rectum_diet:
        diet_snap["custom_color"] = list(rectum_diet["custom_color"])
    if "seg_freq" in rectum_diet:
        diet_snap["seg_freq"] = rectum_diet["seg_freq"]
    if "seg_depth" in rectum_diet:
        diet_snap["seg_depth"] = rectum_diet["seg_depth"]
    return diet_snap

def get_bladder_urine_colors(conc, is_front=True):
    p_out, p_in, s_core, s_hi = get_urine_colors(conc)
    if is_front:
        return s_core, s_hi, p_in
    return (
        tuple(int(ch * 0.66) for ch in s_core),
        tuple(int(ch * 0.72) for ch in s_hi),
        tuple(int(ch * 0.78) for ch in p_in),
    )
