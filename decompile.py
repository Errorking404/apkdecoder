import requests, os, re, time, sys, subprocess, shutil, zipfile
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm
from bs4 import BeautifulSoup
from requests_toolbelt import MultipartEncoder, MultipartEncoderMonitor

BASE = "https://www.decompiler.com"
# ============ COOL BANNER ============
def ensure_banner_tools():
    # Auto-install figlet + lolcat if missing
    if shutil.which("figlet") is None:
        print("[*] Installing figlet...")
        os.system("pkg install -y figlet > /dev/null 2>&1")
    #if shutil.which("lolcat") is None:
        #print("[*] Installing lolcat...")
        #os.system("pkg install -y ruby > /dev/null 2>&1; gem install lolcat > /dev/null 2>&1")

def banner(text):
    ensure_banner_tools()
    if shutil.which("figlet") and shutil.which("lolcat"):
        os.system(f"figlet -f standard '{text}' | lolcat")
    elif shutil.which("figlet"):
        os.system(f"figlet -f standard '{text}'")
    else:
        print("\n" + "="*60)
        print(f"  {text}")
        print("="*60 + "\n")

def get_csrf(html):
    soup = BeautifulSoup(html, "html.parser")
    inp = soup.find("input", {"name": "csrfToken"})
    return inp["value"] if inp and inp.get("value") else None

def decompile_one(apk_path):
    apk_path = apk_path.strip().strip('"').strip("'")
    if not os.path.exists(apk_path):
        print(f"[-] Not found: {apk_path}")
        return
    name = os.path.basename(apk_path)
    print(f"\n[+] Starting: {name} ...")
    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"})

    # 1. Token
    html = s.get(BASE + "/", timeout=30).text
    csrf = get_csrf(html)
    if not csrf:
        print("[-] Token not found")
        return

    # 2. Upload - WITH PROGRESS BAR
    print(f"[UPLOAD] {name} ({os.path.getsize(apk_path)/1024/1024:.2f} MB)")
    headers = {
        "Accept": "application/json",
        "Cache-Control": "no-cache",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": BASE + "/",
        "Origin": BASE,
    }
    with open(apk_path, 'rb') as f:
        encoder = MultipartEncoder(
            fields={
                "csrfToken": csrf,
                "file": (name, f, "application/vnd.android.package-archive")
            }
        )
        bar = tqdm(total=encoder.len, unit='B', unit_scale=True, unit_divisor=1024, desc=f"Uploading {name}")
        monitor = MultipartEncoderMonitor(encoder, lambda m: bar.update(m.bytes_read - bar.n))
        upload_headers = dict(headers)
        upload_headers['Content-Type'] = monitor.content_type
        r = s.post(BASE + "/upload", data=monitor, headers=upload_headers, timeout=9000)
        bar.close()

    result_url = r.text.strip().strip('"')
    print(f"[*] Upload response: {result_url[:150]}")
    if "/error" in result_url or "/error" in r.url:
        print("[-] Upload failed, /error returned")
        return
    if not result_url.startswith("http"):
        result_url = BASE + result_url if result_url.startswith("/") else BASE + "/" + result_url

    # 3. ID + ZIP csrf
    html2 = s.get(result_url, timeout=30).text
    soup2 = BeautifulSoup(html2, "html.parser")
    form = soup2.find("form", {"id": "download_zip_form"})
    apk_id = None
    if form and form.get("action"):
        m = re.search(r'/zip/([a-f0-9]+)/', form["action"])
        if m: apk_id = m.group(1)
    if not apk_id:
        m = re.search(r'/zip/([a-f0-9]+)/', html2)
        apk_id = m.group(1) if m else None
    if not apk_id:
        print(f"[-] ID not found. Page: {soup2.get_text(' ', strip=True)[:300]}")
        return
    csrf2 = get_csrf(html2) or csrf
    server_name = result_url.rstrip("/").split("/")[-1]
    print(f"[*] Server name: {server_name} | Your name: {name}")
    print(f"[*] ID: {apk_id}")

    # 4. Wait until ready
    print("[*] Decompiling...")
    ready = False
    for i in range(60):
        try:
            ans = s.get(f"{BASE}/zippingDone/{apk_id}", timeout=20).text.strip()
        except:
            ans = ""
        print(f"[*] zippingDone check {i+1}: '{ans}'")
        if ans == '1':
            ready = True
            break
        time.sleep(3)
    if not ready:
        print(f"[-] Still not zipped after 3 min. Try again later, ID: {apk_id}")
        return

    # 5. ZIP Download
    OUTPUT_DIR = os.path.join(os.path.dirname(apk_path) or ".", "OUTPUT")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = os.path.join(OUTPUT_DIR, server_name + "_Decompiler.zip")
    for attempt in range(1, 6):
        print(f"[*] ZIP try {attempt}/5 - {server_name}")
        token = str(int(time.time()*1000))
        z_headers = {"Accept": "*/*", "Referer": result_url, "Origin": BASE}
        try:
            z = s.post(f"{BASE}/zip/{apk_id}/{server_name}", data={"csrfToken": csrf2, "download_token_value_name": token}, headers=z_headers, stream=True, timeout=90000)
        except Exception as e:
            print(f"[!] ZIP try {attempt} error: {e}, retry in 10s...")
            time.sleep(10); continue
        print(f"[*] ZIP HTTP: {z.status_code}, Type: {z.headers.get('Content-Type')}, Len: {z.headers.get('Content-Length')}")
        if z.status_code != 200:
            time.sleep(10); continue
        if "text/html" in z.headers.get('Content-Type',''):
            print("[-] HTML returned, waiting 10s...")
            time.sleep(10); continue
        total = int(z.headers.get('Content-Length', 0))
        first = True
        ok = True
        with open(out, 'wb') as f, tqdm(total=total, unit='B', unit_scale=True, desc=f"Downloading {server_name} try {attempt}") as bar:
            for chunk in z.iter_content(8192):
                if not chunk: continue
                if first:
                    first = False
                    if chunk[:2] != b'PK':
                        print(f"[-] Not a ZIP: {chunk[:200]}")
                        ok=False; break
                f.write(chunk); bar.update(len(chunk))
        if not ok:
            time.sleep(10); continue
        sz = os.path.getsize(out)
        if sz < 1000:
            print(f"[!] ZIP only {sz} bytes - empty, retry in 15s...")
            time.sleep(15); continue
        print(f"[SUCCESS] Done -> {out} ({sz/1024:.1f} KB)")

        # 6. UNZIP
        extract_dir = os.path.join(OUTPUT_DIR, server_name + "_extracted")
        os.makedirs(extract_dir, exist_ok=True)
        print(f"[UNZIP] Extracting -> {extract_dir} ...")
        try:
            with zipfile.ZipFile(out, 'r') as zf:
                zf.extractall(extract_dir)
            print(f"[SUCCESS] Unzipped -> {extract_dir}")
        except Exception as e:
            print(f"[-] Unzip failed: {e}")
            return

        # 7. SEARCH
        print("\n" + "="*55)
        print("Searching links and APIs...")
        print("="*55 + "\n")
        try:
            search_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "search.py")
            subprocess.run([sys.executable, search_script], cwd=extract_dir)
        except Exception as e:
            print(f"[-] search.py failed: {e}")
        return
    print(f"[-] Tried 5 times, ZIP still empty. ID: {apk_id}")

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
        print(f"[*] Total {len(files)} file(s) - Using threads...")
        with ThreadPoolExecutor(max_workers=5) as ex:
            ex.map(decompile_one, files)
    banner("DONE")
    print("\nAll done!")
