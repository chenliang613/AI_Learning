#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄钟 (Pomodoro Timer) — 桌面应用
使用 Python 标准库 tkinter，无需额外安装依赖。
运行：python3 番茄钟.py
"""

import tkinter as tk
from tkinter import ttk
import subprocess
import platform
import os

# ---------- 配置（分钟）----------
WORK_MIN = 25          # 专注时长
SHORT_BREAK_MIN = 5    # 短休息
LONG_BREAK_MIN = 15    # 长休息
ROUNDS_BEFORE_LONG = 4 # 几个番茄后进入长休息

# ---------- 颜色主题 ----------
COLORS = {
    "work":  {"bg": "#e74c3c", "name": "专注", "emoji": "🍅"},
    "short": {"bg": "#27ae60", "name": "短休息", "emoji": "☕"},
    "long":  {"bg": "#2980b9", "name": "长休息", "emoji": "🌴"},
}


class PomodoroApp:
    def __init__(self, root):
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("360x440")
        self.root.resizable(False, False)
        self.root.configure(bg="#1c1c2e")

        # 状态
        self.mode = "work"
        self.remaining = WORK_MIN * 60
        self.running = False
        self.completed = 0          # 已完成番茄数
        self.timer_id = None

        self._build_ui()
        self._refresh()

    # ---------- 界面 ----------
    def _build_ui(self):
        # 模式标签
        self.mode_label = tk.Label(
            self.root, text="", font=("PingFang SC", 18, "bold"),
            bg="#1c1c2e", fg="#ffffff"
        )
        self.mode_label.pack(pady=(28, 4))

        # 倒计时
        self.time_label = tk.Label(
            self.root, text="25:00", font=("Helvetica Neue", 72, "bold"),
            bg="#1c1c2e", fg="#ffffff"
        )
        self.time_label.pack(pady=4)

        # 进度条
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "pomo.Horizontal.TProgressbar",
            troughcolor="#2d2d44", background="#e74c3c",
            thickness=10, borderwidth=0
        )
        self.progress = ttk.Progressbar(
            self.root, style="pomo.Horizontal.TProgressbar",
            length=280, maximum=100, value=0
        )
        self.progress.pack(pady=14)

        # 已完成计数
        self.count_label = tk.Label(
            self.root, text="今日完成：0 🍅", font=("PingFang SC", 13),
            bg="#1c1c2e", fg="#aaaacc"
        )
        self.count_label.pack(pady=2)

        # 按钮区
        btn_frame = tk.Frame(self.root, bg="#1c1c2e")
        btn_frame.pack(pady=22)

        self.start_btn = self._make_btn(btn_frame, "开始", self.toggle, "#27ae60")
        self.start_btn.grid(row=0, column=0, padx=6)

        self.reset_btn = self._make_btn(btn_frame, "重置", self.reset, "#7f8c8d")
        self.reset_btn.grid(row=0, column=1, padx=6)

        self.skip_btn = self._make_btn(btn_frame, "跳过", self.skip, "#e67e22")
        self.skip_btn.grid(row=0, column=2, padx=6)

    def _make_btn(self, parent, text, cmd, color):
        return tk.Button(
            parent, text=text, command=cmd, font=("PingFang SC", 13, "bold"),
            bg=color, fg="#ffffff", activebackground=color,
            activeforeground="#ffffff", relief="flat", width=6, height=1,
            bd=0, highlightthickness=0, cursor="hand2"
        )

    # ---------- 逻辑 ----------
    def toggle(self):
        if self.running:
            self.pause()
        else:
            self.start()

    def start(self):
        self.running = True
        self.start_btn.config(text="暂停", bg="#c0392b")
        self._tick()

    def pause(self):
        self.running = False
        self.start_btn.config(text="开始", bg="#27ae60")
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def reset(self):
        self.pause()
        self.remaining = self._duration_for(self.mode)
        self._refresh()

    def skip(self):
        self.pause()
        self._next_mode(skipped=True)

    def _tick(self):
        if not self.running:
            return
        if self.remaining > 0:
            self.remaining -= 1
            self._refresh()
            self.timer_id = self.root.after(1000, self._tick)
        else:
            self._session_done()

    def _session_done(self):
        self.pause()
        if self.mode == "work":
            self.completed += 1
        self.notify_finished()
        self._next_mode()

    def _next_mode(self, skipped=False):
        if self.mode == "work":
            if self.completed % ROUNDS_BEFORE_LONG == 0 and self.completed > 0:
                self.mode = "long"
            else:
                self.mode = "short"
        else:
            self.mode = "work"
        self.remaining = self._duration_for(self.mode)
        self._refresh()

    def _duration_for(self, mode):
        return {
            "work": WORK_MIN * 60,
            "short": SHORT_BREAK_MIN * 60,
            "long": LONG_BREAK_MIN * 60,
        }[mode]

    # ---------- 刷新显示 ----------
    def _refresh(self):
        cfg = COLORS[self.mode]
        m, s = divmod(self.remaining, 60)
        self.time_label.config(text=f"{m:02d}:{s:02d}")
        self.mode_label.config(text=f"{cfg['emoji']} {cfg['name']}")
        self.root.configure(bg=cfg["bg"])
        for w in (self.mode_label, self.time_label, self.count_label):
            w.config(bg=cfg["bg"])
        # 按钮父容器背景
        for child in self.root.winfo_children():
            if isinstance(child, tk.Frame):
                child.config(bg=cfg["bg"])
        self.count_label.config(text=f"今日完成：{self.completed} 🍅", fg="#ffffff")

        total = self._duration_for(self.mode)
        pct = (1 - self.remaining / total) * 100 if total else 0
        self.progress.config(value=pct)

    # ---------- 通知与提示音 ----------
    def notify_finished(self):
        cfg = COLORS[self.mode]
        title = "番茄钟"
        msg = f"{cfg['name']}结束！"
        if platform.system() == "Darwin":
            try:
                subprocess.run([
                    "osascript", "-e",
                    f'display notification "{msg}" with title "{title}" sound name "Glass"'
                ], check=False)
            except Exception:
                self.root.bell()
        else:
            self.root.bell()


def main():
    root = tk.Tk()
    PomodoroApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
