# APK DECOMPILER + SUPER SEARCHER

Decompile any APK online and automatically extract real Links + API Keys from it.
No more manual searching. No more junk from .so files.

## Features

- Auto download APK decompiler ZIP
- Auto unzip to OUTPUT/ folder
- Extracts only real https:// links
- Extracts API Keys, Firebase, AWS, Stripe, OAuth
- Skips .so / .dex / Google / Chromium junk
- Cool figlet + lolcat banner
- Output saved as <APK_FOLDER_NAME>.txt

## Requirements

- Termux (Android)
- Python 3
- Internet connection

## Installation - From Zero

### 1. Update Termux

    apt update && apt upgrade -y

### 2. Install Python + Tools

    pkg install -y python git figlet ruby

### 3. Install Lolcat (Rainbow Banner)

    gem install lolcat

### 4. Install Python Libraries

    pip install requests beautifulsoup4 tqdm

### 5. Allow Storage Access

    termux-setup-storage

## Clone This Project

    cd ~
    git clone https://github.com/YOUR-USERNAME/apkdecoder.git
    cd apkdecoder

Replace YOUR-USERNAME with your GitHub username.

If you don't have git yet:

    pkg install -y git

## How To Run

### Option 1 - Single APK

    python decompile.py

When it asks:

    Enter APK path (example /sdcard/test.apk):

Paste your APK path, example:

    /sdcard/TESTAPK/fak/fak.apk

### Option 2 - Whole Folder (All APKs)

    python decompile.py

Then enter folder path:

    /sdcard/TESTAPK/fak

It will decompile all APKs in that folder using threads.

### Option 3 - Only Search (If Already Decompiled)

    python search.py

Then enter decompiled folder:

    /sdcard/TESTAPK/fak/fak.apk_Decompiler

## Output

After it finishes, you will get:

    OUTPUT/
      fak.apk_Decompiler.zip
      fak.apk_Decompiler_extracted/

    fak.apk_Decompiler.txt  <-- FINAL RESULT

Open the .txt file:

    cat fak.apk_Decompiler.txt

Example inside:

    Folder: /sdcard/TESTAPK/fak/fak.apk_Decompiler
    Files checked: 1240
    Total Links: 23
    Total APIs: 2

    --- LINKS (23) ---
    https://www.youtube.com
    https://*.googlevideo.com
    https://api.example.com/v1/login

    --- APIS / KEYS (2) ---
    [API_KEY] ... :: api_key = "AIza..."

## Project Structure

    apkdecoder/
    ├── decompile.py      # Main - Download + Unzip + Auto Search
    ├── search.py         # Search Links + APIs in decompiled folder
    ├── README.md         # This file
    └── OUTPUT/           # Downloaded ZIPs go here (auto-created)

## Troubleshooting

### figlet: command not found

    pkg install -y figlet

### lolcat: command not found

    pkg install -y ruby
    gem install lolcat

### No module named requests

    pip install requests beautifulsoup4 tqdm

### Permission denied / Storage

    termux-setup-storage

Then use /sdcard/... path.

### Token not found

Decompiler site is down or changed. Wait 5 minutes and try again.

### ZIP still empty

Server is busy. The script retries 5 times automatically. Try again after some time.
## Push To GitHub cd 


## Disclaimer

This tool is for educational and security research only.
Only decompile APKs you own or have permission to analyze.
Do not use extracted keys for illegal use.

## Credits

Made for Termux users.
Banner by figlet + lolcat.
