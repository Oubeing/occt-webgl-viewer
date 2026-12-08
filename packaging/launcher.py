# -*- coding: utf-8 -*-
"""OCCT WebGL Viewer - self-contained Windows launcher.

双击 exe 后：
  1. 在 127.0.0.1 的随机空闲端口上启动内嵌静态服务器（资源已打包进 exe）；
  2. 自动用默认浏览器打开查看器；
  3. 窗口中显示地址，并提供"打开查看器 / 退出"按钮。关闭窗口即停止服务。

不依赖 Python、tkinter、外部 HTTP 服务或任何第三方运行时。
"""

import ctypes
from ctypes import wintypes
import http.server
import os
import socketserver
import sys
import threading
import urllib.parse
from pathlib import Path

APP_TITLE = "OCCT WebGL Viewer"
APP_CLASS = "OCCTWebGLViewerLauncher"

WM_COMMAND = 0x0111
WM_DESTROY = 0x0002
WM_TIMER = 0x0113
BN_CLICKED = 0
ID_BTN_OPEN = 1001
ID_BTN_QUIT = 1002
ID_TIMER_OPEN = 1

WS_CHILD = 0x40000000
WS_VISIBLE = 0x10000000
WS_OVERLAPPEDWINDOW = 0x00CF0000
BS_PUSHBUTTON = 0x00000000
SS_LEFT = 0x00000000
CW_USEDEFAULT = 0x80000000
SW_SHOWNORMAL = 1
COLOR_WINDOW = 5
MB_ICONERROR = 0x0010

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT,
                             wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", wintypes.INT),
        ("cbWndExtra", wintypes.INT),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wintypes.ATOM
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    wintypes.INT, wintypes.INT, wintypes.INT, wintypes.INT,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
user32.CreateWindowExW.restype = wintypes.HWND
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT,
                                 wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                               wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = LRESULT
user32.SetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPCWSTR]
user32.SetWindowTextW.restype = wintypes.BOOL
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND,
                              wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = wintypes.BOOL
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL
user32.PostQuitMessage.argtypes = [wintypes.INT]
user32.ShowWindow.argtypes = [wintypes.HWND, wintypes.INT]
user32.UpdateWindow.argtypes = [wintypes.HWND]
user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
user32.SetTimer.restype = ctypes.c_size_t
user32.KillTimer.argtypes = [wintypes.HWND, ctypes.c_size_t]
user32.GetSystemMetrics.argtypes = [wintypes.INT]
user32.GetSystemMetrics.restype = wintypes.INT
gdi32.GetStockObject.argtypes = [wintypes.INT]
gdi32.GetStockObject.restype = wintypes.HGDIOBJ
user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR,
                              wintypes.LPCWSTR, wintypes.UINT]
user32.MessageBoxW.restype = wintypes.INT
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HINSTANCE
shell32.ShellExecuteW.argtypes = [wintypes.HWND, wintypes.LPCWSTR,
                                 wintypes.LPCWSTR, wintypes.LPCWSTR,
                                 wintypes.LPCWSTR, wintypes.INT]
shell32.ShellExecuteW.restype = wintypes.HINSTANCE


def resource_dir() -> Path:
    """PyInstaller onefile 把 --add-data 解到 _MEIPASS；源码运行则用工程 dist/。"""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass) / "dist"
    return Path(__file__).resolve().parent.parent / "dist"


RES_DIR = resource_dir()
SERVER = None
PORT = 0
URL = ""
HINST = None
HFONT = None
HWND_MAIN = None
HWND_URL = None
WNDPROC_REF = None  # 保持回调引用，防止被 GC 回收

MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".wasm": "application/wasm",
    ".brep": "application/octet-stream",
    ".png": "image/png",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}


class QuietHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        try:
            request_path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
            if request_path in ("", "/"):
                request_path = "/index.html"
            relative = request_path.lstrip("/").replace("/", os.sep)
            root = RES_DIR.resolve()
            target = (root / relative).resolve()
            if target != root and root not in target.parents:
                self.send_error(403)
                return
            if not target.is_file():
                self.send_error(404)
                return
            payload = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", MIME.get(target.suffix.lower(),
                                                       "application/octet-stream"))
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            try:
                self.send_error(500)
            except Exception:
                pass

    def do_HEAD(self):
        self.do_GET()


class ThreadedServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_server():
    global SERVER, PORT, URL
    SERVER = ThreadedServer(("127.0.0.1", 0), QuietHandler)
    PORT = SERVER.server_address[1]
    URL = "http://127.0.0.1:%d/" % PORT
    threading.Thread(target=SERVER.serve_forever, kwargs={"poll_interval": 0.1},
                     daemon=True).start()


def open_browser():
    # ShellExecute 走系统默认浏览器；URL 参数传 None 才能正确解析成 http 地址。
    shell32.ShellExecuteW(None, "open", URL, None, None, SW_SHOWNORMAL)


def make_control(parent, cls, text, x, y, w, h, style, cid=0):
    hwnd = user32.CreateWindowExW(0, cls, text,
                                  WS_CHILD | WS_VISIBLE | style,
                                  x, y, w, h, parent, cid, HINST, None)
    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())
    user32.SendMessageW(hwnd, 0x0030, HFONT, 0)  # WM_SETFONT
    return hwnd


def wndproc(hwnd, msg, wparam, lparam):
    global HWND_MAIN, HWND_URL
    if msg == WM_COMMAND:
        command = wparam & 0xFFFF
        if command == ID_BTN_OPEN:
            open_browser()
        elif command == ID_BTN_QUIT:
            user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
    elif msg == WM_TIMER:
        if wparam == ID_TIMER_OPEN:
            user32.KillTimer(hwnd, ID_TIMER_OPEN)
            open_browser()
    elif msg == WM_DESTROY:
        user32.PostQuitMessage(0)
        return 0
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def create_window():
    global HINST, HFONT, HWND_MAIN, HWND_URL, WNDPROC_REF
    HINST = kernel32.GetModuleHandleW(None)
    HFONT = gdi32.GetStockObject(17)  # DEFAULT_GUI_FONT
    WNDPROC_REF = WNDPROC(wndproc)

    wc = WNDCLASSW()
    wc.style = 0
    wc.lpfnWndProc = WNDPROC_REF
    wc.cbClsExtra = 0
    wc.cbWndExtra = 0
    wc.hInstance = HINST
    wc.hIcon = None
    wc.hCursor = None
    wc.hbrBackground = wintypes.HBRUSH(COLOR_WINDOW + 1)
    wc.lpszMenuName = None
    wc.lpszClassName = APP_CLASS
    if not user32.RegisterClassW(ctypes.byref(wc)):
        if ctypes.get_last_error() != 1410:  # ERROR_CLASS_ALREADY_EXISTS
            raise ctypes.WinError(ctypes.get_last_error())

    width, height = 470, 250
    x = (user32.GetSystemMetrics(0) - width) // 2
    y = (user32.GetSystemMetrics(1) - height) // 2
    hwnd = user32.CreateWindowExW(0, APP_CLASS, APP_TITLE,
                                  WS_OVERLAPPEDWINDOW,
                                  x, y, width, height, None, None, HINST, None)
    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())
    HWND_MAIN = hwnd

    make_control(hwnd, "Static", "Open CASCADE 7.9.0 - WebGL Viewer",
                 22, 20, 420, 26, SS_LEFT)
    make_control(hwnd, "Static",
                 "内嵌服务器已启动，查看器将在默认浏览器中打开。\n"
                 "关闭本窗口即停止服务。",
                 22, 56, 420, 44, SS_LEFT)
    HWND_URL = make_control(hwnd, "Static", URL, 22, 108, 420, 24, SS_LEFT)
    make_control(hwnd, "Button", "打开查看器", 22, 152, 200, 38,
                 BS_PUSHBUTTON, ID_BTN_OPEN)
    make_control(hwnd, "Button", "退出", 242, 152, 200, 38,
                 BS_PUSHBUTTON, ID_BTN_QUIT)

    user32.ShowWindow(hwnd, SW_SHOWNORMAL)
    user32.UpdateWindow(hwnd)
    user32.SetTimer(hwnd, ID_TIMER_OPEN, 600, None)
    return hwnd


def message_loop():
    msg = wintypes.MSG()
    while True:
        result = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if result <= 0:
            break
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))


def main():
    index = RES_DIR / "index.html"
    if not index.is_file():
        raise RuntimeError("打包资源缺失: %s" % index)
    start_server()
    create_window()
    try:
        message_loop()
    finally:
        try:
            SERVER.shutdown()
            SERVER.server_close()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        try:
            user32.MessageBoxW(None, str(exc), APP_TITLE + " - 启动失败", MB_ICONERROR)
        except Exception:
            pass
