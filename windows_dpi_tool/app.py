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
        self.root.geometry("620x390")
        self.root.minsize(560, 350)
        self.root.configure(bg="#101720")

        self.messages = queue.Queue()
        self.stop_event = None
        self.worker = None
        self.closing = False
        self.running = False
        self.packets_seen = 0
        self.packets_split = 0

        self.status = tk.StringVar(value="متوقف")
        self.stats = tk.StringVar(value="الحزم المفحوصة: 0  •  الحزم المقسّمة: 0")

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._drain_messages)

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 10), padding=8)

        header = tk.Frame(self.root, bg="#101720", padx=22, pady=18)
        header.pack(fill="x")
        tk.Label(
            header,
            text="DPI Helper",
            bg="#101720",
            fg="#ffffff",
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")
        tk.Label(
            header,
            text="تقسيم انتقائي لحزم HTTP وTLS/SNI — لا يعمل إلا عند الضغط على ابدأ",
            bg="#101720",
            fg="#9eacbb",
            font=("Segoe UI", 10),
            wraplength=560,
            justify="left",
        ).pack(anchor="w", pady=(5, 0))

        body = tk.Frame(self.root, bg="#182331", padx=18, pady=16)
        body.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        self.status_label = tk.Label(
            body,
            textvariable=self.status,
            bg="#182331",
            fg="#f5b942",
            font=("Segoe UI", 13, "bold"),
            anchor="w",
        )
        self.status_label.pack(fill="x")

        tk.Label(
            body,
            textvariable=self.stats,
            bg="#182331",
            fg="#d4dce6",
            font=("Segoe UI", 10),
            anchor="w",
        ).pack(fill="x", pady=(10, 14))

        controls = tk.Frame(body, bg="#182331")
        controls.pack(anchor="w")
        self.start_button = ttk.Button(controls, text="ابدأ", command=self.start)
        self.start_button.pack(side="left", padx=(0, 8))
        self.stop_button = ttk.Button(controls, text="إيقاف", command=self.stop, state="disabled")
        self.stop_button.pack(side="left")

        tk.Label(
            body,
            text=(
                "يحتاج Windows 11 64-bit وتشغيل run_admin.bat كمسؤول. "
                "لا يضيف تشغيلًا تلقائيًا ولا يغيّر إعدادات الشبكة الدائمة. "
                "قد يسجل WinDivert برنامج تشغيل مؤقتًا؛ لا تشغّل أداة WinDivert أخرى بالتوازي."
            ),
            bg="#182331",
            fg="#9eacbb",
            font=("Segoe UI", 9),
            justify="left",
            wraplength=540,
        ).pack(fill="x", pady=(18, 0))

        self.log = tk.Text(
            body,
            height=5,
            wrap="word",
            bg="#0d141c",
            fg="#d4dce6",
            insertbackground="#ffffff",
            relief="flat",
            state="disabled",
        )
        self.log.pack(fill="both", expand=True, pady=(14, 0))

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
                "أغلق الأداة وشغّل run_admin.bat باختيار Run as administrator.",
                parent=self.root,
            )
            return

        self.stop_event = threading.Event()
        self.running = True
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status.set("جارٍ بدء الالتقاط…")
        self.status_label.configure(fg="#f5b942")
        self._append_log("بدء الالتقاط اليدوي لحركة TCP على المنفذين 80 و443.")
        self.worker = threading.Thread(target=self._capture, daemon=True)
        self.worker.start()

    def stop(self):
        if self.stop_event and self.running:
            self.status.set("جارٍ الإيقاف…")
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
                    self.status.set(message[1])
                    self.status_label.configure(fg="#4ade80")
                    self._append_log(message[1])
                elif kind == "stats":
                    self.packets_seen, self.packets_split = message[1], message[2]
                    self.stats.set(
                        f"الحزم المفحوصة: {self.packets_seen}  •  الحزم المقسّمة: {self.packets_split}"
                    )
                elif kind == "error":
                    self.status.set("توقف بسبب خطأ")
                    self.status_label.configure(fg="#f87171")
                    self._append_log(f"خطأ: {message[1]}")
                elif kind == "stopped":
                    self.running = False
                    self.start_button.configure(state="normal")
                    self.stop_button.configure(state="disabled")
                    if not self.closing and not self.status.get().startswith("توقف بسبب خطأ"):
                        self.status.set("متوقف")
                        self.status_label.configure(fg="#f5b942")
                        self._append_log("تم إيقاف الالتقاط وإغلاق WinDivert.")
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
