"""Record mouse position on each click. Ctrl+C to stop."""
import sys

try:
    from pynput import mouse
except ImportError:
    print("pip install pynput")
    sys.exit(1)

SCREEN_W, SCREEN_H = 1920, 1080

print(f"Screen: {SCREEN_W}x{SCREEN_H}")
print("Click anywhere to record position. Ctrl+C to stop.\n")

def on_click(x, y, button, pressed):
    if not pressed:
        return
    rx, ry = x / SCREEN_W, y / SCREEN_H
    print(f"  px=({x:4d}, {y:4d})  ratio=({rx:.6f}, {ry:.6f})")

with mouse.Listener(on_click=on_click) as listener:
    try:
        listener.join()
    except KeyboardInterrupt:
        print("\nDone.")
