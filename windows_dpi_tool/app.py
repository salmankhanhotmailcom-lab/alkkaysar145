import ctypes
import os
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from dpi_core import find_split_plan, split_tcp_packet


FILTER = (
    "outbound and !impostor and tcp and "
    "(tcp.DstPort == 80 or tcp.DstPort == 443) and tcp.PayloadLength > 0"
)


class WindowsDpiTool:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("DPI Helper — Windows")
        self.root.geometry("760x580")
        self.root.minsize(700, 540)
        self.root.configure(bg="#0b1220")

        self.messages = queue.Queue()
        self.stop_event = None
        self.worker = None
        self.closing = False
        self.running = False
        self.packets_seen = 0
        self.packets_split = 0

        self.status = tk.StringVar(value="متوقف / STOPPED")
        self.packets_seen_value = tk.StringVar(value="0")
        self.packets_split_value = tk.StringVar(value="0")

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._drain_messages)

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(18, 11),
            background="#233044",
            foreground="#e2e8f0",
            borderwidth=0,
        )
        style.map(
            "TButton",
            background=[("disabled", "#1b2635"), ("active", "#334155")],
            foreground=[("disabled", "#64748b")],
        )
        style.configure(
            "Primary.TButton",
            background="#2563eb",
            foreground="#ffffff",
            padding=(22, 12),
        )
        style.map(
            "Primary.TButton",
            background=[("disabled", "#1e3a5f"), ("active", "#1d4ed8")],
            foreground=[("disabled", "#94a3b8")],
        )
        style.configure(
            "Secondary.TButton",
            background="#233044",
            foreground="#e2e8f0",
            padding=(22, 12),
        )
        style.map(
            "Secondary.TButton",
            background=[("disabled", "#1b2635"), ("active", "#334155")],
            foreground=[("disabled", "#64748b")],
        )

        page = tk.Frame(self.root, bg="#0b1220")
        page.pack(fill="both", expand=True)

        header = tk.Frame(page, bg="#0b1220", padx=26, pady=22)
        header.pack(fill="x")
        logo = tk.Label(
            header,
            text="DPI",
            bg="#1d4ed8",
            fg="#ffffff",
            font=("Segoe UI", 12, "bold"),
            padx=12,
            pady=11,
        )
        logo.pack(side="left", padx=(0, 13))

        brand = tk.Frame(header, bg="#0b1220")
        brand.pack(side="left", anchor="center")
        tk.Label(
            brand,
            text="DPI Helper",
            bg="#0b1220",
            fg="#ffffff",
            font=("Segoe UI", 21, "bold"),
        ).pack(anchor="w")
        tk.Label(
            brand,
            text="مساعد الشبكة  /  Windows network helper",
            bg="#0b1220",
            fg="#94a3b8",
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(3, 0))

        tk.Label(
            header,
            text="WINDOWS 11  •  64-BIT",
            bg="#142033",
            fg="#93c5fd",
            font=("Segoe UI", 8, "bold"),
            padx=10,
            pady=7,
        ).pack(side="right", anchor="n")

        card = tk.Frame(
            page,
            bg="#111c2b",
            padx=22,
            pady=20,
            highlightbackground="#26364b",
            highlightthickness=1,
        )
        card.pack(fill="x", padx=24, pady=(0, 14))

        status_row = tk.Frame(card, bg="#111c2b")
        status_row.pack(fill="x")
        tk.Label(
            status_row,
            text="الحالة  /  STATUS",
            bg="#111c2b",
            fg="#94a3b8",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")

        self.status_label = tk.Label(
            status_row,
            textvariable=self.status,
            bg="#111c2b",
            fg="#fbbf24",
            font=("Segoe UI", 15, "bold"),
        )
        self.status_label.pack(anchor="w", pady=(5, 0))

        metrics = tk.Frame(card, bg="#111c2b")
        metrics.pack(fill="x", pady=(18, 18))
        for index, (english, arabic, value) in enumerate(
            (
                ("PACKETS INSPECTED", "الحزم المفحوصة", self.packets_seen_value),
                ("PACKETS SPLIT", "الحزم المقسّمة", self.packets_split_value),
            )
        ):
            tile = tk.Frame(
                metrics,
                bg="#0c1522",
                padx=15,
                pady=12,
                highlightbackground="#1e2b3c",
                highlightthickness=1,
            )
            tile.pack(
                side="left",
                fill="both",
                expand=True,
                padx=(0, 10) if index == 0 else (0, 0),
            )
            tk.Label(
                tile,
                text=english,
                bg="#0c1522",
                fg="#7f91a8",
                font=("Segoe UI", 8, "bold"),
            ).pack(anchor="w")
            tk.Label(
                tile,
                text=arabic,
                bg="#0c1522",
                fg="#cbd5e1",
                font=("Segoe UI", 9),
            ).pack(anchor="w", pady=(3, 0))
            tk.Label(
                tile,
                textvariable=value,
                bg="#0c1522",
                fg="#f8fafc",
                font=("Segoe UI", 22, "bold"),
            ).pack(anchor="w", pady=(5, 0))

        controls = tk.Frame(card, bg="#111c2b")
        controls.pack(fill="x")
        self.start_button = ttk.Button(
            controls,
            text="ابدأ  /  START",
            style="Primary.TButton",
            command=self.start,
        )
        self.start_button.pack(side="left", padx=(0, 10))
        self.stop_button = ttk.Button(
            controls,
            text="إيقاف  /  STOP",
            style="Secondary.TButton",
            command=self.stop,
            state="disabled",
        )
        self.stop_button.pack(side="left")

        notice = tk.Frame(page, bg="#122033", padx=16, pady=12)
        notice.pack(fill="x", padx=24, pady=(0, 14))
        tk.Label(
            notice,
            text="ملاحظة التشغيل  /  RUNNING PERMISSIONS",
            bg="#122033",
            fg="#93c5fd",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")
        if self._is_admin():
            permission_text = (
                "صلاحيات المسؤول مفعّلة. الالتقاط يدوي ولا يبدأ تلقائيًا."
                "  /  Administrator access is active. Capture is manual."
            )
        else:
            permission_text = (
                "أغلق التطبيق وشغّل WindowsDpiHelper.exe كمسؤول قبل البدء."
                "  /  Close the app and relaunch WindowsDpiHelper.exe as administrator."
            )
        tk.Label(
            notice,
            text=permission_text,
            bg="#122033",
            fg="#cbd5e1",
            font=("Segoe UI", 9),
            justify="left",
            wraplength=660,
        ).pack(anchor="w", pady=(5, 0))
        tk.Label(
            notice,
            text=(
                "يفحص اتصالات TCP الصادرة على 80 و443 فقط؛ لا يغيّر إعدادات الشبكة الدائمة."
                "  /  Outbound TCP ports 80 and 443 only; no permanent network changes."
            ),
            bg="#122033",
            fg="#94a3b8",
            font=("Segoe UI", 8),
            justify="left",
            wraplength=660,
        ).pack(anchor="w", pady=(5, 0))

        log_panel = tk.Frame(
            page,
            bg="#111c2b",
            padx=16,
            pady=13,
            highlightbackground="#26364b",
            highlightthickness=1,
        )
        log_panel.pack(fill="both", expand=True, padx=24, pady=(0, 12))
        tk.Label(
            log_panel,
            text="سجل النشاط  /  ACTIVITY LOG",
            bg="#111c2b",
            fg="#cbd5e1",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, 9))

        log_area = tk.Frame(log_panel, bg="#0a111c")
        log_area.pack(fill="both", expand=True)
        self.log = tk.Text(
            log_area,
            height=5,
            wrap="word",
            bg="#0a111c",
            fg="#cbd5e1",
            insertbackground="#ffffff",
            selectbackground="#1d4ed8",
            relief="flat",
            borderwidth=0,
            padx=11,
            pady=9,
            font=("Segoe UI", 9),
            state="disabled",
        )
        scrollbar = ttk.Scrollbar(log_area, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=scrollbar.set)
        self.log.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    @staticmethod
    def _is_admin() -> bool:
        if os.name != "nt":
            return False
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except (AttributeError, OSError):
            return False

    def start(self):
        if self.running or (self.worker and self.worker.is_alive()):
            return
        if not self._is_admin():
            messagebox.showwarning(
                "صلاحيات مطلوبة",
                "أغلق الأداة وشغّل WindowsDpiHelper.exe باختيار Run as administrator."
                "  /  Close the app and relaunch it as administrator.",
                parent=self.root,
            )
            return

        self.stop_event = threading.Event()
        self.running = True
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status.set("جارٍ البدء… / STARTING…")
        self.status_label.configure(fg="#f5b942")
        self._append_log("بدء الالتقاط اليدوي لحركة TCP على المنفذين 80 و443.")
        self.worker = threading.Thread(target=self._capture, daemon=True)
        self.worker.start()

    def stop(self):
        if self.stop_event and self.running:
            self.status.set("جارٍ الإيقاف… / STOPPING…")
            self.stop_button.configure(state="disabled")
            self.stop_event.set()

    def _capture(self):
        try:
            import pydivert

            with pydivert.WinDivert(FILTER) as divert:
                self.messages.put(("started", "الالتقاط يعمل."))
                packets_seen = 0
                packets_split = 0

                while not self.stop_event.is_set():
                    try:
                        packet = divert.recv(timeout=0.25)
                    except TimeoutError:
                        continue

                    try:
                        plan = find_split_plan(packet.tcp.payload) if packet.tcp else None
                        split_packets = split_tcp_packet(packet, plan) if plan else None
                    except Exception:
                        divert.send(packet)
                        raise

                    if split_packets is None:
                        divert.send(packet)
                    else:
                        first, second = split_packets
                        divert.send(first)
                        divert.send(second)
                        packets_split += 1

                    packets_seen += 1
                    if packets_seen % 100 == 0 or split_packets is not None:
                        self.messages.put(("stats", packets_seen, packets_split))

        except Exception as exc:
            self.messages.put(("error", f"{type(exc).__name__}: {exc}"))
        finally:
            self.messages.put(("stopped",))

    def _drain_messages(self):
        try:
            while True:
                message = self.messages.get_nowait()
                kind = message[0]
                if kind == "started":
                    self.status.set("يعمل / RUNNING")
                    self.status_label.configure(fg="#4ade80")
                    self._append_log(f"{message[1]}  /  Capture is active.")
                elif kind == "stats":
                    self.packets_seen, self.packets_split = message[1], message[2]
                    self.packets_seen_value.set(f"{self.packets_seen:,}")
                    self.packets_split_value.set(f"{self.packets_split:,}")
                elif kind == "error":
                    self.status.set("خطأ / ERROR")
                    self.status_label.configure(fg="#f87171")
                    self._append_log(f"خطأ / Error: {message[1]}")
                elif kind == "stopped":
                    self.running = False
                    self.start_button.configure(state="normal")
                    self.stop_button.configure(state="disabled")
                    if not self.closing and not self.status.get().startswith("خطأ"):
                        self.status.set("متوقف / STOPPED")
                        self.status_label.configure(fg="#f5b942")
                        self._append_log(
                            "تم إيقاف الالتقاط.  /  Capture stopped and WinDivert closed."
                        )
                    if self.closing:
                        self.root.destroy()
        except queue.Empty:
            pass
        if not self.closing:
            self.root.after(100, self._drain_messages)

    def _append_log(self, text: str):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _on_close(self):
        if self.running:
            self.closing = True
            self.stop()
        else:
            self.root.destroy()


def main():
    root = tk.Tk()
    WindowsDpiTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
