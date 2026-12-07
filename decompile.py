import requests, os, re, time
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm
from bs4 import BeautifulSoup

BASE = "https://www.decompiler.com"

def get_csrf(html):
    soup = BeautifulSoup(html, "html.parser")
    inp = soup.find("input", {"name": "csrfToken"})
    return inp["value"] if inp and inp.get("value") else None

def decompile_one(apk_path):
    apk_path = apk_path.strip().strip('"').strip("'")
    if not os.path.exists(apk_path):
        print(f"❌ Nahi mili: {apk_path}"); return
    name = os.path.basename(apk_path)
    print(f"\n[+] {name} shuru...")
    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"})

    # 1. Token
    html = s.get(BASE + "/", timeout=30).text
    csrf = get_csrf(html)
    if not csrf:
        print(f"❌ Token nahi mila"); return

    # 2. Upload - Dropzone jaisa EXACT
    print(f"⬆️ Upload: {name} ({os.path.getsize(apk_path)/1024/1024:.2f} MB)")
    headers = {
        "Accept": "application/json",
        "Cache-Control": "no-cache",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": BASE + "/",
        "Origin": BASE,
    }
    with open(apk_path, 'rb') as f:
        r = s.post(BASE + "/upload", data={"csrfToken": csrf}, files={"file": (name, f, "application/vnd.android.package-archive")}, headers=headers, timeout=120)

    result_url = r.text.strip().strip('"')
    print(f"[*] Upload jawab: {result_url[:150]}")
    if "/error" in result_url or "/error" in r.url:
        print(f"❌ Upload fail, /error aaya"); return
    if not result_url.startswith("http"):
        result_url = BASE + result_url if result_url.startswith("/") else BASE + "/" + result_url

    # 3. ID + ZIP csrf - BeautifulSoup se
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
        print(f"❌ ID nahi mila. Page: {soup2.get_text(' ', strip=True)[:300]}"); return
    csrf2 = get_csrf(html2) or csrf
    # Server wala naam - yehi ZIP ke liye chahiye, local naam nahi
    server_name = result_url.rstrip("/").split("/")[-1]
    print(f"[*] Server pe naam: {server_name} | Tera naam: {name}")
    print(f"[*] ID: {apk_id}")

    # 4. Wait - JAB TAK 1 NA AAYE, ZIP MAT LO
    print(f"[*] Decompile ho raha hai...")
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
        print(f"❌ Abhi tak zipping nahi hui, 3 min ho gaye. Thodi der baad dobara try karo, ID: {apk_id}")
        return

    # 5. ZIP - Timeout + Retry, ID zinda hai to haar mat maano
    OUTPUT_DIR = os.path.join(os.path.dirname(apk_path) or ".", "OUTPUT")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = os.path.join(OUTPUT_DIR, server_name + "_Decompiler.zip")
    for attempt in range(1, 6):
        print(f"[*] ZIP try {attempt}/5 - {server_name} - timeout 30 sec wait...")
        token = str(int(time.time()*1000))
        z_headers = {"Accept": "*/*", "Referer": result_url, "Origin": BASE}
        try:
            z = s.post(f"{BASE}/zip/{apk_id}/{server_name}", data={"csrfToken": csrf2, "download_token_value_name": token}, headers=z_headers, stream=True, timeout=120)
        except Exception as e:
            print(f"[!] ZIP try {attempt} timeout/error: {e}, 10 sec ruk ke dobara...")
            time.sleep(10); continue
        print(f"[*] ZIP HTTP: {z.status_code}, Type: {z.headers.get('Content-Type')}, Len: {z.headers.get('Content-Length')}")
        if z.status_code != 200:
            time.sleep(10); continue
        if "text/html" in z.headers.get('Content-Type',''):
            print(f"❌ HTML aaya, 10 sec wait..."); time.sleep(10); continue
        total = int(z.headers.get('Content-Length', 0))
        first = True
        ok = True
        with open(out, 'wb') as f, tqdm(total=total, unit='B', unit_scale=True, desc=f"⬇️ {server_name} try {attempt}") as bar:
            for chunk in z.iter_content(8192):
                if not chunk: continue
                if first:
                    first = False
                    if chunk[:2] != b'PK':
                        print(f"❌ Ye ZIP nahi hai: {chunk[:200]}"); ok=False; break
                f.write(chunk); bar.update(len(chunk))
        if not ok:
            time.sleep(10); continue
        sz = os.path.getsize(out)
        if sz < 1000:
            print(f"[!] ZIP sirf {sz} byte - khaali hai, ID zinda hai is liye 15 sec ruk ke dobara try {attempt}/5...")
            time.sleep(15); continue
        print(f"[✅] Ho gaya -> {out} ({sz/1024:.1f} KB)")

        # 6. UNZIP
        extract_dir = os.path.join(OUTPUT_DIR, server_name + "_extracted")
        os.makedirs(extract_dir, exist_ok=True)
        print(f"📦 Unzipping -> {extract_dir} ...")
        try:
            with zipfile.ZipFile(out, 'r') as z:
                z.extractall(extract_dir)
            print(f"[✅] Unzip ho gaya -> {extract_dir}")
        except Exception as e:
            print(f"❌ Unzip fail: {e}")
            return

        # 7. SEARCH LINKS & APIs
        print("\n" + "="*55)
        print("🔍 Searching all links and APIs...")
        print("="*55 + "\n")
        try:
            subprocess.run([sys.executable, "search.py", "api_key"], cwd=extract_dir)
        except Exception as e:
            print(f"❌ search.py fail: {e}")
        return
    print(f"❌ 5 dafa try kiya, ZIP abhi bhi khaali hai. ID: {apk_id}")
    return
    # retry loop upar hi handle kar lega

if __name__ == "__main__":
    inp = input("\nAPK ka path daalo (example /sdcard/test.apk): ").strip()
    files = []
    if os.path.isdir(inp):
        files = [os.path.join(inp, f) for f in os.listdir(inp) if f.lower().endswith(".apk")]
    else:
        files = [x.strip() for x in inp.split(",") if x.strip()]
    if len(files) == 1:
        decompile_one(files[0])
    elif len(files) > 1:
        print(f"[*] Total {len(files)} file(s) - Threads se...")
        with ThreadPoolExecutor(max_workers=5) as ex:
            ex.map(decompile_one, files)
    print("\n🎉 Sab ho gaya!")
