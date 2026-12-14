---

## © Copyright & Usage Notice / Авторские права

**© 2026 inzelFox. All rights reserved.**  
The source code in this repository is made publicly visible strictly for **transparency, security inspection, and personal educational viewing**.  
Copying, modifying, redistributing, or using any part of this code or assets in other projects without explicit permission from the author is prohibited.

**© 2026 inzelFox. Все права защищены.**  
Исходный код в этом репозитории открыт исключительно для **прозрачности, проверки безопасности и ознакомления**.  
Копирование, изменение, распространение или использование любой части кода и ресурсов в других проектах без прямого разрешения автора запрещено.

# Fox Simulator 🦊

An interactive 2D simulation game written in Python and `pygame-ce` featuring sandbox exploration, dynamic anatomy, physiological simulation, and modding support.

Интерактивный 2D-симулятор на Python и `pygame-ce` с режимом песочницы, подробной симуляцией физиологии и поддержкой пользовательских модов.

---

## 📥 Download / Скачать

* **[Download Windows Build (.exe) from Releases](https://github.com)**  
  *(No Python installation required — just download and run).*

---

## 🎮 Game Modes / Режимы игры

1. **Fox Feeding (Sandbox):** Control the fox in a procedural infinite chunk world, hunt rabbits, forage berries, drink water, sleep, and switch between outside and internal anatomical cameras.
2. **Soft Vore:** Classic escape mode through the digestive tract.
3. **Hard Vore:** Full physiological digestion cycle simulation.

---

## 🛠️ Run from Source / Запуск из исходников

Requires **Python 3.10+** (tested on **Python 3.14**) and `pygame-ce`:

```bash
pip install -r requirements.txt
python Fox_Vore_Main.py
```

*On Windows with Python 3.14, you can also run `run_game.bat`.*

---

## 🧩 Modding / Моды

The game supports custom prey (`.png` + `.json`) and Python scripts (`.py`) with a built-in sandboxed API. Open the mods folder via **Settings -> Open mods folder** to view `MODDING_API.txt` and `example_mod.py.txt`.

---

## 🛡️ Antivirus False Positives / Про антивирусы

The pre-built Windows `.exe` is packed into a single file using **Nuitka** without a paid code-signing certificate. Because Nuitka unpacks runtime libraries into a temporary folder on startup, some antivirus heuristics may flag it as a false positive.  
**The complete, unencrypted source code is open right here in this repository so anyone can inspect or run it directly.**
