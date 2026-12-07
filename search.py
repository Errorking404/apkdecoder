import os, pathlib, sys, re

GREEN = "\033[1;32m"
CYAN = "\033[1;36m"
YELLOW = "\033[1;33m"
PURPLE = "\033[1;35m"
RST = "\033[0m"

print(f"{PURPLE}{'='*60}{RST}")
print(f"{GREEN}  SUPER SEARCHER v3 - CLEAN  {RST}")
print(f"{PURPLE}{'='*60}{RST}")

# ===== 1. INPUT =====
folder_input = input("ENTER FOLDER PATH: ").strip().strip('"').strip("'")
start = pathlib.Path(folder_input)

if not start.exists():
    print(f"[!] Folder nahi mila: {start}")
    sys.exit(1)

# Output file ka naam = folder ka naam
folder_name = start.name
out_file = pathlib.Path(f"{folder_name}.txt")
print(f"{CYAN}Output file: {out_file}{RST}\n")

# ===== 2. SIRF YE FILES SCAN HONGE =====
ALLOWED = {".java", ".kt", ".xml", ".json", ".txt", ".smali", ".js", ".gradle", ".properties", ".yml", ".yaml", ".cfg", ".ini", ".kts"}

# Ye folders skip - Google / Chromium / Kotlin ka kachra nahi chahiye
SKIP_DIR = {".git", "__pycache__", "node_modules", ".temp", "OUTPUT", "build"}
SKIP_PATH_PARTS = ["/com/google/", "/org/chromium/", "/kotlin/", "/androidx/", "/com/android/", "/org/apache/", "/com/facebook/"]

def should_skip(path_str):
    for part in SKIP_PATH_PARTS:
        if part in path_str.replace("\\", "/"):
            return True
    return False

# ===== 3. SAAAF PATTERNS =====
API_PATTERNS = {
    "API_KEY": r'''(?i)(api[_-]?key|apikey)\s*[:=]\s*["']([A-Za-z0-9_.-]{16,})''',
    "SECRET": r'''(?i)(client_secret|secret_key)\s*[:=]\s*["']([A-Za-z0-9_.-]{12,})''',
    "FIREBASE_KEY": r'''AIza[0-9A-Za-z_-]{35}''',
    "AWS_KEY": r'''(AKIA[0-9A-Z]{16})''',
    "STRIPE_KEY": r'''(sk_live|pk_live|sk_test|pk_test)_[0-9a-zA-Z]{10,}''',
    "GOOGLE_OAUTH": r'''\d+-[a-z0-9_]+\.apps\.googleusercontent\.com''',
    "TOKEN": r'''(?i)(bearer\s+)([A-Za-z0-9_.-]{20,})''',
}

LINK_PATTERNS = {
    "HTTPS_URL": r'''https?://[a-z0-9-]+(\.[a-z0-9-]+)+(:[0-9]+)?(/[^\s"'<>\)\]]*)?''',
    "API_ENDPOINT": r'''["']/api/v[0-9]+/[a-zA-Z0-9/_?=\-.]+["']''',
    "WEBSOCKET": r'''wss?://[a-z0-9-]+(\.[a-z0-9-]+)+(:[0-9]+)?(/[^\s"'<>]*)?''',
}

links_found = set()
apis_found = set()
files_checked = 0

print(f"{CYAN}Searching in {start} ...{RST}\n")

for root, dirs, files in os.walk(start):
    dirs[:] = [d for d in dirs if d not in SKIP_DIR]
    for fname in files:
        fpath = pathlib.Path(root) / fname
        if fpath.suffix.lower() not in ALLOWED:
            continue
        if should_skip(str(fpath)):
            continue
        if fpath.name == "search.py":
            continue

        files_checked += 1
        try:
            if fpath.stat().st_size > 5_000_000:
                continue
            text = fpath.read_text(encoding="utf-8", errors="ignore")
        except:
            continue

        for name, pat in LINK_PATTERNS.items():
            for m in re.finditer(pat, text):
                url = m.group(0).strip().rstrip(".,;")
                if len(url) < 12:
                    continue
                if any(x in url.lower() for x in ["w3.org", "schemas.", "example.com", "localhost", "127.0.0.1", "www.w3.org", "apache.org", "android.com", "google.com/schemas"]):
                    continue
                if url not in links_found:
                    links_found.add(url)
                    print(f"{CYAN}[LINK] {RST}{url} {YELLOW}<- {fpath.name}{RST}")

        for name, pat in API_PATTERNS.items():
            for m in re.finditer(pat, text):
                val = m.group(0).strip()[:250]
                if any(x in val.lower() for x in ["example", "your_", "xxxx", "dummy", "test123", "placeholder"]):
                    continue
                entry = f"[{name}] {fpath} :: {val}"
                if entry not in apis_found:
                    apis_found.add(entry)
                    print(f"{GREEN}[API] {RST}{val[:150]} {YELLOW}<- {fpath.name}{RST}")

# ===== 4. EK HI FILE ME SAVE - FOLDER NAME.txt =====
with open(out_file, "w", encoding="utf-8") as f:
    f.write(f"Folder: {start}\n")
    f.write(f"Files checked: {files_checked}\n")
    f.write(f"Total Links: {len(links_found)}\n")
    f.write(f"Total APIs: {len(apis_found)}\n")
    f.write("="*60 + "\n\n")
    f.write(f"--- LINKS ({len(links_found)}) ---\n")
    for u in sorted(links_found):
        f.write(u + "\n")
    f.write(f"\n--- APIS / KEYS ({len(apis_found)}) ---\n")
    for a in sorted(apis_found):
        f.write(a + "\n")

print(f"\n{PURPLE}{'='*60}{RST}")
print(f"{GREEN}DONE!{RST}")
print(f"{CYAN}Files checked: {files_checked}{RST}")
print(f"{CYAN}Links: {len(links_found)} | APIs: {len(apis_found)}{RST}")
print(f"{GREEN}Saved: {out_file}{RST}")
print(f"{PURPLE}{'='*60}{RST}")
