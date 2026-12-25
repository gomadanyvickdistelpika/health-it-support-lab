"""One-time setup (Windows 64-bit). Downloads the tools from their official sites, checks them, and creates lab-only passwords."""
import hashlib, json, pathlib, re, secrets, shutil, subprocess, sys, urllib.request, zipfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = [  # folder, url, sha256
 ("orthanc", "https://orthanc.uclouvain.be/downloads/windows-64/orthanc/1.13.1/Orthanc.exe",
  "34cec0bb4eadacb47938b0c7c89c934b241e67b66998869c0bb52821b819e384"),  # no published checksum: this is the file the lab was tested with
 ("oie", "https://github.com/OpenIntegrationEngine/engine/releases/download/v4.7.0/oie_windows-x64_4_7_0.zip",
  "1f1c061d3f0d5f52720c61a66f8356afc50b3ed763490426a24c8f592ce0fe43"),
 ("jre", "https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.21.1%2B2/OpenJDK17U-jre_x64_windows_hotspot_17.0.21.1_2.zip",
  "739d8f2fd286dc2736d55cc8c9260980baefd275ad48cda242335bb0f08e0795"),
]
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()
def check_openssl():
    exe = shutil.which("openssl") or r"C:\Program Files\Git\mingw64\bin\openssl.exe"
    try: v = subprocess.run([exe, "version"], capture_output=True, text=True).stdout
    except OSError: sys.exit("OpenSSL was not found. Install Git for Windows, which includes it.")
    m = re.search(r"OpenSSL (\d+)\.(\d+)", v)
    if not m or (int(m[1]), int(m[2])) < (3, 4): sys.exit(f"OpenSSL 3.4 or newer is needed (found: {v.strip()}). Update Git for Windows.")
def main():
    if sys.platform != "win32" or sys.version_info < (3, 10): sys.exit("This lab needs 64-bit Windows and Python 3.10 or newer.")
    check_openssl()
    for d, url, want in FILES:
        out = ROOT / "downloads" / d / urllib.request.unquote(url.rsplit("/", 1)[1]); out.parent.mkdir(parents=True, exist_ok=True)
        if not out.exists() or sha(out) != want:
            print(f"Downloading {out.name} ..."); tmp = out.with_suffix(".part")
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r, open(tmp, "wb") as f: shutil.copyfileobj(r, f)
            if sha(tmp) != want: tmp.unlink(); sys.exit(f"Checksum does not match for {out.name}. Stopped, nothing was run.")
            tmp.replace(out)
        print(f"  checksum OK  {out.name}")
        t = ROOT / "tools" / d
        if not t.exists():
            t.mkdir(parents=True)
            if out.suffix == ".zip":
                with zipfile.ZipFile(out) as z: z.extractall(t)
            else: shutil.copy(out, t)
    venv = ROOT / "tools/venv"
    if not venv.exists(): subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    subprocess.run([str(venv / "Scripts/python.exe"), "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")], check=True)
    s = ROOT / "config/lab-secrets.json"
    if not s.exists(): s.write_text(json.dumps({"oie_user": "admin", "oie_password": "lab-" + secrets.token_urlsafe(18), "orthanc_user": "lab", "orthanc_password": "lab-" + secrets.token_urlsafe(12)}, indent=1))
    p = ROOT / "tools/oie/oie/conf/mirth.properties"; t = p.read_text(encoding="utf-8")
    for k, v in {"http.host": "127.0.0.1", "https.host": "127.0.0.1", "http.port": "8085", "https.port": "8445", "server.initialadminpassword": json.loads(s.read_text())["oie_password"]}.items():
        t, n = re.subn(rf"(?m)^{re.escape(k)} =.*$", lambda _: f"{k} = {v}", t)
        if n != 1: sys.exit(f"Setting {k} was not found in mirth.properties.")
    p.write_text(t, encoding="utf-8"); print("Setup finished. Next: .\\lab start")
if __name__ == "__main__": main()
