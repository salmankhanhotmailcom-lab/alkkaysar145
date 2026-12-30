import re
from pathlib import Path

LAUNCHER = Path(__file__).resolve().parent / "launcher.py"
src = LAUNCHER.read_text(encoding="utf-8")

helper = '''
    def _launch_game_smart(self, game: dict):
        import os, subprocess
        from tkinter import filedialog
        path_str = str(game.get("path") or "").strip()
        if path_str and os.path.exists(path_str):
            if os.path.isdir(path_str):
                os.startfile(path_str)
                return
            subprocess.Popen([path_str], cwd=os.path.dirname(path_str) or None)
            game["play_count"] = int(game.get("play_count") or 0) + 1
            self._save_data()
            return

        store = str(game.get("store") or "").lower()
        appid = str(game.get("appid") or "").strip()
        if "steam" in store and appid.isdigit():
            try:
                os.startfile(f"steam://rungameid/{appid}")
                return
            except Exception:
                pass

        ans = messagebox.askyesno(
            "اللعبة غير مرتبطة بملف تشغيل",
            f"لا يوجد ملف تشغيل مثبت للعبة ({game.get('name', '')}).\\nهل تريد تحديد ملف .exe الخاص باللعبة الآن؟"
        )
        if ans:
            exe_path = filedialog.askopenfilename(
                title="اختر ملف تشغيل اللعبة (.exe)",
                filetypes=[("Executable", "*.exe"), ("All Files", "*.*")]
            )
            if exe_path:
                game["path"] = exe_path
                self._save_data()
                subprocess.Popen([exe_path], cwd=os.path.dirname(exe_path) or None)
                self._render_current_tab()
        else:
            os.startfile(str(BASE_DIR))
'''

if "def _launch_game_smart(" not in src:
    src = src.replace("def main(", helper + "\n\ndef main(", 1)
    LAUNCHER.write_text(src, encoding="utf-8")
    print("SMART_LAUNCH_ADDED")
else:
    print("SMART_LAUNCH_ALREADY_PRESENT")