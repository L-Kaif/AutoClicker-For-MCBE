import random
import ctypes
from ctypes import wintypes
import time
import threading

logo = '''
 █████╗ ██╗   ██╗████████╗ ██████╗  ██████╗██╗     ██╗ ██████╗██╗  ██╗███████╗██████╗
██╔══██╗██║   ██║╚══██╔══╝██╔═══██╗██╔════╝██║     ██║██╔════╝██║ ██╔╝██╔════╝██╔══██╗
███████║██║   ██║   ██║   ██║   ██║██║     ██║     ██║██║     █████╔╝ █████╗  ██████╔╝
██╔══██║██║   ██║   ██║   ██║   ██║██║     ██║     ██║██║     ██╔═██╗ ██╔══╝  ██╔══██╗
██║  ██║╚██████╔╝   ██║   ╚██████╔╝╚██████╗███████╗██║╚██████╗██║  ██╗███████╗██║  ██║
╚═╝  ╚═╝ ╚═════╝    ╚═╝    ╚═════╝  ╚═════╝╚══════╝╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝
'''

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.GetAsyncKeyState.argtypes = [wintypes.INT]
user32.GetAsyncKeyState.restype = ctypes.c_short

user32.DefWindowProcW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM
]
user32.DefWindowProcW.restype = ctypes.c_ssize_t

user32.GetRawInputData.argtypes = [
    wintypes.LPARAM,
    wintypes.UINT,
    wintypes.LPVOID,
    ctypes.POINTER(wintypes.UINT),
    wintypes.UINT
]
user32.GetRawInputData.restype = wintypes.UINT


# -------------- CONFIG --------------

HOLD_THRESHOLD = 0.11   # how long the left mouse button needs to be held to start autoclicking
RIGHT_HOLD_THRESHOLD = 0.01


# LEFT CLICK SPEED
LEFT_MIN_CPS = 16
LEFT_MAX_CPS = 25

# RIGHT CLICK SPEED
RIGHT_MIN_CPS = 40
RIGHT_MAX_CPS = 50

WM_INPUT = 0x00FF
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_QUIT = 0x0012

RIDEV_INPUTSINK = 0x00000100
RIM_TYPEMOUSE = 0

RID_INPUT = 0x10000003
RIDI_DEVICENAME = 0x20000007

RI_MOUSE_LEFT_BUTTON_DOWN = 0x0001
RI_MOUSE_LEFT_BUTTON_UP = 0x0002

RI_MOUSE_RIGHT_BUTTON_DOWN = 0x0004
RI_MOUSE_RIGHT_BUTTON_UP = 0x0008

MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010

INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004


# -------------- STRUCTURES --------------

ULONG_PTR = ctypes.c_size_t

class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [
        ("usUsagePage", wintypes.USHORT),
        ("usUsage", wintypes.USHORT),
        ("dwFlags", wintypes.DWORD),
        ("hwndTarget", wintypes.HWND)
    ]

class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        ("dwType", wintypes.DWORD),
        ("dwSize", wintypes.DWORD),
        ("hDevice", wintypes.HANDLE),
        ("wParam", ULONG_PTR)
    ]

class RAWMOUSE_BUTTONS(ctypes.Union):
    _fields_ = [
        ("ulButtons", wintypes.ULONG),
        ("buttons", wintypes.ULONG)
    ]

class RAWMOUSE(ctypes.Structure):
    _fields_ = [
        ("usFlags", wintypes.USHORT),
        ("buttons", RAWMOUSE_BUTTONS),
        ("ulRawButtons", wintypes.ULONG),
        ("lLastX", wintypes.LONG),
        ("lLastY", wintypes.LONG),
        ("ulExtraInformation", wintypes.ULONG)
    ]

class RAWINPUTDATA(ctypes.Union):
    _fields_ = [
        ("mouse", RAWMOUSE)
    ]

class RAWINPUT(ctypes.Structure):
    _fields_ = [
        ("header", RAWINPUTHEADER),
        ("data", RAWINPUTDATA)
    ]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR)
    ]

class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", INPUT_UNION)
    ]

user32.mouse_event.argtypes = [
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.DWORD,
    ULONG_PTR
]

user32.mouse_event.restype = None

# -------------- STATE --------------

held = threading.Event()
running = threading.Event()
running.set()

left_enabled = threading.Event()
right_enabled = threading.Event()

press_start = None
click_lock = threading.Lock()

right_held = threading.Event()
right_press_start = None


# -------------- SEND INPUT --------------

def send_mouse(flag):
    ctypes.set_last_error(0)

    user32.mouse_event(
        flag,
        0,
        0,
        0,
        0
    )
    # print("Sent mouse_event")
    return 1

def send_click():
    down = send_mouse(MOUSEEVENTF_LEFTDOWN)
    time.sleep(0.009)
    up = send_mouse(MOUSEEVENTF_LEFTUP)
    return down and up

def send_right_click():
    down = send_mouse(MOUSEEVENTF_RIGHTDOWN)
    time.sleep(0.009)
    up = send_mouse(MOUSEEVENTF_RIGHTUP)
    return down and up

# -------------- RAW INPUT --------------

def get_raw_input(lparam):
    size = wintypes.UINT(0)
    header_size = ctypes.sizeof(RAWINPUTHEADER)

    user32.GetRawInputData(
        lparam,
        RID_INPUT,
        None,
        ctypes.byref(size),
        header_size
    )

    if not size.value:
        return None

    buffer = ctypes.create_string_buffer(size.value)

    result = user32.GetRawInputData(
        lparam,
        RID_INPUT,
        buffer,
        ctypes.byref(size),
        header_size
    )

    if result == 0xFFFFFFFF:
        return None

    return ctypes.cast(
        buffer,
        ctypes.POINTER(RAWINPUT)
    ).contents

# -------------- WINDOW --------------

LRESULT = ctypes.c_ssize_t

WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM
)

class WNDCLASS(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HANDLE),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HANDLE),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR)
    ]

@WNDPROC
def window_proc(hwnd, msg, wparam, lparam):
    global press_start, right_press_start

    if msg == WM_INPUT:
        raw = get_raw_input(lparam)

        if (
                raw
                and raw.header.dwType == RIM_TYPEMOUSE
                and raw.header.hDevice
        ):
            # print(f"[DEVICE] Physical mouse: {raw.header.hDevice}")
            flags = raw.data.mouse.buttons.ulButtons

            if flags & RI_MOUSE_LEFT_BUTTON_DOWN:
                if not held.is_set():
                    held.set()
                    press_start = time.perf_counter()
                    # print("[PHYSICAL] LEFT DOWN")

            if flags & RI_MOUSE_LEFT_BUTTON_UP:
                if held.is_set():
                    # duration = time.perf_counter() - press_start
                    held.clear()
                    press_start = None
                    # print(f"[PHYSICAL] LEFT UP ({duration:.3f}s)")
                    # print("[AUTO] STOPPED")

            if flags & RI_MOUSE_RIGHT_BUTTON_DOWN:
                if not right_held.is_set():
                    right_press_start = time.perf_counter()
                    right_held.set()
                    # print("[PHYSICAL] RIGHT DOWN")
            if flags & RI_MOUSE_RIGHT_BUTTON_UP:
                if right_held.is_set():
                    right_held.clear()
                    duration = time.perf_counter() - right_press_start
                    right_press_start = None
                    # print(f"[PHYSICAL] RIGHT UP ({duration:.3f}s)")
                    # print("[AUTO] RIGHT SyTOPPED")

        user32.DefWindowProcW(hwnd, msg, wparam, lparam)
        return 0

    if msg == WM_CLOSE:
        user32.DestroyWindow(hwnd)
        return 0

    if msg == WM_DESTROY:
        user32.PostQuitMessage(0)
        return 0

    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

# -------------- CLICK THREAD --------------

def click_loop():
    activated = False

    while running.is_set():
        if held.is_set() and left_enabled.is_set():
            elapsed = time.perf_counter() - press_start

            if elapsed >= HOLD_THRESHOLD:
                if not activated:
                    activated = True
                    # print("[AUTO] STARTED")

                with click_lock:
                    send_click()

                # With The loggers
                # with click_lock:
                #     if send_click():
                #         print("[AUTO] CLICK SENT")
                #     else:
                #         print("[ERROR] SendInput failed")

                cps = random.uniform(LEFT_MIN_CPS, LEFT_MAX_CPS)
                time.sleep(1.0 / cps)
            else:
                time.sleep(0.001)
        else:
            activated = False
            time.sleep(0.001)

def right_click_loop():
    activated = False

    while running.is_set():
        if right_held.is_set() and right_enabled.is_set():
            elapsed = time.perf_counter() - right_press_start

            if elapsed >= RIGHT_HOLD_THRESHOLD:
                if not activated:
                    activated = True
                    # print("[AUTO] RIGHT STARTED")

                with click_lock:
                    send_right_click()

                # With The Logger
                # with click_lock:
                #     if send_right_click():
                #         print("[AUTO] RIGHT CLICK SENT")

                cps = random.uniform(RIGHT_MIN_CPS, RIGHT_MAX_CPS)
                time.sleep(1.0 / cps)
            else:
                time.sleep(0.001)
        else:
            activated = False
            time.sleep(0.001)

def keyboard_loop():
    y_was_down = False
    f_was_down = False

    while running.is_set():
        y_down = bool(user32.GetAsyncKeyState(ord("Y")) & 0x8000)
        f_down = bool(user32.GetAsyncKeyState(ord("F")) & 0x8000)

        # Y toggles RIGHT autoclicking only
        if y_down and not y_was_down:
            if right_enabled.is_set():
                right_enabled.clear()
                print("RIGHT AUTO OFF")
            else:
                right_enabled.set()
                print("RIGHT AUTO ON")

        # F toggles BOTH autoclickers
        if f_down and not f_was_down:
            if left_enabled.is_set():
                left_enabled.clear()
                print("LEFT AUTO OFF")
            else:
                left_enabled.set()
                print("LEFT AUTO ON")

        y_was_down = y_down
        f_was_down = f_down

        time.sleep(0.01)


# -------------- MAIN --------------

def main():
    hinstance = kernel32.GetModuleHandleW(None)

    wc = WNDCLASS()
    wc.lpfnWndProc = window_proc
    wc.hInstance = hinstance
    wc.lpszClassName = "RawMouseAutoclicker"

    atom = user32.RegisterClassW(ctypes.byref(wc))

    if not atom:
        raise ctypes.WinError(ctypes.get_last_error())

    hwnd = user32.CreateWindowExW(
        0,
        wc.lpszClassName,
        "Raw Mouse Receiver",
        0,
        0, 0, 0, 0,
        None, None, hinstance, None
    )

    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())

    device = RAWINPUTDEVICE(
        0x01,       # Generic Desktop
        0x02,       # Mouse
        RIDEV_INPUTSINK,
        hwnd
    )

    if not user32.RegisterRawInputDevices(
        ctypes.byref(device),
        1,
        ctypes.sizeof(RAWINPUTDEVICE)
    ):
        raise ctypes.WinError(ctypes.get_last_error())

    print(logo)
    print("Hold LEFT or RIGHT mouse button to autoclick.")
    print("Press Y to toggle RIGHT AUTO ON/OFF.")
    print("Press F to toggle LEFT AUTO ON/OFF.")

    thread = threading.Thread(target=click_loop)
    thread.start()

    right_thread = threading.Thread(target=right_click_loop)
    right_thread.start()

    keyboard_thread = threading.Thread(target=keyboard_loop)
    keyboard_thread.start()

    msg = wintypes.MSG()

    while running.is_set():
        result = user32.GetMessageW(
            ctypes.byref(msg), None, 0, 0
        )

        if result <= 0:
            break

        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))

    running.clear()
    held.clear()
    thread.join()
    right_held.clear()
    right_thread.join()
    keyboard_thread.join()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        running.clear()
        print("Stopped.")
