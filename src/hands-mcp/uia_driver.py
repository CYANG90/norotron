"""Real Windows UIA driver for NOROTRON Hands.

Windows only. Uses pywinauto (UIA backend) when installed, Pillow
ImageGrab for screenshots. Importing this module on non-Windows is safe;
constructing WindowsUIADriver raises a clear error off Windows.

Safety:
- observe only by default: screenshot bytes/hash, UIA tree snapshot
- act methods are called only through server.call ask-first gates
- no delete/send/spend/login/registry/shutdown actions exist here
- preserve desktop state: no icon, wallpaper, or shell changes
"""
import hashlib
import io
import platform


class DriverUnavailable(RuntimeError):
    pass


class WindowsUIADriver:
    def __init__(self, backend="uia"):
        if platform.system() != "Windows":
            raise DriverUnavailable("WindowsUIADriver requires Windows")
        try:
            from pywinauto import Desktop
        except ImportError as e:
            raise DriverUnavailable(
                "Install optional deps: pip install pywinauto pillow") from e
        self._desktop = Desktop(backend=backend)
        self.size = self._screen_size()

    def _screen_size(self):
        try:
            from PIL import ImageGrab
            img = ImageGrab.grab()
            return img.size
        except Exception:
            return None

    def screenshot(self) -> bytes:
        """Return PNG bytes. Caller decides storage; nothing uploads."""
        from PIL import ImageGrab
        img = ImageGrab.grab()
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    def screenshot_hash(self) -> str:
        return hashlib.sha256(self.screenshot()).hexdigest()

    def uia_tree(self, depth=2, limit=200):
        """Snapshot visible top-level windows and shallow children."""
        out = []
        for win in self._desktop.windows():
            try:
                item = {"title": win.window_text(),
                        "class": win.class_name(),
                        "rect": str(win.rectangle())}
                if depth > 1:
                    kids = []
                    for child in win.children()[:limit]:
                        kids.append({"title": child.window_text(),
                                     "class": child.class_name(),
                                     "control": child.element_info.control_type})
                    item["children"] = kids
                out.append(item)
            except Exception as e:
                out.append({"error": str(e)})
            if len(out) >= limit:
                break
        return out

    def find(self, title=None, control_type=None):
        for win in self._desktop.windows():
            for el in [win] + list(win.descendants()):
                try:
                    if title and title.lower() not in el.window_text().lower():
                        continue
                    if control_type and el.element_info.control_type != control_type:
                        continue
                    return el
                except Exception:
                    continue
        return None

    def act(self, tool, args):
        """Act tools. Only reached after server.call approval/scope gate."""
        args = args or {}
        if tool == "mouse_move":
            from pywinauto.mouse import move
            move(coords=(int(args["x"]), int(args["y"])))
            return {"moved": [args["x"], args["y"]]}
        if tool == "click":
            el = self.find(args.get("title"), args.get("control_type"))
            if el is not None:
                el.click_input()
                return {"clicked": el.window_text()}
            from pywinauto.mouse import click
            click(coords=(int(args["x"]), int(args["y"])))
            return {"clicked": [args["x"], args["y"]]}
        if tool == "type_text":
            from pywinauto.keyboard import send_keys
            send_keys(args["text"], with_spaces=True)
            return {"typed_chars": len(args["text"])}
        if tool == "press_key":
            from pywinauto.keyboard import send_keys
            send_keys(args["keys"])
            return {"pressed": args["keys"]}
        raise ValueError(f"unsupported act tool: {tool}")


def make_driver():
    return WindowsUIADriver()
