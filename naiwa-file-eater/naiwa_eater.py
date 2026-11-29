from __future__ import annotations

import ctypes
import math
import os
import sys
import tkinter as tk
import winreg
from ctypes import wintypes
from pathlib import Path
from tkinter import messagebox

APP_NAME = "奶娃吃文件"
MENU_TEXT = "召唤奶娃吃掉文件"
REGISTRY_KEY = r"Software\Classes\*\shell\NaiwaFileEater"
FONT = "Microsoft YaHei UI"
BACKGROUND = "#FFF8EE"
INK = "#513B46"


class SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("wFunc", wintypes.UINT),
        ("pFrom", wintypes.LPCWSTR),
        ("pTo", wintypes.LPCWSTR),
        ("fFlags", wintypes.USHORT),
        ("fAnyOperationsAborted", wintypes.BOOL),
        ("hNameMappings", wintypes.LPVOID),
        ("lpszProgressTitle", wintypes.LPCWSTR),
    ]


def move_to_recycle_bin(file_path: str) -> None:
    """把一个文件移入回收站；绝不使用永久删除。"""
    path = os.path.abspath(file_path)
    if not os.path.isfile(path):
        raise ValueError("文件不存在，或选择的不是普通文件。")

    operation = SHFILEOPSTRUCTW()
    operation.wFunc = 3  # FO_DELETE
    operation.pFrom = path + "\0\0"
    operation.fFlags = 0x0004 | 0x0010 | 0x0040 | 0x0400
    # FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI
    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    if result != 0:
        raise OSError(result, f"Windows 无法将文件移入回收站（错误代码 {result}）")
    if operation.fAnyOperationsAborted:
        raise RuntimeError("操作已取消，文件未被吃掉。")
    if os.path.exists(path):
        raise RuntimeError("文件仍在原位置，未被吃掉。")


def executable_command() -> tuple[str, str]:
    if getattr(sys, "frozen", False):
        executable = str(Path(sys.executable).resolve())
        return f'"{executable}" --eat "%1"', executable

    script = str(Path(__file__).resolve())
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    launcher = pythonw if pythonw.exists() else Path(sys.executable)
    return f'"{launcher}" "{script}" --eat "%1"', str(launcher)


def install_menu() -> None:
    command, icon = executable_command()
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, MENU_TEXT)
        winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, f'"{icon}"')
        winreg.SetValueEx(key, "MultiSelectModel", 0, winreg.REG_SZ, "Single")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY + r"\command") as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, command)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def uninstall_menu() -> None:
    for name in (REGISTRY_KEY + r"\command", REGISTRY_KEY):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, name)
        except FileNotFoundError:
            pass
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def menu_is_installed() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY + r"\command"):
            return True
    except FileNotFoundError:
        return False


def center_window(window: tk.Tk, width: int, height: int) -> None:
    window.update_idletasks()
    x = max(0, (window.winfo_screenwidth() - width) // 2)
    y = max(0, (window.winfo_screenheight() - height) // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")


def resource_path(file_name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets" / file_name


class NaiwaEaterWindow:
    def __init__(self, root: tk.Tk, file_path: str):
        self.root = root
        self.file_path = file_path
        self.file_name = Path(file_path).name
        self.state = "ready"
        self.tick = 0
        self.action_tick = 0
        self.busy = False
        self.sprites = {
            name: tk.PhotoImage(file=str(resource_path(f"naiwa{suffix}.png")))
            for name, suffix in (("normal", ""), ("left", "_left"), ("right", "_right"))
        }

        root.title(APP_NAME)
        root.resizable(False, False)
        root.configure(bg=BACKGROUND)
        center_window(root, 580, 640)
        root.protocol("WM_DELETE_WINDOW", self.close)

        tk.Label(
            root,
            text="奶娃闻到文件的香味啦！",
            font=(FONT, 22, "bold"),
            fg=INK,
            bg=BACKGROUND,
        ).pack(pady=(20, 2))
        self.status = tk.Label(
            root,
            text="要不要把这个文件喂给奶娃？",
            font=(FONT, 11),
            fg="#8B6D78",
            bg=BACKGROUND,
        )
        self.status.pack(pady=(0, 4))

        self.canvas = tk.Canvas(
            root, width=540, height=365, bg=BACKGROUND, highlightthickness=0
        )
        self.canvas.pack()

        card = tk.Frame(root, bg="#FFFFFF", padx=18, pady=12)
        card.pack(fill="x", padx=35)
        tk.Label(
            card,
            text=self.file_name,
            font=(FONT, 12, "bold"),
            fg=INK,
            bg="white",
            wraplength=470,
        ).pack()
        tk.Label(
            card,
            text="吃掉后会进入回收站，可以随时还原",
            font=(FONT, 9),
            fg="#967F88",
            bg="white",
        ).pack(pady=(4, 0))

        buttons = tk.Frame(root, bg=BACKGROUND)
        buttons.pack(pady=20)
        self.cancel_button = tk.Button(
            buttons,
            text="再想想",
            command=self.close,
            font=(FONT, 11),
            width=12,
            height=2,
            relief="flat",
            bg="#EFE5E6",
            fg=INK,
            activebackground="#E5D8DB",
            cursor="hand2",
        )
        self.cancel_button.pack(side="left", padx=8)
        self.eat_button = tk.Button(
            buttons,
            text="确认吃掉",
            command=self.start_eating,
            font=(FONT, 11, "bold"),
            width=14,
            height=2,
            relief="flat",
            bg="#F48CA2",
            fg="white",
            activebackground="#E97791",
            activeforeground="white",
            cursor="hand2",
        )
        self.eat_button.pack(side="left", padx=8)

        self.animate()

    def close(self) -> None:
        if not self.busy:
            self.root.destroy()

    def start_eating(self) -> None:
        if not os.path.isfile(self.file_path):
            messagebox.showerror("奶娃找不到文件", "文件已经不在原位置了。", parent=self.root)
            self.close()
            return
        self.state = "eating"
        self.action_tick = self.tick
        self.busy = True
        self.eat_button.config(state="disabled")
        self.cancel_button.config(state="disabled")
        self.status.config(text="啊呜啊呜……奶娃正在品尝")

    def finish_eating(self) -> None:
        try:
            move_to_recycle_bin(self.file_path)
        except Exception as exc:
            self.state = "ready"
            self.busy = False
            self.eat_button.config(state="normal")
            self.cancel_button.config(state="normal")
            self.status.config(text="奶娃没吃到，文件还在原位置")
            messagebox.showerror(
                "没有吃掉",
                f"无法移入回收站，文件未改变。\n\n{exc}",
                parent=self.root,
            )
            return

        self.state = "laughing"
        self.action_tick = self.tick
        self.busy = False
        self.status.config(text="文件已进入回收站，奶娃开心得捧腹大笑！")
        self.cancel_button.pack_forget()
        self.eat_button.config(text="太好啦", state="normal", command=self.close)

    def animate(self) -> None:
        if not self.root.winfo_exists():
            return
        self.tick += 1
        if self.state == "eating" and self.tick - self.action_tick >= 25:
            self.finish_eating()
        self.draw()
        self.root.after(65, self.animate)

    def draw(self) -> None:
        c = self.canvas
        c.delete("all")
        t = self.tick
        bounce = math.sin(t * 0.16) * 4
        sprite_name = "normal"
        if self.state == "laughing":
            phase = (t - self.action_tick) // 3
            sprite_name = ("left", "normal", "right", "normal")[phase % 4]
            bounce = math.sin((t - self.action_tick) * 0.35) * 6
        y = bounce

        for x, sy, color in ((55, 55, "#F8C8D3"), (480, 78, "#C8B7ED"), (70, 285, "#F5D894"), (475, 295, "#AEDDD3")):
            pulse = 5 + math.sin(t * 0.12 + x) * 2
            c.create_line(x - pulse, sy, x + pulse, sy, fill=color, width=3)
            c.create_line(x, sy - pulse, x, sy + pulse, fill=color, width=3)
        c.create_oval(115, 330, 425, 352, fill="#EEDFDD")
        c.create_image(270, 183 + y, image=self.sprites[sprite_name])

        if self.state in ("eating", "laughing"):
            # 原图嘴巴较小，吞吃和大笑时叠加动态嘴型。
            mouth_height = 30 if self.state == "laughing" else 24
            c.create_oval(293, 59 - mouth_height / 2 + y, 326, 59 + mouth_height / 2 + y, fill="#633B35", outline="#49302E", width=2)
            c.create_arc(299, 60 + y, 320, 72 + y, start=180, extent=180, fill="#F58FA4", outline="")
        if self.state == "laughing":
            # 原图双手已抱着肚子，配合左右摇摆、笑泪和文字形成大笑动作。
            c.create_polygon(276, 50 + y, 267, 68 + y, 283, 65 + y, fill="#89CDE3")
            for text, x, angle in (("哈", 100, -12), ("哈", 442, 12)):
                c.create_text(x, 170 + y, text=text, font=(FONT, 28, "bold"), fill="#F48CA2", angle=angle)
            c.create_text(270, 22, text="哈哈哈哈！", font=(FONT, 20, "bold"), fill="#F48CA2")
        elif self.state == "ready":
            c.create_text(270, 22, text="嗷呜，想吃！", font=(FONT, 19, "bold"), fill="#D5A528")

        if self.state == "ready":
            self.draw_file(447, 195, 1.0)
        elif self.state == "eating":
            progress = min(1.0, (self.tick - self.action_tick) / 24)
            eased = 1 - (1 - progress) ** 3
            self.draw_file(447 - 137 * eased, 195 - 136 * eased, 1 - 0.9 * eased)

    def draw_file(self, x: float, y: float, scale: float) -> None:
        c = self.canvas
        w, h = 54 * scale, 68 * scale
        c.create_rectangle(x - w / 2 + 4, y - h / 2 + 5, x + w / 2 + 4, y + h / 2 + 5, fill="#DECFD2")
        c.create_rectangle(x - w / 2, y - h / 2, x + w / 2, y + h / 2, fill="#FFFDFC", outline="#B89DA7", width=max(1, round(2 * scale)))
        if scale > 0.45:
            c.create_line(x - w * 0.28, y - h * 0.12, x + w * 0.28, y - h * 0.12, fill="#C9B4BC", width=2)
            c.create_line(x - w * 0.28, y + h * 0.04, x + w * 0.2, y + h * 0.04, fill="#C9B4BC", width=2)
            c.create_text(x, y + h * 0.24, text="FILE", font=("Arial", max(5, round(8 * scale)), "bold"), fill="#E692A5")


class SettingsWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title(f"{APP_NAME} - 设置")
        root.resizable(False, False)
        root.configure(bg=BACKGROUND)
        center_window(root, 480, 390)

        tk.Label(root, text="奶", font=(FONT, 48, "bold"), fg="#D5A528", bg=BACKGROUND).pack(pady=(25, 2))
        tk.Label(root, text=APP_NAME, font=(FONT, 23, "bold"), fg=INK, bg=BACKGROUND).pack()
        tk.Label(
            root,
            text="安装后，右键任意文件即可召唤奶娃。\n文件只会移入回收站，不会被永久删除。",
            font=(FONT, 11),
            fg="#8B6D78",
            bg=BACKGROUND,
            justify="center",
        ).pack(pady=12)
        self.hint = tk.Label(root, text="", font=(FONT, 9), fg="#A07F8A", bg=BACKGROUND)
        self.hint.pack()

        buttons = tk.Frame(root, bg=BACKGROUND)
        buttons.pack(pady=22)
        self.install_button = tk.Button(
            buttons, text="安装右键菜单", command=self.install, font=(FONT, 11, "bold"),
            bg="#F48CA2", fg="white", activebackground="#E97791", activeforeground="white",
            relief="flat", width=15, height=2, cursor="hand2",
        )
        self.install_button.pack(side="left", padx=6)
        tk.Button(
            buttons, text="移除右键菜单", command=self.uninstall, font=(FONT, 11),
            bg="#EFE5E6", fg=INK, activebackground="#E5D8DB", relief="flat",
            width=15, height=2, cursor="hand2",
        ).pack(side="left", padx=6)
        tk.Label(
            root,
            text="Windows 11 如未直接显示，请点击“显示更多选项”。\n安装后请勿移动或重命名本程序。",
            font=(FONT, 9), fg="#A07F8A", bg=BACKGROUND, justify="center",
        ).pack()
        self.refresh()

    def refresh(self) -> None:
        installed = menu_is_installed()
        self.hint.config(text="当前状态：已安装" if installed else "当前状态：尚未安装")
        self.install_button.config(text="重新安装" if installed else "安装右键菜单")

    def install(self) -> None:
        try:
            install_menu()
        except OSError as exc:
            messagebox.showerror("安装失败", str(exc), parent=self.root)
            return
        self.refresh()
        messagebox.showinfo("安装成功", "现在右键一个文件，就能召唤奶娃啦！", parent=self.root)

    def uninstall(self) -> None:
        try:
            uninstall_menu()
        except OSError as exc:
            messagebox.showerror("移除失败", str(exc), parent=self.root)
            return
        self.refresh()
        messagebox.showinfo("已移除", "文件右键菜单已移除。", parent=self.root)


def launch_eater(file_path: str) -> None:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    name = Path(file_path).name
    if not os.path.isfile(file_path):
        messagebox.showerror("奶娃找不到文件", "请选择一个仍然存在的普通文件。", parent=root)
        root.destroy()
        return
    confirmed = messagebox.askyesno(
        "召唤奶娃",
        f"要召唤奶娃来吃掉这个文件吗？\n\n{name}\n\n下一步还会再次确认，文件只会移入回收站。",
        icon="question",
        parent=root,
    )
    if not confirmed:
        root.destroy()
        return
    root.attributes("-topmost", False)
    root.deiconify()
    NaiwaEaterWindow(root, os.path.abspath(file_path))
    root.mainloop()


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--eat":
        launch_eater(sys.argv[2])
        return
    if len(sys.argv) == 2 and sys.argv[1] == "--install-menu":
        install_menu()
        return
    if len(sys.argv) == 2 and sys.argv[1] == "--uninstall-menu":
        uninstall_menu()
        return
    root = tk.Tk()
    SettingsWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
