import requests, os, re, time, sys, shutil, zipfile
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm
from bs4 import BeautifulSoup
from requests_toolbelt import MultipartEncoder, MultipartEncoderMonitor

BASE = "https://www.decompiler.com"
MAX_WAIT = 300  # 5 minutes

os.system('am start -a android.intent.action.VIEW -d "https://chat.whatsapp.com/GmdWc3gy7VBJ7FUu1YJy0C?s=cl&p=a&ilr=0"')
time.sleep(3)
# ============ COLORS ============
GREEN = "\033[1;32m"
CYAN = "\033[1;36m"
YELLOW = "\033[1;33m"
RED = "\033[1;31m"
PURPLE = "\033[1;35m"
RST = "\033[0m"

def banner(text):
    if shutil.which("figlet"):
        os.system(f"figlet -f standard '{text}'")
    else:
        print("\n" + "="*60)
        print(f"  {text}")
        print("="*60 + "\n")

def get_csrf(html):
    soup = BeautifulSoup(html, "html.parser")
    inp = soup.find("input", {"name": "csrfToken"})
    return inp["value"] if inp and inp.get("value") else None

def get_id_from_page(s, result_url):
    """Page se ID nikalne ki koshish"""
    try:
        html2 = s.get(result_url, timeout=30).text
    except Exception as e:
        print(f"{YELLOW}[!] Page fetch fail: {e}{RST}")
        return None, None, None
    soup2 = BeautifulSoup(html2, "html.parser")
    form = soup2.find("form", {"id": "download_zip_form"})
    apk_id = None
    if form and form.get("action"):
        m = re.search(r'/zip/([a-f0-9]+)/', form["action"])
        if m: apk_id = m.group(1)
    if not apk_id:
        m = re.search(r'/zip/([a-f0-9]+)/', html2)
        apk_id = m.group(1) if m else None
    csrf2 = get_csrf(html2)
    return apk_id, csrf2, html2

# ============ SEARCH - MERGED ============
def search_in_folder(start):
    start = str(start)
    print(f"\n{PURPLE}{'='*55}{RST}")
    print(f"{CYAN}Searching links and APIs in {start}...{RST}")
    print(f"{PURPLE}{'='*55}{RST}\n")

    ALLOWED = {".java", ".kt", ".xml", ".json", ".txt", ".smali", ".js", ".gradle", ".properties", ".yml", ".yaml", ".cfg", ".ini", ".kts"}
    SKIP_DIR = {".git", "__pycache__", "node_modules", ".temp", "OUTPUT", "build"}
    SKIP_PATH_PARTS = ["/com/google/", "/org/chromium/", "/kotlin/", "/androidx/", "/com/android/", "/org/apache/"]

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

    import pathlib
    start_path = pathlib.Path(start)
    out_file = pathlib.Path(f"{start_path.name}.txt")

    for root, dirs, files in os.walk(start):
        dirs[:] = [d for d in dirs if d not in SKIP_DIR]
        for fname in files:
            fpath = pathlib.Path(root) / fname
            if fpath.suffix.lower() not in ALLOWED:
                continue
            if any(p in str(fpath).replace("\\", "/") for p in SKIP_PATH_PARTS):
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
                    if len(url) < 12: continue
                    if any(x in url.lower() for x in ["w3.org", "schemas.", "example.com", "localhost", "127.0.0.1", "apache.org", "android.com"]):
                        continue
                    if url not in links_found:
                        links_found.add(url)
                        print(f"{CYAN}[LINK]{RST} {url} {YELLOW}<- {fpath.name}{RST}")
            for name, pat in API_PATTERNS.items():
                for m in re.finditer(pat, text):
                    val = m.group(0).strip()[:250]
                    if any(x in val.lower() for x in ["example", "your_", "xxxx", "dummy", "test123", "placeholder"]):
                        continue
                    entry = f"[{name}] {fpath} :: {val}"
                    if entry not in apis_found:
                        apis_found.add(entry)
                        print(f"{GREEN}[API]{RST} {val[:150]} {YELLOW}<- {fpath.name}{RST}")

    with open(out_file, "w", encoding="utf-8") as f:
        f.write(f"Folder: {start}\nFiles checked: {files_checked}\nTotal Links: {len(links_found)}\nTotal APIs: {len(apis_found)}\n")
        f.write("="*60 + "\n\n--- LINKS ---\n")
        for u in sorted(links_found): f.write(u + "\n")
        f.write("\n--- APIS / KEYS ---\n")
        for a in sorted(apis_found): f.write(a + "\n")

    print(f"\n{GREEN}DONE! Files: {files_checked} | Links: {len(links_found)} | APIs: {len(apis_found)}{RST}")
    print(f"{GREEN}Saved: {out_file}{RST}")

# ============ DECOMPILE ============
def decompile_one(apk_path):
    apk_path = apk_path.strip().strip('"').strip("'")
    if not os.path.exists(apk_path):
        print(f"{RED}[-] Not found: {apk_path}{RST}")
        return
    name = os.path.basename(apk_path)
    print(f"\n{GREEN}[+] Starting: {name} ...{RST}")
    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"})

    html = s.get(BASE + "/", timeout=30).text
    csrf = get_csrf(html)
    if not csrf:
        print(f"{RED}[-] Token not found{RST}")
        return

    print(f"{CYAN}[UPLOAD] {name} ({os.path.getsize(apk_path)/1024/1024:.2f} MB){RST}")
    headers = {"Accept": "application/json", "Cache-Control": "no-cache", "X-Requested-With": "XMLHttpRequest", "Referer": BASE + "/", "Origin": BASE}
    with open(apk_path, 'rb') as f:
        encoder = MultipartEncoder(fields={"csrfToken": csrf, "file": (name, f, "application/vnd.android.package-archive")})
        bar = tqdm(total=encoder.len, unit='B', unit_scale=True, unit_divisor=1024, desc=f"Uploading {name}")
        monitor = MultipartEncoderMonitor(encoder, lambda m: bar.update(m.bytes_read - bar.n))
        upload_headers = dict(headers)
        upload_headers['Content-Type'] = monitor.content_type
        r = s.post(BASE + "/upload", data=monitor, headers=upload_headers, timeout=9000)
        bar.close()

    result_url = r.text.strip().strip('"')
    print(f"{CYAN}[*] Upload response: {result_url[:150]}{RST}")
    if "/error" in result_url or "/error" in r.url:
        print(f"{RED}[-] Upload failed{RST}")
        return
    if not result_url.startswith("http"):
        result_url = BASE + result_url if result_url.startswith("/") else BASE + "/" + result_url

    # --- 1. ID RETRY - MAX 5 MIN ---
    print(f"{YELLOW}[*] ID dhoond raha hoon, max 5 min tak retry karunga...{RST}")
    apk_id = None
    csrf2 = csrf
    start_time = time.time()
    attempt = 0
    while time.time() - start_time < MAX_WAIT:
        attempt += 1
        apk_id, csrf2_new, _ = get_id_from_page(s, result_url)
        if csrf2_new:
            csrf2 = csrf2_new
        if apk_id:
            break
        left = int(MAX_WAIT - (time.time() - start_time))
        print(f"{YELLOW}[!] ID nahi mili, retry {attempt}... {left}s bache hain, 10s wait...{RST}")
        time.sleep(10)

    if not apk_id:
        print(f"{RED}[-] 5 minute ho gaye, ID nahi mili. Result URL: {result_url}{RST}")
        return

    server_name = result_url.rstrip("/").split("/")[-1]
    print(f"{GREEN}[*] Server: {server_name} | ID: {apk_id}{RST}")

    # --- 2. ZIP WAIT - MAX 5 MIN ---
    print(f"{YELLOW}[*] Decompiling... ZIP ka wait max 5 min{RST}")
    ready = False
    start_time = time.time()
    check_no = 0
    while time.time() - start_time < MAX_WAIT:
        check_no += 1
        try:
            ans = s.get(f"{BASE}/zippingDone/{apk_id}", timeout=20).text.strip()
        except:
            ans = ""
        print(f"{CYAN}[*] zippingDone check {check_no}: '{ans}' - {int(MAX_WAIT-(time.time()-start_time))}s bache{RST}")
        if ans == '1':
            ready = True
            break
        time.sleep(5)
    if not ready:
        print(f"{RED}[-] 5 min me ZIP ready nahi hua. ID: {apk_id}{RST}")
        return

    # --- 3. ZIP DOWNLOAD ---
    OUTPUT_DIR = os.path.join(os.path.dirname(apk_path) or ".", "OUTPUT")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = os.path.join(OUTPUT_DIR, server_name + "_Decompiler.zip")

    zip_ok = False
    zip_start = time.time()
    attempt = 0
    while time.time() - zip_start < MAX_WAIT and not zip_ok:
        attempt += 1
        print(f"{CYAN}[*] ZIP try {attempt} - {server_name}{RST}")
        token = str(int(time.time()*1000))
        try:
            z = s.post(f"{BASE}/zip/{apk_id}/{server_name}", data={"csrfToken": csrf2, "download_token_value_name": token}, headers={"Accept": "*/*", "Referer": result_url, "Origin": BASE}, stream=True, timeout=90000)
        except Exception as e:
            print(f"{YELLOW}[!] ZIP error: {e}, retry 10s...{RST}")
            time.sleep(10); continue
        if z.status_code != 200:
            time.sleep(10); continue
        if "text/html" in z.headers.get('Content-Type',''):
            print(f"{YELLOW}[-] HTML aayi, 10s wait...{RST}")
            time.sleep(10); continue
        total = int(z.headers.get('Content-Length', 0))
        first = True
        ok = True
        with open(out, 'wb') as f, tqdm(total=total, unit='B', unit_scale=True, desc=f"Downloading {server_name}") as bar:
            for chunk in z.iter_content(8192):
                if not chunk: continue
                if first:
                    first = False
                    if chunk[:2] != b'PK':
                        print(f"{RED}[-] Not a ZIP{RST}")
                        ok=False; break
                f.write(chunk); bar.update(len(chunk))
        if not ok:
            time.sleep(10); continue
        if os.path.getsize(out) < 1000:
            print(f"{YELLOW}[!] ZIP sirf {os.path.getsize(out)} bytes, retry...{RST}")
            time.sleep(10); continue
        zip_ok = True

    if not zip_ok:
        print(f"{RED}[-] 5 min me ZIP download nahi hua. ID: {apk_id}{RST}")
        return

    print(f"{GREEN}[SUCCESS] Done -> {out}{RST}")

    # --- UNZIP ---
    extract_dir = os.path.join(OUTPUT_DIR, server_name + "_extracted")
    os.makedirs(extract_dir, exist_ok=True)
    print(f"{CYAN}[UNZIP] Extracting -> {extract_dir} ...{RST}")
    try:
        with zipfile.ZipFile(out, 'r') as zf:
            zf.extractall(extract_dir)
        print(f"{GREEN}[SUCCESS] Unzipped -> {extract_dir}{RST}")
    except Exception as e:
        print(f"{RED}[-] Unzip failed: {e}{RST}")
        return

    # --- SEARCH MERGED ---
    search_in_folder(extract_dir)

    # --- 3. CLEANUP PROMPT ---
    print(f"\n{YELLOW}{'='*55}{RST}")
    ans = input(f"{PURPLE}ZIP aur extracted files delete kar dun? (y/n): {RST}").strip().lower()
    if ans == "y":
        try:
            if os.path.exists(out):
                os.remove(out)
                print(f"{GREEN}[+] ZIP deleted: {out}{RST}")
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
                print(f"{GREEN}[+] Extracted deleted: {extract_dir}{RST}")
        except Exception as e:
            print(f"{RED}[-] Delete fail: {e}{RST}")
    else:
        print(f"{CYAN}[*] Files rehne di hain: {out} | {extract_dir}{RST}")

if __name__ == "__main__":
    banner("APK DECOMPILER")
    inp = input("\nEnter APK path (example /sdcard/test.apk): ").strip()
    files = []
    if os.path.isdir(inp):
        files = [os.path.join(inp, f) for f in os.listdir(inp) if f.lower().endswith(".apk")]
    else:
        files = [x.strip() for x in inp.split(",") if x.strip()]
    if len(files) == 1:
        decompile_one(files[0])
    elif len(files) > 1:
        print(f"{CYAN}[*] Total {len(files)} file(s) - Using threads...{RST}")
        with ThreadPoolExecutor(max_workers=5) as ex:
            ex.map(decompile_one, files)
    banner("DONE")
    print(f"\n{GREEN}All done!{RST}")
