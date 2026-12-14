import pygame, json, os, sys, locale

_FALLBACK_LOCALES = {
    "ru": {
        "window_title": "Симулятор Лисы",
        "menu_title": "СИМУЛЯТОР ЛИСЫ",
        "menu_sub": "выбери режим игры",
        "menu_hint": "W/S или Стрелки — выбор · ENTER — начать · 1-4 — быстрый выбор",
        "opt1_title": "2) SOFT VORE — мягкий режим",
        "opt1_l1": "Побег = свобода. Смерть = экран «Тебя переварили...» и конец.",
        "opt1_l2": "Классические правила: уворачивайся, терпи и беги к выходу.",
        "opt2_title": "3) HARD VORE — жёсткий режим",
        "opt2_l1": "HP кончилось? Ты станешь ХИМУСОМ и пройдёшь весь ЖКТ лисы:",
        "opt2_l2": "желчь и сок поджелудочной изменят тебя, питательные всосутся,",
        "opt2_l3": "отходы коричневеют — и в финале лиса присядет и оставит кучку.",
        "opt3_title": "1) КОРМЛЕНИЕ ЛИСЫ — песочница",
        "opt3_l1": "Управляйте лисой (WASD), выпускайте кроликов (SPACE).",
        "opt3_l2": "Пейте воду (Q), писайте (R), какайте (E).",
        "opt3_l3": "Переключайте камеры (1-5), сброс прогресса (N). Лиса будет оставлять следы.",
        "opt4_title": "4) НАСТРОЙКИ",
        "opt4_l1": "Смена языка интерфейса (RU / EN / UK / DE / ES / FR / ZH / PL / JA / KO / TR).",
        "menu_hints_warn": "Новичок? Включи подсказки кнопок в Настройках!",
        "settings_title": "НАСТРОЙКИ",
        "settings_lang": "Язык / Language: Русский",
        "settings_hints": "Подсказки слева: {state}",
        "settings_back": "Назад в меню (ESC / M)",
        "settings_hint": "A/D, Стрелки, ENTER или клик — сменить · ESC — назад",
        "settings_mods": "Открыть папку модов",

        "zone_mouth": "Ротовая полость",
        "zone_eso": "Пищевод",
        "zone_stomach": "Желудок",
        "zone_si": "Тонкий кишечник",
        "zone_li": "Толстый кишечник",
        "zone_rectum": "Прямая кишка",
        "zone_exit": "ВЫХОД",

        "sub_throat": "глотка",
        "sub_oral": "собственно полость",
        "sub_pyloric": "пилорический канал",
        "sub_stomach_body": "тело желудка",
        "sub_duodenum": "двенадцатиперстная кишка",
        "sub_jejunum": "тощая кишка",
        "sub_ileum": "подвздошная кишка",
        "sub_cecum": "слепая кишка",
        "sub_asc_colon": "восходящая ободочная",
        "sub_trans_colon": "поперечная ободочная",
        "sub_desc_colon": "нисходящая ободочная",
        "sub_sigmoid": "сигмовидная кишка",
        "sub_ampulla": "ампула прямой кишки",
        "sub_rectum_start": "начальный отдел",

        "organ_mesentery": "Брыжейка",
        "organ_lungs": "Лёгкие",
        "organ_heart": "Сердце",
        "organ_liver": "Печень",
        "organ_gallbladder": "Желчный пузырь",
        "organ_spleen": "Селезёнка",
        "organ_pancreas": "Поджелудочная",
        "ui_bladder": "Мочевой пузырь: {val}%",

        "gate_cardia": "кардия",
        "gate_pylorus": "привратник",
        "gate_ileocecal": "илеоцекальный клапан",
        "gate_anal": "внутр. анальный сфинктер",
        "msg_gate_closed": "{name} закрыт(а)! Подожди открытия...",

        "msg_in_mouth": "ТЫ В ПАСТИ ЛИСЫ! Уворачивайся от челюстей!",
        "msg_feed_start": "WASD — лиса, SPACE — кролик, Q — пить, R — писать, E — какать",
        "msg_cant_poop": "Нечем какать — сначала покорми лису кроликами!",
        "msg_pooped": "Лиса присела и покакала!",
        "msg_chyme_swallowed": "Лиса проглотила то, что от тебя осталось... Ты теперь ХИМУС!",
        "msg_chyme_dissolved": "Ты растворился в химус! Но привратник пока закрыт...",
        "msg_stomach_contract": "Желудок СОКРАЩАЕТСЯ! Стены сжимаются!",
        "msg_jaws_open": "Челюсти раскрываются! Уходи в глотку!",
        "msg_jaws_crunch": "ХРУСТЬ! Челюсти сомкнулись — и над языком, и под ним!",
        "msg_gulp": "ГЛОТОК! Перистальтика тянет тебя вниз!",
        "msg_throat_closed": "Глотка закрыта — лиса ещё не глотает!",
        "msg_anal_hint": "Внутренний анальный сфинктер! Держи движение К выходу — копи давление!",
        "msg_anal_open": "Сфинктер расслабился! Путь к свободе открыт!",
        "msg_bile": "ЖЕЛЧЬ! Щиплет! Уходи из впрыска!",
        "msg_acid_rising": "Уровень кислоты ПОДНИМАЕТСЯ! Не задерживайся в желудке!",
        "msg_acid_burn": "КИСЛОТА! Выше из сока или пережди в пилорическом канале!",
        "msg_zone": "Зона: {zone}",
        "msg_chyme_acid": "Желудочный сок поднимается... остаток тебя переваривается в химус!",
        "msg_chyme_released": "Переваривание завершено! Привратник открылся — химус идёт дальше!",
        "msg_peeing": "Лиса метит территорию...",
        "msg_bladder_empty": "Мочевой пузырь пуст!",
        "msg_stomach_full": "Желудок полон (30/30)! Подожди, пока переварится.",

        "chyme_look_1": "химус — кислотная кашица",
        "chyme_look_2": "химус + желчь и ферменты",
        "chyme_look_3": "кашица: питательные вещества всасываются",
        "chyme_look_4": "полугустые отходы БЕЗ питательных",
        "chyme_look_5": "фекалии: коричневые, сформированы",

        "mile_bile": "ЖЁЛЧЬ из желчного пузыря! Химус окрашивается жёлто-зелёным!",
        "mile_panc": "СОК ПОДЖЕЛУДОЧНОЙ! Ферменты доедают последние остатки...",
        "mile_absorb": "Ворсинки тонкой кишки всасывают питательные вещества...",
        "mile_li": "Толстый кишечник: непереваренные отходы без питательных. Вода всасывается...",
        "mile_brown": "Отходы уплотняются и коричневеют...",
        "mile_rectum": "Прямая кишка: кал сформирован. Лиса чувствует тяжесть...",

        "intro_stalk": "Лиса крадётся к тебе...",
        "intro_jaws": "Челюсти сжимаются...",
        "intro_tongue": "Язык выталкивает тебя в глотку!",
        "intro_gulp": "ГЛОТОК!",

        "btn_poop": "Покакать (E)",
        "btn_layer_intestine": "Слой: Кишечник (U)",
        "btn_layer_urinary": "Слой: Мочевой (U)",
        "layer_all": "Все",
        "layer_digestive": "Пищеварение",
        "layer_thoracic": "Грудная полость",
        "layer_urinary": "Мочевая система",
        "layer_off": "Скрыты",
        "btn_organs": "Органы (O): {layer}",
        "btn_front": "Передний план: {state}",
        "btn_back": "Задний план: {state}",
        "state_on": "ВКЛ",
        "state_off": "ВЫКЛ",
        "hint_cam_controls": "Колесо: масштаб · WASD/стрелки: обзор · +/-: масштаб",
        "ui_gut_fill": "Заполнение кишечника: {val}%",
        "cam_0": "Снаружи",
        "cam_1": "Пасть и глотка",
        "cam_2": "Желудок",
        "cam_3": "Кишечник",
        "cam_4": "Прямая кишка",
        "ui_camera": "Камера: {cam}",
        "hint_feed_outside": "WASD — лиса · SPACE — кролик · E — какать · R — писать · M — карта",
        "hint_eat_rabbit": "Q — съесть добычу",
        "hint_drink": "Q (зажать) — пить воду",
        "hint_eat_berry": "Q — съесть ягоды с куста",
        "msg_ate_berry": "Лиса съела лесные ягоды!",
        "hint_pee": "R — пометить территорию",
        "hint_feed_intestine": "T — тип кишечника · O — органы · F/B — планы",
        "ui_mode": "Режим: {mode}",
        "hint_wasd": "WASD / стрелки — движение",
        "ui_digestion": "переваривание: {val}%",
        "ui_remnant": "переваривание остатка: {val}%",
        "btn_skip": "Пропустить (SPACE)",

        "poop_1": "Лиса чувствует тяжесть... она приседает...",
        "poop_2": "Хвост вверх...",
        "poop_3": "Пшшш... кучка растёт!",
        "poop_4": "Лиса облегчённо встаёт.",
        "poop_done_title": "Лиса сходила в туалет!",
        "poop_done_sub": "Прямая кишка очищена. Можно кормить дальше!",
        "hint_restart": "R — сыграть ещё раз · M — меню",
        "win_title": "СВОБОДА!",
        "win_sub": "Лиса выглядит крайне пристыжённой. Чёрный ход сработал :)",
        "dead_title": "Тебя переварили...",
        "time_morning": "Утро",
        "time_day": "День",
        "time_evening": "Вечер",
        "time_night": "Ночь",
        "load_title": "СОЗДАНИЕ МИРА",
        "load_prep": "Подготовка мира...",
        "load_meadows": "Формирование лужаек и полян...",
        "load_puddles": "Создание озёр и водоёмов...",
        "load_trees": "Выращивание лесных рощ...",
        "load_rocks": "Размещение валунов, кустов и нор...",
        "load_bake": "Отрисовка ландшафта и травы...",
        "load_ready": "Мир готов!"
    },
    "en": {
        "window_title": "Fox Simulator",
        "menu_title": "FOX SIMULATOR",
        "menu_sub": "choose game mode",
        "menu_hint": "W/S or Arrows — select · ENTER — start · 1-4 — quick select",
        "opt1_title": "2) SOFT VORE — soft mode",
        "opt1_l1": "Escape = freedom. Death = game over screen.",
        "opt1_l2": "Classic rules: dodge, endure, and run to the exit.",
        "opt2_title": "3) HARD VORE — hard mode",
        "opt2_l1": "Out of HP? You become CHYME and pass through the GI tract:",
        "opt2_l2": "bile and enzymes break you down, nutrients absorb,",
        "opt2_l3": "waste turns brown — and the fox squats and leaves a pile.",
        "opt3_title": "1) FOX FEEDING — sandbox",
        "opt3_l1": "Control the fox (WASD), spawn rabbits (SPACE).",
        "opt3_l2": "Drink water (Q), pee (R), poop (E).",
        "opt3_l3": "Switch cameras (1-5), reset sandbox (N). The fox will leave tracks.",
        "opt4_title": "4) SETTINGS",
        "opt4_l1": "Change interface language (RU / EN / UK / DE / ES / FR / ZH / PL / JA / KO / TR).",
        "menu_hints_warn": "New player? Turn on button hints in Settings!",
        "settings_title": "SETTINGS",
        "settings_lang": "Language: English",
        "settings_hints": "Left hints: {state}",
        "settings_back": "Back to menu (ESC / M)",
        "settings_hint": "A/D, Arrows, ENTER or click — change · ESC — back",
        "settings_mods": "Open mods folder",

        "zone_mouth": "Oral cavity",
        "zone_eso": "Esophagus",
        "zone_stomach": "Stomach",
        "zone_si": "Small intestine",
        "zone_li": "Large intestine",
        "zone_rectum": "Rectum",
        "zone_exit": "EXIT",

        "sub_throat": "pharynx",
        "sub_oral": "oral cavity proper",
        "sub_pyloric": "pyloric canal",
        "sub_stomach_body": "body of stomach",
        "sub_duodenum": "duodenum",
        "sub_jejunum": "jejunum",
        "sub_ileum": "ileum",
        "sub_cecum": "cecum",
        "sub_asc_colon": "ascending colon",
        "sub_trans_colon": "transverse colon",
        "sub_desc_colon": "descending colon",
        "sub_sigmoid": "sigmoid colon",
        "sub_ampulla": "rectal ampulla",
        "sub_rectum_start": "upper rectum",

        "organ_mesentery": "Mesentery",
        "organ_lungs": "Lungs",
        "organ_heart": "Heart",
        "organ_liver": "Liver",
        "organ_gallbladder": "Gallbladder",
        "organ_spleen": "Spleen",
        "organ_pancreas": "Pancreas",
        "ui_bladder": "Urinary bladder: {val}%",

        "gate_cardia": "cardia",
        "gate_pylorus": "pylorus",
        "gate_ileocecal": "ileocecal valve",
        "gate_anal": "internal anal sphincter",
        "msg_gate_closed": "{name} is closed! Wait for it to open...",

        "msg_in_mouth": "YOU ARE IN THE FOX'S MOUTH! Dodge the jaws!",
        "msg_feed_start": "WASD — fox, SPACE — rabbit, Q — drink, R — pee, E — poop",
        "msg_cant_poop": "Nothing to poop — feed the fox some rabbits first!",
        "msg_pooped": "The fox squatted and pooped!",
        "msg_chyme_swallowed": "The fox swallowed what's left of you... You are CHYME now!",
        "msg_chyme_dissolved": "You dissolved into chyme! The pylorus is still closed...",
        "msg_stomach_contract": "Stomach is CONTRACTING! The walls are squeezing!",
        "msg_jaws_open": "Jaws are opening! Head for the throat!",
        "msg_jaws_crunch": "CRUNCH! The jaws snapped shut!",
        "msg_gulp": "GULP! Peristalsis is pulling you down!",
        "msg_throat_closed": "Throat is closed — the fox isn't swallowing yet!",
        "msg_anal_hint": "Internal anal sphincter! Push TOWARD the exit to build pressure!",
        "msg_anal_open": "Sphincter relaxed! The way to freedom is open!",
        "msg_bile": "BILE! It stings! Get out of the spray!",
        "msg_acid_rising": "Acid level is RISING! Don't linger in the stomach!",
        "msg_acid_burn": "ACID! Swim above the juice or wait in the pyloric canal!",
        "msg_zone": "Zone: {zone}",
        "msg_chyme_acid": "Gastric juice is rising... the rest of you turns into chyme!",
        "msg_chyme_released": "Digestion complete! Pylorus opened — chyme moves on!",
        "msg_peeing": "The fox is marking territory...",
        "msg_bladder_empty": "Urinary bladder is empty!",
        "msg_stomach_full": "Stomach is full (30/30)! Wait for digestion.",
        
        "chyme_look_1": "chyme — acidic slurry",
        "chyme_look_2": "chyme + bile and enzymes",
        "chyme_look_3": "slurry: nutrients are being absorbed",
        "chyme_look_4": "semi-solid waste WITHOUT nutrients",
        "chyme_look_5": "feces: brown and formed",
        
        "mile_bile": "BILE from the gallbladder! Chyme turns yellow-green!",
        "mile_panc": "PANCREATIC JUICE! Enzymes break down the last remains...",
        "mile_absorb": "Small intestine villi are absorbing nutrients...",
        "mile_li": "Large intestine: undigested waste. Water is being absorbed...",
        "mile_brown": "Waste compacts and turns brown...",
        "mile_rectum": "Rectum: stool is formed. The fox feels heavy...",
        
        "intro_stalk": "The fox is stalking you...",
        "intro_jaws": "The jaws are closing...",
        "intro_tongue": "The tongue pushes you toward the throat!",
        "intro_gulp": "GULP!",
        
        "btn_poop": "Poop (E)",
        "btn_layer_intestine": "Layer: Intestine (U)",
        "btn_layer_urinary": "Layer: Urinary (U)",
        "layer_all": "All",
        "layer_digestive": "Digestive",
        "layer_thoracic": "Thoracic cavity",
        "layer_urinary": "Urinary system",
        "layer_off": "Hidden",
        "btn_organs": "Organs (O): {layer}",
        "btn_front": "Foreground: {state}",
        "btn_back": "Background: {state}",
        "state_on": "ON",
        "state_off": "OFF",
        "hint_cam_controls": "Wheel: zoom · WASD/Arrows: pan · +/-: zoom",
        "ui_gut_fill": "Bowel fullness: {val}%",
        "cam_0": "Outside",
        "cam_1": "Mouth & throat",
        "cam_2": "Stomach",
        "cam_3": "Intestines",
        "cam_4": "Rectum",
        "ui_camera": "Camera: {cam}",
        "hint_feed_outside": "WASD — fox · SPACE — rabbit · E — poop · R — pee · M — map",
        "hint_eat_rabbit": "Q — eat prey",
        "hint_drink": "Q (hold) — drink water",
        "hint_eat_berry": "Q — eat berries from bush",
        "msg_ate_berry": "The fox ate wild berries!",
        "hint_pee": "R — mark territory",
        "hint_feed_intestine": "T — intestine type · O — organs · F/B — layers",
        "ui_mode": "Mode: {mode}",
        "hint_wasd": "WASD / Arrows — move",
        "ui_digestion": "digestion: {val}%",
        "ui_remnant": "remnant digestion: {val}%",
        "btn_skip": "Skip (SPACE)",
        
        "poop_1": "The fox feels heavy... she squats...",
        "poop_2": "Tail goes up...",
        "poop_3": "Psshh... the pile is growing!",
        "poop_4": "The fox stands up relieved.",
        "poop_done_title": "The fox relieved herself!",
        "poop_done_sub": "Rectum is empty. You can keep feeding!",
        "hint_restart": "R — play again · M — menu",
        "win_title": "FREEDOM!",
        "win_sub": "The fox looks deeply embarrassed. The back door worked :)",
        "dead_title": "You got digested...",
        "time_morning": "Morning",
        "time_day": "Day",
        "time_evening": "Evening",
        "time_night": "Night",
        "load_title": "WORLD GENERATION",
        "load_prep": "Preparing world...",
        "load_meadows": "Shaping meadows and clearings...",
        "load_puddles": "Creating lakes and ponds...",
        "load_trees": "Growing forest groves...",
        "load_rocks": "Placing boulders, bushes and burrows...",
        "load_bake": "Rendering terrain and grass...",
        "load_ready": "World is ready!"
    }
}

GAME_VERSION = "v1.0"
GAME_AUTHOR = "Inzel"

BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))

BUNDLE_DIR = getattr(sys, "_MEIPASS", BASE_DIR)

LOC_PATH = os.path.join(BUNDLE_DIR, "locales.json")

_APPDATA_ROOT = os.getenv("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
MODS_DIR = os.path.join(_APPDATA_ROOT, "Fox Simulator", "mods")

_CANDIDATE_DIRS = [
    os.path.join(_APPDATA_ROOT, "Fox Simulator", "files"),
    os.path.join(os.path.expanduser("~"), "Fox Simulator", "files"),
    BASE_DIR,
]

SAVE_DIR = BASE_DIR
for _d in _CANDIDATE_DIRS:
    try:
        os.makedirs(_d, exist_ok=True)
        _test_file = os.path.join(_d, ".write_test")
        with open(_test_file, "w") as _tf:
            _tf.write("1")
        os.remove(_test_file)
        SAVE_DIR = _d
        break
    except Exception:
        continue

CFG_PATH = os.path.join(SAVE_DIR, "config.json")
FEED_SAVE_PATH = os.path.join(SAVE_DIR, "sandbox_save.json")

try:
    with open(LOC_PATH, "r", encoding="utf-8") as _f:
        LOCALES = json.load(_f)
except Exception:
    LOCALES = _FALLBACK_LOCALES

LANGS = ["ru", "en", "uk", "de", "es", "fr", "zh", "pl", "ja", "ko", "tr"]

def _detect_system_lang():
    name_map = {
        "russian": "ru", "english": "en", "ukrainian": "uk",
        "german": "de", "spanish": "es", "french": "fr",
        "chinese": "zh", "polish": "pl", "japanese": "ja",
        "korean": "ko", "turkish": "tr"
    }
    candidates = []
    try:
        loc = locale.getlocale()[0]
        if loc:
            candidates.append(loc)
    except Exception:
        pass
    for env_var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.getenv(env_var)
        if val:
            candidates.append(val)

    for raw in candidates:
        clean = raw.split(".")[0].lower()
        code = clean[:2]
        if code in LANGS:
            return code
        for full_name, mapped_code in name_map.items():
            if clean.startswith(full_name) and mapped_code in LANGS:
                return mapped_code
    return "en"

def _load_saved_cfg():
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as _f:
            return json.load(_f)
    except Exception:
        return {}

_SAVED_CFG = _load_saved_cfg()
LANG = _SAVED_CFG.get("lang") if _SAVED_CFG.get("lang") in LANGS else _detect_system_lang()
SHOW_HINTS = bool(_SAVED_CFG.get("show_hints", False))
SHOW_HINTS_WARN = not bool(_SAVED_CFG.get("first_launch_done", False))

def _save_cfg():
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as _f:
            json.dump({
                "lang": LANG,
                "show_hints": SHOW_HINTS,
                "first_launch_done": True
            }, _f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if SHOW_HINTS_WARN:
    _save_cfg()

def toggle_hints():
    global SHOW_HINTS
    SHOW_HINTS = not SHOW_HINTS
    _save_cfg()

def tr(key, **kwargs):
    text = LOCALES.get(LANG, _FALLBACK_LOCALES["ru"]).get(key)
    if text is None:
        text = _FALLBACK_LOCALES["ru"].get(key, key)
    return text.format(**kwargs) if kwargs else text

if sys.platform.startswith("win"):
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("inzel.foxsimulator.1.0")
    except Exception:
        pass

pygame.init()
W, H = 1280, 720
_ICON_PATH = os.path.join(BUNDLE_DIR, "icon.png")
if os.path.exists(_ICON_PATH):
    try:
        pygame.display.set_icon(pygame.image.load(_ICON_PATH))
    except Exception:
        pass
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption(f"{tr('window_title')} {GAME_VERSION}")
clock = pygame.time.Clock()

F = FS = FMID = FBIG = None
organ_fonts = {}

def get_font(size, bold=False, lang=None):
    cur = lang or LANG
    if cur == "ko":
        candidates = ["malgungothic", "applegothic", "gulim", "dotum", "batang", "notosanscjkkr", "notosanscjk", "arial"]
    elif cur == "zh":
        candidates = ["microsoftyahei", "simhei", "pingfangsc", "stheiti", "simsun", "notosanscjksc", "notosanscjk", "arial"]
    elif cur == "ja":
        candidates = ["meiryo", "yugothic", "msgothic", "hiraginosans", "notosanscjkjp", "notosanscjk", "arial"]
    else:
        candidates = ["arial", "segoeui", "dejavusans", "notosans"]
    matched = pygame.font.match_font(candidates, bold=bold)
    return pygame.font.Font(matched, size) if matched else pygame.font.SysFont("arial", size, bold=bold)

def init_fonts():
    global F, FS, FMID, FBIG
    F    = get_font(24, bold=True)
    FS   = get_font(19, bold=True)
    FMID = get_font(40, bold=True)
    FBIG = get_font(62, bold=True)
    organ_fonts.clear()

init_fonts()

def set_lang(new_lang):
    global LANG
    LANG = new_lang
    init_fonts()
    pygame.display.set_caption(f"{tr('window_title')} {GAME_VERSION}")
    _save_cfg()

def cycle_lang(step=1):
    idx = (LANGS.index(LANG) + step) % len(LANGS)
    set_lang(LANGS[idx])
