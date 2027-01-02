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


# LEFT CLICK SPEED
LEFT_MIN_CPS = 16
LEFT_MAX_CPS = 20

# RIGHT CLICK SPEED
RIGHT_MIN_CPS = 40
RIGHT_MAX_CPS = 42

WM_INPUT = 0x00FF
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_QUIT = 0x0012

RIDEV_INPUTSINK = 0x00000100
RIM_TYPEMOUSE = 0
RID_INPUT = 0x10000003

RI_MOUSE_LEFT_BUTTON_DOWN = 0x0001
RI_MOUSE_LEFT_BUTTON_UP = 0x0002

RI_MOUSE_RIGHT_BUTTON_DOWN = 0x0004
RI_MOUSE_RIGHT_BUTTON_UP = 0x0008

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010

WH_KEYBOARD_LL = 13

WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105

VK_F = 0x46
VK_Y = 0x59

INPUT_MOUSE = 0

class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


HOOKPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    ctypes.c_int,
    wintypes.WPARAM,
    wintypes.LPARAM
)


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

user32.SetWindowsHookExW.argtypes = [
    ctypes.c_int,
    HOOKPROC,
    wintypes.HINSTANCE,
    wintypes.DWORD
]
user32.SetWindowsHookExW.restype = wintypes.HANDLE

user32.CallNextHookEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_int,
    wintypes.WPARAM,
    wintypes.LPARAM
]
user32.CallNextHookEx.restype = ctypes.c_ssize_t

user32.UnhookWindowsHookEx.argtypes = [
    wintypes.HANDLE
]
user32.UnhookWindowsHookEx.restype = wintypes.BOOL


# -------------- STATE --------------

running = threading.Event()
running.set()

click_condition = threading.Condition()
click_lock = threading.Lock()

left_held = threading.Event()
right_held = threading.Event()

left_enabled = threading.Event()
right_enabled = threading.Event()

left_press_start = None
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
    time.sleep(random.uniform(0.008, 0.012))
    up = send_mouse(MOUSEEVENTF_LEFTUP)
    return down and up

def send_right_click():
    down = send_mouse(MOUSEEVENTF_RIGHTDOWN)
    time.sleep(random.uniform(0.008, 0.012))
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
    global left_press_start, right_press_start

    if msg == WM_INPUT:
        raw = get_raw_input(lparam)

        if (
                raw
                and raw.header.dwType == RIM_TYPEMOUSE
                and raw.header.hDevice
        ):
            flags = raw.data.mouse.buttons.ulButtons

            # LEFT BUTTON
            if flags & RI_MOUSE_LEFT_BUTTON_DOWN:
                with click_condition:
                    if not left_held.is_set():
                        left_press_start = time.perf_counter()
                        left_held.set()
                        click_condition.notify_all()

            if flags & RI_MOUSE_LEFT_BUTTON_UP:
                with click_condition:
                    left_held.clear()
                    left_press_start = None
                    click_condition.notify_all()

            # RIGHT BUTTON
            if flags & RI_MOUSE_RIGHT_BUTTON_DOWN:
                with click_condition:
                    if not right_held.is_set():
                        right_press_start = time.perf_counter()
                        right_held.set()
                        click_condition.notify_all()

            if flags & RI_MOUSE_RIGHT_BUTTON_UP:
                with click_condition:
                    right_held.clear()
                    right_press_start = None
                    click_condition.notify_all()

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
    while running.is_set():
        with click_condition:
            while running.is_set() and not (
                left_held.is_set() and left_enabled.is_set()
            ):
                click_condition.wait()

            if not running.is_set():
                break

            if left_press_start is None:
                continue

            elapsed = time.perf_counter() - left_press_start

            if elapsed < HOLD_THRESHOLD:
                click_condition.wait(
                    timeout=HOLD_THRESHOLD - elapsed
                )
                continue

        with click_lock:
            if not (
                running.is_set()
                and left_held.is_set()
                and left_enabled.is_set()
            ):
                continue

            send_click()

        cps = random.uniform(LEFT_MIN_CPS, LEFT_MAX_CPS)

        with click_condition:
            click_condition.wait(timeout= (random.uniform(0.65, 0.70)) / cps)

def right_click_loop():
    while running.is_set():
        with click_condition:
            while running.is_set() and not (
                right_held.is_set() and right_enabled.is_set()
            ):
                click_condition.wait()

            if not running.is_set():
                break

            if right_press_start is None:
                continue

            elapsed = time.perf_counter() - right_press_start

            if elapsed < HOLD_THRESHOLD:
                click_condition.wait(
                    timeout=HOLD_THRESHOLD - elapsed
                )
                continue

        with click_lock:
            if not (
                running.is_set()
                and right_held.is_set()
                and right_enabled.is_set()
            ):
                continue

            send_right_click()

        cps = random.uniform(RIGHT_MIN_CPS, RIGHT_MAX_CPS)

        with click_condition:
            click_condition.wait(timeout= (random.uniform(0.65, 0.70)) / cps)

f_was_down = False
y_was_down = False

def keyboard_proc(nCode, wParam, lParam):
    global f_was_down, y_was_down

    if nCode >= 0:
        key = ctypes.cast(
            lParam,
            ctypes.POINTER(KBDLLHOOKSTRUCT)
        ).contents

        # F toggles LEFT autoclicker only
        if key.vkCode == VK_F:
            if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                if not f_was_down:
                    f_was_down = True

                    if left_enabled.is_set():
                        left_enabled.clear()
                        print("LEFT AUTO OFF")
                    else:
                        left_enabled.set()
                        print("LEFT AUTO ON")

                    with click_condition:
                        click_condition.notify_all()

            elif wParam in (WM_KEYUP, WM_SYSKEYUP):
                f_was_down = False

        # Y toggles RIGHT autoclicker only
        elif key.vkCode == VK_Y:
            if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                if not y_was_down:
                    y_was_down = True

                    if right_enabled.is_set():
                        right_enabled.clear()
                        print("RIGHT AUTO OFF")
                    else:
                        right_enabled.set()
                        print("RIGHT AUTO ON")

                    with click_condition:
                        click_condition.notify_all()

            elif wParam in (WM_KEYUP, WM_SYSKEYUP):
                y_was_down = False

    return user32.CallNextHookEx(None, nCode, wParam, lParam)


keyboard_callback = HOOKPROC(keyboard_proc)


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

    msg = wintypes.MSG()

    keyboard_hook = user32.SetWindowsHookExW(
        WH_KEYBOARD_LL,
        keyboard_callback,
        None,
        0
    )

    if not keyboard_hook:
        raise ctypes.WinError(ctypes.get_last_error())

    while running.is_set():
        result = user32.GetMessageW(
            ctypes.byref(msg), None, 0, 0
        )

        if result <= 0:
            break

        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))

    running.clear()
    left_held.clear()
    right_held.clear()

    with click_condition:
        click_condition.notify_all()

    thread.join()
    right_thread.join()

    user32.UnhookWindowsHookEx(keyboard_hook)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        running.clear()

        left_held.clear()
        right_held.clear()

        with click_condition:
            click_condition.notify_all()

        print("Stopped.")
