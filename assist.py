import os
import re
import sys
import shlex
import math
import shutil
import webbrowser
import subprocess
from datetime import datetime
from pathlib import Path
import psutil
import wikipedia
import pyjokes
import pywhatkit

IS_WINDOWS = (os.name == "nt")

def say(msg: str) -> None:
    print(f"Assistant: {msg}")

def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())

APP_REGISTRY = {
    # fast launching
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
}

COMMON_SEARCH_DIRS = [
    r"C:\Windows\System32",
    r"C:\Windows",
    r"C:\Program Files",
    r"C:\Program Files (x86)",
]

def auto_find_exe(app_name: str) -> str | None:
    exe_name = app_name if app_name.lower().endswith(".exe") else f"{app_name}.exe"

    found = shutil.which(exe_name)
    if found:
        return found

    for base in COMMON_SEARCH_DIRS:
        if not os.path.isdir(base):
            continue
        for root, _dirs, files in os.walk(base):
            for f in files:
                if f.lower() == exe_name.lower():
                    return os.path.join(root, f)

    return None

def best_effort_open(app_name: str) -> bool:
    path = APP_REGISTRY.get(app_name)
    try:
        if path and (os.path.exists(path) or path.lower().endswith(".exe")):
            subprocess.Popen([path], shell=False)
            return True

        exe_path = auto_find_exe(app_name)
        if exe_path:
            subprocess.Popen([exe_path], shell=False)
            return True

        if IS_WINDOWS:
            subprocess.Popen(["cmd", "/c", "start", "", app_name], shell=False)
            return True
        else:
            subprocess.Popen(shlex.split(app_name), shell=False)
            return True
    except Exception:
        return False

def best_effort_close(app_name: str) -> bool:
    try:
        if IS_WINDOWS:
            exe_alias = {
                "chrome": "chrome.exe",
                "edge": "msedge.exe",
                "notepad": "notepad.exe",
                "calculator": "Calculator.exe",
                "cmd": "cmd.exe",
                "powershell": "powershell.exe",
            }
            exe = exe_alias.get(app_name, f"{app_name}.exe")
            subprocess.run(
                ["taskkill", "/im", exe, "/f"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False
            )
            return True
        else:
            subprocess.run(["pkill", "-f", app_name], check=False)
            return True
    except Exception:
        return False

def open_website(url: str) -> None:
    if not re.match(r"^https?://", url):
        url = "https://" + url
    webbrowser.open(url)

def search_web(engine: str, query: str) -> None:
    from urllib.parse import quote_plus
    q = quote_plus(query)
    if engine in ("google", "web"):
        url = f"https://www.google.com/search?q={q}"
    elif engine in ("youtube", "yt"):
        url = f"https://www.youtube.com/results?search_query={q}"
    else:
        url = f"https://www.google.com/search?q={q}"
    webbrowser.open(url)

def search_spotify(query: str) -> None:
    from urllib.parse import quote_plus
    q = quote_plus(query)
    url = f"https://open.spotify.com/search/{q}"
    webbrowser.open(url)

def search_youtube_music(query: str) -> None:
    from urllib.parse import quote_plus
    q = quote_plus(query)
    url = f"https://music.youtube.com/search?q={q}"
    webbrowser.open(url)

def play_youtube(query: str) -> None:
    try:
        say(f"Autoplaying '{query}' on YouTube...")
        pywhatkit.playonyt(query)
    except Exception as e:
        say(f"Couldn't autoplay on YouTube: {e}")

def wiki_summary(query: str, sentences: int = 2) -> None:
    try:
        wikipedia.set_lang("en")
        summary = wikipedia.summary(query, sentences=sentences, auto_suggest=True, redirect=True)
        print(f"Wikipedia: {summary}")
    except Exception as e:
        say(f"Wikipedia error: {e}")

def show_time():
    now = datetime.now()
    say(now.strftime("It's %I:%M %p on %A, %d %B %Y."))

def show_battery():
    try:
        batt = psutil.sensors_battery()
        if not batt:
            say("I couldn't read battery info on this system.")
            return
        percent = batt.percent
        plugged = "plugged in" if batt.power_plugged else "on battery"
        say(f"Battery is at {percent:.0f}% and {plugged}.")
    except Exception as e:
        say(f"Battery check failed: {e}")

def system_control(action: str):
    if not IS_WINDOWS:
        say("System control commands are currently implemented for Windows only.")
        return
    if action == "shutdown":
        say("Shutting down now.")
        subprocess.Popen(["shutdown", "/s", "/t", "0"])
    elif action == "restart":
        say("Restarting now.")
        subprocess.Popen(["shutdown", "/r", "/t", "0"])
    elif action == "lock":
        say("Locking the workstation.")
        subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
    else:
        say("Unknown system action.")

def create_folder(name_or_path: str):
    path = Path(name_or_path).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    path.mkdir(parents=True, exist_ok=True)
    say(f"Folder ready at: {path}")

def open_path(path_str: str):
    path = Path(path_str).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    if IS_WINDOWS:
        subprocess.Popen(["explorer", str(path)])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
    say(f"Opening: {path}")

def list_dir(path_str: str):
    path = Path(path_str).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    if not path.exists() or not path.is_dir():
        say(f"Path not found or not a directory: {path}")
        return
    items = sorted(os.listdir(path))
    if not items:
        say("Folder is empty.")
        return
    say(f"Items in {path}:")
    for name in items[:150]:
        print(" -", name)

SAFE_NAMES = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
SAFE_NAMES.update({"abs": abs, "round": round, "min": min, "max": max})

def safe_calc(expr: str):
    try:
        result = eval(expr, {"__builtins__": None}, SAFE_NAMES)
        say(f"Result: {result}")
    except Exception as e:
        say(f"Calculation error: {e}")

def tell_joke():
    try:
        say(pyjokes.get_joke())
    except Exception as e:
        say(f"Couldn't fetch a joke: {e}")

INTENTS = []

def intent(pattern):
    def decorator(fn):
        INTENTS.append((re.compile(pattern, re.I), fn))
        return fn
    return decorator

@intent(r"^(help|\?)$")
def _(m):
    say("I can open/close apps, open sites, search Google/YouTube/Spotify/YT Music, autoplay YouTube, give Wikipedia summaries, tell time/battery, control system, do math, jokes, and file ops.")

@intent(r"^(exit|quit|close assistant)$")
def _(m):
    say("Goodbye!")
    sys.exit(0)

@intent(r"^(what('?| i)s the )?(time|date)\b")
def _(m):
    show_time()

@intent(r"^(battery|battery status|battery percentage)$")
def _(m):
    show_battery()

@intent(r"^(shutdown|restart|lock)$")
def _(m):
    system_control(m.group(1).lower())

@intent(r"^wikipedia\s+(?P<query>.+)$")
def _(m):
    wiki_summary(m.group("query").strip(), sentences=2)

@intent(r"(tell( me)? )?(a )?joke(s)?$")
def _(m):
    tell_joke()

@intent(r"^calculate\s+(?P<expr>.+)$")
def _(m):
    safe_calc(m.group("expr").strip())

@intent(r"^search\s+(?P<engine>google|web|youtube|yt)\s+(for\s+)?(?P<query>.+)$")
def _(m):
    engine = m.group("engine").lower()
    query = m.group("query").strip()
    say(f"Searching {engine} for \"{query}\".")
    search_web(engine, query)

@intent(r"^play\s+(?P<query>.+)\s+on\s+spotify$")
def _(m):
    query = m.group("query").strip()
    say(f"Playing '{query}' on Spotify...")
    search_spotify(query)

@intent(r"^play\s+(?P<query>.+)\s+on\s+(youtube music|yt music|youtube|yt)$")
def _(m):
    query = m.group("query").strip()
    play_youtube(query)

@intent(r"^(open|launch|start)\s+(?P<target>.+)$")
def _(m):
    target = m.group("target").strip()
    
    if re.search(r"\.\w{2,}$", target) or target.startswith(("http://", "https://")):
        say(f"Opening {target}.")
        open_website(target)
        return

    if target.lower().startswith(("folder ", "directory ")):
        p = re.sub(r"^(folder|directory)\s+", "", target, flags=re.I)
        say(f"Opening folder {p}.")
        open_path(p)
        return
    
    app = target.lower()
    say(f"Opening {app}.")
    if not best_effort_open(app):
        say("I couldn't launch it.")

@intent(r"^(close|quit|exit)\s+(?P<app>.+)$")
def _(m):
    app = m.group("app").strip().lower()
    say(f"Closing {app}.")
    if not best_effort_close(app):
        say("I couldn't close it.")

@intent(r"^(create|make)\s+(folder|directory)\s+(?P<name>.+)$")
def _(m):
    create_folder(m.group("name").strip())

@intent(r"^(open)\s+(folder|directory)\s+(?P<path>.+)$")
def _(m):
    open_path(m.group("path").strip())

@intent(r"^(list|show)\s+(files|folders)(\s+in)?\s+(?P<path>.+)$")
def _(m):
    list_dir(m.group("path").strip())


def handle_command(text: str) -> None:
    text_n = normalize(text)
    for pattern, fn in INTENTS:
        m = pattern.search(text_n)
        if m:
            try:
                fn(m)
            except SystemExit:
                raise
            except Exception as e:
                say(f"Something went wrong: {e}")
            return
    say("Sorry, I didn't understand that.")


def main():
    say("Hi! I'm your text assistant.")
    while True:
        try:
            user = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            say("Goodbye!")
            break
        if not user:
            continue
        handle_command(user)


if __name__ == "__main__":
    main()