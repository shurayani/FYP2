# IPECS desktop app (laptop version)

The laptop version of IPECS as a normal Windows program: double-click **IPECS**, a window opens, no browser
tab and no terminal. It is the same app as `streamlit run app.py` (same pages, same database, works offline).

## How it works

```
IPECS.exe ──starts──▶ Streamlit server for app.py (127.0.0.1, random free port, this laptop only)
    │                              ▲
    └──native window (WebView2)────┘   closing the window stops the server
```

* Nothing is opened to the network; only this laptop can reach the server.
* Offline use is unchanged: data is in the local SQLite database; Gemini scanning and Supabase sync need internet.
* The phone uses the hosted mobile version as before and syncs through Supabase.

## Try it without building (fastest)

Double-click `desktop\run_desktop.bat` (or run `python desktop\ipecs_desktop.py` in the VS Code terminal).
It uses the project's own `data\` folder, the same as `streamlit run app.py`.

## Build IPECS.exe (Windows)

1. Run `setup_windows.bat` once, if you have not already.
2. Double-click `desktop\build_desktop.bat` (3–10 minutes the first time).
3. Open **IPECS** from the new Desktop shortcut.

The build script copies your current `.env`, `data\ipecs.db` and receipt images to `%LOCALAPPDATA%\IPECS`
the first time, because the program keeps its data there (the program folder may be read-only).

| Where | What |
|---|---|
| `desktop\dist\IPECS\` | the program (about 500–800 MB: Python, Streamlit, Prophet, scikit-learn, OpenCV) |
| `%LOCALAPPDATA%\IPECS\.env` | Gemini and Supabase keys (never inside the program) |
| `%LOCALAPPDATA%\IPECS\data\` | `ipecs.db`, trained models, settings |
| `%LOCALAPPDATA%\IPECS\receipts\` | receipt images |
| `%LOCALAPPDATA%\IPECS\logs\ipecs_server.log` | details if the app cannot start |

## Installer for another laptop (optional)

Install [Inno Setup](https://jrsoftware.org/isinfo.php), open `desktop\installer.iss`, press **Compile**.
You get `desktop\Output\IPECS_Setup.exe` (Start menu entry, optional Desktop shortcut, uninstall from
"Installed apps"). On the other laptop, put a `.env` in `%LOCALAPPDATA%\IPECS` to turn on scanning and sync;
without it IPECS still works offline (manual entry, budgets, forecasts, alerts, reports).

## Notes

* Needs Microsoft Edge WebView2, which is built into Windows 10 and 11. If the window cannot open, IPECS opens
  in the normal browser instead.
* Windows SmartScreen may warn "unknown publisher" the first time because the .exe is not code-signed.
  Choose **More info → Run anyway**.
* After changing the code, run `build_desktop.bat` again to update IPECS.exe. Your data is not touched.
* macOS / Linux: `desktop/build_desktop.sh` (data in `~/Library/Application Support/IPECS` or
  `~/.local/share/IPECS`).
