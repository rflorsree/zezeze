"""Mueve brevemente el puntero de Windows tras 15 segundos de inactividad."""

import ctypes
from ctypes import wintypes
import time


IDLE_SECONDS = 15
INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_MOVE_NOCOALESCE = 0x2000


class LastInputInfo(ctypes.Structure):
    _fields_ = [("size", wintypes.UINT), ("tick", wintypes.DWORD)]


class MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouse_data", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra_info", ctypes.c_size_t),
    ]


class Input(ctypes.Structure):
    # MOUSEINPUT es el miembro más grande de la unión INPUT de Win32.
    _fields_ = [("type", wintypes.DWORD), ("mouse", MouseInput)]


user32 = ctypes.WinDLL("user32")
kernel32 = ctypes.WinDLL("kernel32")

user32.GetLastInputInfo.argtypes = (ctypes.POINTER(LastInputInfo),)
user32.GetLastInputInfo.restype = wintypes.BOOL
user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(Input), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT
kernel32.GetTickCount.argtypes = ()
kernel32.GetTickCount.restype = wintypes.DWORD


def idle_seconds():
    last_input = LastInputInfo(size=ctypes.sizeof(LastInputInfo))
    if not user32.GetLastInputInfo(ctypes.byref(last_input)):
        raise OSError("Windows no pudo consultar el tiempo de inactividad.")

    # La resta de 32 bits también funciona cuando el contador vuelve a cero.
    elapsed_ms = ctypes.c_uint32(kernel32.GetTickCount() - last_input.tick).value
    return elapsed_ms / 1000


def move_mouse():
    flags = MOUSEEVENTF_MOVE | MOUSEEVENTF_MOVE_NOCOALESCE
    moves = (Input * 2)(
        Input(INPUT_MOUSE, MouseInput(dx=1, flags=flags)),
        Input(INPUT_MOUSE, MouseInput(dx=-1, flags=flags)),
    )
    return user32.SendInput(len(moves), moves, ctypes.sizeof(Input)) == len(moves)


def main():
    print(f"En ejecución. Movimiento tras {IDLE_SECONDS} s de inactividad.")
    print("Pulsa Ctrl+C en esta ventana para salir.")
    last_attempt = time.monotonic() - IDLE_SECONDS
    failure_reported = False
    try:
        while True:
            now = time.monotonic()
            if now - last_attempt >= IDLE_SECONDS and idle_seconds() >= IDLE_SECONDS:
                last_attempt = now
                moved = move_mouse()
                if not moved and not failure_reported:
                    print("Windows no aceptó el movimiento. Se volverá a intentar.")
                failure_reported = not moved
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nDetenido.")


if __name__ == "__main__":
    main()
