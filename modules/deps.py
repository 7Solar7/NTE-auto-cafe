"""Dependency validation for NTE Cafe bot."""
import importlib

REQUIRED_PACKAGES: dict[str, str] = {
    "cv2": "opencv-python-headless",
    "numpy": "numpy",
    "mss": "mss",
    "pydirectinput": "pydirectinput",
    "keyboard": "keyboard",
    "screeninfo": "screeninfo",
}


def check_dependencies() -> tuple[bool, dict[str, tuple[bool, str]]]:
    """Check all required dependencies are installed.

    Returns:
        ``(all_ok, details)`` where *details* maps import name to
        ``(found, version_string)``.
    """
    details: dict[str, tuple[bool, str]] = {}
    all_ok = True

    for import_name, package_name in REQUIRED_PACKAGES.items():
        try:
            mod = importlib.import_module(import_name)
            version = getattr(mod, "__version__", getattr(mod, "VERSION", "unknown"))
            details[import_name] = (True, str(version))
        except ImportError:
            details[import_name] = (False, "NOT INSTALLED")
            all_ok = False
            print(f"MISSING: {package_name} (import as '{import_name}') — pip install {package_name}")

    if all_ok:
        print("All dependencies OK")

    return all_ok, details


if __name__ == "__main__":
    ok, details = check_dependencies()
    print(f"All OK: {ok}")
    print(f"Packages: {len(details)}")
    for name, (found, ver) in details.items():
        status = "OK" if found else "MISSING"
        print(f"  {name}: {ver} [{status}]")
