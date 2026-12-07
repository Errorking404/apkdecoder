import os, pathlib, sys, re

GREEN = "\033[1;32m"
CYAN = "\033[1;36m"
YELLOW = "\033[1;33m"
RED = "\033[1;31m"
PURPLE = "\033[1;35m"
RST = "\033[0m"

print(f"{PURPLE}{'='*60}{RST}")
print(f"{GREEN}  ⚡  SUPER SEARCHER v2 - LINKS + APIs  ⚡{RST}")
print(f"{PURPLE}{'='*60}{RST}")

# ============ 1. PROPER API PATTERNS ============
API_PATTERNS = {
    "API_KEY": r'''(?i)(api[_-]?key|apikey)\s*[:=]\s*["']?([A-Za-z0-9_\-\.]{10,})''',
    "SECRET": r'''(?i)(secret|client_secret)\s*[:=]\s*["']?([A-Za-z0-9_\-\.]{8,})''',
    "TOKEN": r'''(?i)(access_token|auth_token|bearer|jwt)\s*[:=]?\s*["']?([A-Za-z0-9_\-\.]{10,})''',
    "FIREBASE_KEY": r'''AIza[0-9A-Za-z_\-]{35}''',
    "AWS_KEY": r'''(AKIA[0-9A-Z]{16})''',
    "GOOGLE_OAUTH": r'''\d+-[a-z0-9_]+\.apps\.googleusercontent\.com''',
    "STRIPE_KEY": r'''(sk_live|pk_live|sk_test|pk_test)_[0-9a-zA-Z]{10,}''',
    "PASSWORD": r'''(?i)(password|passwd|pwd)\s*[:=]\s*["']?([^\s"';]{4,})''',
    "LOGIN_ENDPOINT": r'''(?i)(/login|/signin|/auth|/oauth|/register|/signup)''',
}

# ============ 2. PROPER LINK PATTERNS ============
LINK_PATTERNS = {
    "HTTPS_URL": r'''https?://[^\s"'<>\)\]]+''',
    "BASE_URL": r'''(?i)(base_url|baseurl|api_url|server_url)\s*[:=]\s*["']?(https?://[^\s"'<>]+)''',
    "IP_ADDRESS": r'''\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b''',
    "API_ENDPOINT": r'''["']/(api|v1|v2|v3)/[a-zA-Z0-9/_?=\-\.]+["']''',
    "WEBSOCKET": r'''wss?://[^\s"'<>]+''',
    "FIREBASE_URL": r'''https?://[a-z0-9\-]+\.firebaseio\.com[^\s"'<>]*''',
    "DOMAIN": r'''(?i)([a-z0-9\-]+\.(com|net|org|io|app|dev|xyz|pk|co)[^\s"'<>]*)''',
}

SKIP = {".git", "__pycache__", "node_modules", ".temp", "OUTPUT"}
folder_input = input("ENTER FOLDER PATH:").strip()
start = pathlib.Path(folder_input)

# Single word mode bhi rahe - agar decompile.py se aaya
single_word = sys.argv[1] if len(sys.argv) > 1 else None

links_found = set()
apis_found = []
files_checked = 0

print(f"\n{CYAN}⏳ Searching in {os.getcwd()} ...{RST}\n")
print(f"{YELLOW}🔍 Searching all links and APIs...{RST}\n")

for root, dirs, files in os.walk(start):
    dirs[:] = [d for d in dirs if d not in SKIP]
    for fname in files:
        p = pathlib.Path(root) / fname
        if p.name in ("search.py", "Links.txt", "Apis.txt"):
            continue
        files_checked += 1
        try:
            if p.stat().st_size > 10_000_000:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
        except:
            continue

        # ---- LINKS ----
        for name, pat in LINK_PATTERNS.items():
            for m in re.finditer(pat, text):
                url = m.group(0).strip()
                # gandi cheezain filter
                if len(url) < 8 or "w3.org" in url or "schemas." in url:
                    continue
                if url not in links_found:
                    links_found.add(url)
                    print(f"{CYAN}🔗 [{name}] {RST}{url} {YELLOW}<- {p}{RST}")

        # ---- APIS ----
        for name, pat in API_PATTERNS.items():
            for m in re.finditer(pat, text):
                val = m.group(0).strip()[:250]
                # fake / example wali skip
                if any(x in val.lower() for x in ["example", "your_", "xxxx", "dummy", "test123"]):
                    continue
                apis_found.append(f"[{name}] {p} :: {val}")
                print(f"{GREEN}🔑 [{name}] {RST}{val[:150]} {YELLOW}<- {p}{RST}")

        # ---- Single word agar diya ho ----
        if single_word:
            for i, line in enumerate(text.splitlines(), 1):
                if single_word.lower() in line.lower():
                    hl = re.sub(re.escape(single_word), lambda m: f"{GREEN}{m.group(0)}{RST}", line, flags=re.I)
                    print(f"{CYAN}{p}:{i}:{RST} {hl.strip()[:200]}")

# ============ 3. ALAG ALAG SAVE ============
with open("Links.txt", "w", encoding="utf-8") as f:
    f.write(f"# Total Links: {len(links_found)}\n")
    f.write("\n".join(sorted(links_found)))

with open("Apis.txt", "w", encoding="utf-8") as f:
    f.write(f"# Total APIs: {len(apis_found)}\n")
    f.write("\n".join(sorted(set(apis_found))))

print(f"\n{PURPLE}{'='*60}{RST}")
print(f"{GREEN}✅ DONE!{RST}")
print(f"{CYAN}Files checked: {files_checked}{RST}")
print(f"{CYAN}🔗 Links found: {len(links_found)} -> Saved: Links.txt{RST}")
print(f"{GREEN}🔑 APIs found: {len(apis_found)} -> Saved: Apis.txt{RST}")
print(f"{PURPLE}{'='*60}{RST}")
