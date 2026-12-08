# PyInstaller recipe for the IPECS desktop app. Run through build_desktop.bat / build_desktop.sh, or:
#     pyinstaller --noconfirm --clean desktop/ipecs.spec --distpath desktop/dist --workpath desktop/build
# Result: desktop/dist/IPECS/IPECS.exe (a folder app; starts much faster than a single-file .exe).
#
# Streamlit runs app.py and the pages in views/ as scripts, so PyInstaller cannot follow their imports by itself.
# This file therefore (1) ships the app's source folders as they are and (2) reads every import statement in them
# and bundles those modules. Secrets (.env), the database and receipt images are never put inside the program.
import ast
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files, copy_metadata

ROOT = Path(SPECPATH).resolve().parent
SOURCE_DIRS = ["views", "src", "utils", "components", "pwa", "training", "assets"]
OWN_PACKAGES = {"src", "utils", "views", "components", "training", "app", "desktop", "tests", "tools", "scripts"}
SKIP_PARTS = {"__pycache__", ".venv", "node_modules"}

# ---- 1. the app's own files, copied as they are
datas = [(str(ROOT / "app.py"), "."), (str(ROOT / ".streamlit" / "config.toml"), ".streamlit")]
for folder in SOURCE_DIRS:
    for f in (ROOT / folder).rglob("*"):
        if f.is_file() and not (SKIP_PARTS & set(f.parts)) and f.suffix != ".pyc":
            datas.append((str(f), str(f.parent.relative_to(ROOT))))
for model in (ROOT / "data").glob("*.pkl"):          # trained models; copied to the user folder on first start
    datas.append((str(model), "data"))

# ---- 2. every module the app imports
hiddenimports = set()
py_files = [ROOT / "app.py"] + [f for d in ["views", "src", "utils", "training"] for f in (ROOT / d).rglob("*.py")]
for f in py_files:
    tree = ast.parse(f.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names = [node.module] + [f"{node.module}.{a.name}" for a in node.names if a.name != "*"]
        else:
            continue
        for name in names:
            if name.split(".")[0] not in OWN_PACKAGES:
                hiddenimports.add(name)

binaries = []
for pkg in ["streamlit", "prophet", "cmdstanpy", "plotly"]:      # packages with data files / dynamic imports
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports.update(h)
datas += collect_data_files("certifi")                          # HTTPS certificates for Gemini and Supabase
for pkg in ["streamlit", "prophet", "cmdstanpy", "plotly", "pandas", "scikit-learn", "supabase", "postgrest",
            "storage3", "realtime", "supabase_auth", "gotrue", "supafunc", "supabase_functions", "httpx",
            "reportlab", "openpyxl", "requests", "pywebview"]:
    try:                                                         # some libraries read their own version at start-up
        datas += copy_metadata(pkg)
    except Exception:
        pass

a = Analysis(
    [str(ROOT / "desktop" / "ipecs_desktop.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=sorted(hiddenimports) + ["webview"],
    excludes=["tkinter", "IPython", "pytest", "notebook"],
    noarchive=False,
)
pyz = PYZ(a.pure)
icon = ROOT / "desktop" / ("ipecs.ico" if sys.platform == "win32" else "ipecs.png")
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="IPECS",
    console=False,                  # no black terminal window
    icon=str(icon) if icon.exists() else None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="IPECS")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="IPECS.app", icon=str(icon) if icon.exists() else None, bundle_identifier="my.ums.ipecs")
