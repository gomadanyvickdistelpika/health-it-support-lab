"""Health IT support lab. Fake data only.   Usage: lab start | stop | status | test | logs | apply | break N | fix N | reset | demo N|all"""
import base64, http.cookiejar, json, logging, os, pathlib, random, shutil, socket, ssl, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
RUN, CFG, CERT, EVID = ROOT / "run", ROOT / "config", ROOT / "certs", ROOT / "evidence"
sys.path.insert(0, str(ROOT / "scripts"))
import channel
PY = ROOT / "tools/venv/Scripts/python.exe"
JAVA = next((ROOT / "tools/jre").glob("*/bin/java.exe"))
OIE = ROOT / "tools/oie/oie"
SECRET = json.loads((CFG / "lab-secrets.json").read_text())
API = "https://127.0.0.1:8445/api"
LINES = []

def say(s=""):
    s = str(s).replace(str(ROOT), "<lab>").replace(str(ROOT).replace("\\", "/"), "<lab>").replace(os.environ.get("COMPUTERNAME", "\0"), "LAB-PC")
    print(s, flush=True); LINES.append(s)
def load(n): return json.loads((CFG / n).read_text(encoding="utf-8"))
def save(n, d): (CFG / n).write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ---------- baseline (everything healthy) ----------
def baseline():
    save("orthanc.json", {
        "Name": "LAB PACS (fake data)", "StorageDirectory": "orthanc-db", "IndexDirectory": "orthanc-db",
        "HttpPort": 8042, "HttpBindAddresses": ["127.0.0.1"], "RemoteAccessAllowed": False, "AuthenticationEnabled": True,
        "DicomAet": "LABPACS", "DicomPort": 4242, "DicomCheckCalledAet": True,
        "DicomAlwaysAllowStore": False, "DicomAlwaysAllowEcho": False,
        "DicomModalities": {"ct1": {"AET": "CT_SCANNER1", "Host": "127.0.0.1", "Port": 11113}},
        "AcceptedTransferSyntaxes": ["1.2.840.10008.1.2", "1.2.840.10008.1.2.1", "1.2.840.10008.1.2.5"],
        "DicomTlsEnabled": True, "DicomTlsRemoteCertificateRequired": True,
        "DicomTlsCertificate": "../certs/pacs.crt", "DicomTlsPrivateKey": "../certs/pacs.key",
        "DicomTlsTrustedCertificates": "../certs/pacs-trusted.pem"})
    save("scanner.json", {"my_ae_title": "CT_SCANNER1", "pacs_ae_title": "LABPACS", "pacs_host": "localhost", "pacs_port": 4242})
    save("admissions.json", {"router_host": "127.0.0.1", "router_port": 6661, "mllp_framing": True, "ward": "ED"})
    save("router.json", {"incoming_charset": "UTF-8", "ward_map": {"ED": "EMERGENCY", "ICU": "INTENSIVE-CARE"}})

# ---------- certificates ----------
def ossl(*a):
    exe = shutil.which("openssl") or r"C:\Program Files\Git\mingw64\bin\openssl.exe"
    r = subprocess.run([exe, *map(str, a)], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr)
    return r.stdout
def make_ca(name, cn):
    ossl("req", "-x509", "-nodes", "-newkey", "rsa:2048", "-days", 3650, "-subj", f"/O=Lab only/CN={cn}", "-keyout", CERT / f"{name}.key", "-out", CERT / f"{name}.crt")
def make_cert(name, cn, ca, not_before=None, not_after=None):
    ossl("req", "-new", "-nodes", "-newkey", "rsa:2048", "-subj", f"/O=Lab only/CN={cn}", "-keyout", CERT / f"{name}.key", "-out", CERT / f"{name}.csr")
    (CERT / "ext.cnf").write_text(f"subjectAltName=DNS:{cn}\nbasicConstraints=CA:FALSE\n")
    t = lambda d: time.strftime("%Y%m%d%H%M%SZ", time.gmtime(time.time() + d * 86400))
    ossl("x509", "-req", "-in", CERT / f"{name}.csr", "-CA", CERT / f"{ca}.crt", "-CAkey", CERT / f"{ca}.key", "-CAcreateserial", "-extfile", CERT / "ext.cnf",
         "-not_before", t(not_before if not_before is not None else -1), "-not_after", t(not_after if not_after is not None else 365), "-out", CERT / f"{name}.crt")
def baseline_certs():
    CERT.mkdir(exist_ok=True)
    if not (CERT / "ca.crt").exists():
        make_ca("ca", "Lab Hospital CA"); make_cert("scanner", "ct-scanner1", "ca")
    make_cert("pacs", "localhost", "ca")
    for f in ("pacs-trusted.pem", "scanner-trusted.pem"): shutil.copy(CERT / "ca.crt", CERT / f)

# ---------- processes (only ones this script started) ----------
def port_open(p, host="127.0.0.1"):
    try: socket.create_connection((host, p), .3).close(); return True
    except OSError: return False
def wait(p, up=True, t=90, who=None):
    end = time.time() + t
    while time.time() < end:
        if port_open(p) == up: return
        if who and not alive(who): raise SystemExit(f"{who} stopped by itself. Look in run/{who}.log")
        time.sleep(.25)
    raise SystemExit(f"Port {p} did not {'open' if up else 'close'} in {t}s. Look in run/*.log")
IMAGE = {"orthanc": "Orthanc.exe", "router": "java.exe", "ehr": "python.exe"}
def alive(n):
    f = RUN / f"{n}.pid"
    if not f.exists(): return None
    pid = f.read_text().strip()
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    return pid if IMAGE[n].lower() in out.lower() else None
def spawn(n, cmd, cwd):
    log = open(RUN / f"{n}.log", "ab")
    p = subprocess.Popen([str(c) for c in cmd], cwd=cwd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, env={**os.environ, "TEMP": str(RUN / "tmp"), "TMP": str(RUN / "tmp")}, creationflags=0x08000000 | 0x00000200)
    (RUN / f"{n}.pid").write_text(str(p.pid))
def stop(n, port):
    pid = alive(n)
    if pid: subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True); wait(port, False, 20)
    (RUN / f"{n}.pid").unlink(missing_ok=True)
def start_orthanc():
    if alive("orthanc"): return
    if port_open(4242) or port_open(8042): raise SystemExit("Port 4242 or 8042 is used by another program.")
    (RUN / "tmp").mkdir(exist_ok=True); c = load("orthanc.json"); c["TemporaryDirectory"] = str(RUN / "tmp").replace("\\", "/"); c.update({k: str((RUN / v).resolve()).replace("\\", "/") for k, v in c.items() if k.startswith("DicomTls") and isinstance(v, str)}); c["RegisteredUsers"] = {SECRET["orthanc_user"]: SECRET["orthanc_password"]}
    (RUN / c["StorageDirectory"]).mkdir(parents=True, exist_ok=True)
    (RUN / "orthanc.runtime.json").write_text(json.dumps(c), encoding="utf-8")
    spawn("orthanc", [ROOT / "tools/orthanc/Orthanc.exe", "--verbose", RUN / "orthanc.runtime.json"], ROOT / "tools/orthanc")
    wait(8042, who="orthanc"); wait(4242, who="orthanc")
def restart_orthanc(): stop("orthanc", 8042); start_orthanc()
def start_ehr():
    if not alive("ehr"): spawn("ehr", [PY, ROOT / "scripts/ehr.py"], ROOT); wait(6662, t=15)
def stop_ehr(): stop("ehr", 6662)
def start_router():
    if not alive("router"):
        opts = [l.strip() for f in ("base_includes", "default_modules") for l in (OIE / f"conf/{f}.vmoptions").read_text().splitlines() if l.strip() and not l.startswith("#")]
        spawn("router", [JAVA, *opts, "-jar", "mirth-server-launcher.jar"], OIE); wait(8445, who="router")
    for _ in range(60):
        try: login(); break
        except Exception: time.sleep(1)
    deploy()

# ---------- router API ----------
_ctx = ssl._create_unverified_context()  # router's own self-signed page, loopback only
_op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_ctx), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
_in = False
def api(path, data=None, method=None, ctype="application/xml", accept="application/json"):
    r = urllib.request.Request(API + path, data=data.encode() if isinstance(data, str) else data, method=method, headers={"X-Requested-With": "lab", "Accept": accept, "Content-Type": ctype})
    return _op.open(r, timeout=60).read().decode("utf-8", "replace")
def login():
    global _in
    if _in: return
    t = api("/users/_login", urllib.parse.urlencode({"username": SECRET["oie_user"], "password": SECRET["oie_password"]}), "POST", "application/x-www-form-urlencoded")
    if "SUCCESS" not in t: raise RuntimeError("router login failed")
    _in = True
def deploy():
    login(); c = load("router.json"); x = channel.build(c["ward_map"], c["incoming_charset"])
    if channel.CID in api("/channels/idsAndNames"): api(f"/channels/{channel.CID}?override=true", x, "PUT")
    else: api("/channels", x, "POST")
    api(f"/channels/{channel.CID}/_deploy?returnErrors=true", "", "POST"); wait(6661, t=30)
def queued():
    login(); return int(json.loads(api(f"/channels/{channel.CID}/statistics"))["channelStatistics"]["queued"])
def last_message():
    """What an analyst sees in the router's message browser: status and error of the newest message."""
    import xml.etree.ElementTree as ET
    login(); root = ET.fromstring(api(f"/channels/{channel.CID}/messages?limit=1&includeContent=true", accept="application/xml"))
    say("ROUTER MESSAGE BROWSER, newest message")
    for m in root.iter("connectorMessage"):
        g = lambda k: (m.findtext(k) or "").strip()
        say(f"  {g('connectorName') or 'Source'}: status={g('status')} sendAttempts={g('sendAttempts')}")
        for k in ("processingErrorContent", "responseErrorContent"):
            e = m.find(k); c = (e.findtext("content") or "").strip() if e is not None else ""
            for l in [x for x in c.splitlines() if x.strip() and not x.strip()[:3].isdigit() and not x.strip().startswith("at ")][:14]: say("    " + l[:220])
def reprocess_errors():
    login(); api(f"/channels/{channel.CID}/messages/_reprocess?status=ERROR&replace=true&filterDestinations=false", "", "POST"); time.sleep(3)

# ---------- test 1: images, checked one layer at a time ----------
class Cap(logging.Handler):
    def emit(self, r):
        m = r.getMessage().strip()
        if m: say(f"      scanner log | {r.levelname[0]}: {m}")
def image_test():
    from pydicom.dataset import Dataset, FileMetaDataset
    from pydicom.uid import RLELossless, CTImageStorage, generate_uid
    from pynetdicom import AE
    from pynetdicom.sop_class import Verification
    s = load("scanner.json"); host, port = s["pacs_host"], s["pacs_port"]
    lg = logging.getLogger("pynetdicom"); lg.handlers = [Cap()]; lg.setLevel(logging.INFO); lg.propagate = False
    say(f"IMAGE TEST  {s['my_ae_title']} -> {s['pacs_ae_title']} at {host}:{port}")
    try: socket.create_connection((host, port), 4).close(); say("  1 network port     OK")
    except OSError as e: say(f"  1 network port     FAIL  {e}"); return False
    ctx = ssl.create_default_context(cafile=CERT / "scanner-trusted.pem"); ctx.load_cert_chain(CERT / "scanner.crt", CERT / "scanner.key")
    try:
        with ctx.wrap_socket(socket.create_connection((host, port), 4), server_hostname=host) as t: say(f"  2 TLS certificate  OK    {t.version()}, PACS certificate valid until {t.getpeercert()['notAfter']}")
    except (ssl.SSLError, OSError) as e: say(f"  2 TLS certificate  FAIL  {e}"); return False
    uid = generate_uid(); ds = Dataset(); ds.file_meta = FileMetaDataset()
    ds.SOPClassUID, ds.SOPInstanceUID, ds.StudyInstanceUID, ds.SeriesInstanceUID = CTImageStorage, uid, generate_uid(), generate_uid()
    ds.PatientName, ds.PatientID, ds.Modality, ds.StudyDescription = "TESTPATIENT^FAKE", "TEST-0001", "CT", "LAB FAKE CT"
    ds.Rows = ds.Columns = 64; ds.SamplesPerPixel = 1; ds.PhotometricInterpretation = "MONOCHROME2"; ds.BitsAllocated = ds.BitsStored = 8; ds.HighBit = 7; ds.PixelRepresentation = 0
    px = bytes(200 if (x - 32) ** 2 + (y - 32) ** 2 < 500 else 20 for y in range(64) for x in range(64))
    from pydicom.pixels.encoders import RLELosslessEncoder
    from pydicom.encaps import encapsulate
    ds.PixelData = encapsulate([RLELosslessEncoder.encode(px, rows=64, columns=64, samples_per_pixel=1, bits_allocated=8, bits_stored=8, pixel_representation=0, photometric_interpretation="MONOCHROME2", number_of_frames=1, encoding_plugin="pydicom")]); ds["PixelData"].VR = "OB"; ds["PixelData"].is_undefined_length = True
    ds.file_meta.TransferSyntaxUID = RLELossless; ds.file_meta.MediaStorageSOPClassUID = CTImageStorage; ds.file_meta.MediaStorageSOPInstanceUID = uid
    ae = AE(ae_title=s["my_ae_title"]); ae.acse_timeout = ae.dimse_timeout = ae.network_timeout = 10
    ae.add_requested_context(Verification); ae.add_requested_context(CTImageStorage, RLELossless)
    a = ae.associate(host, port, ae_title=s["pacs_ae_title"], tls_args=(ctx, host))
    if not a.is_established: say("  3 association      FAIL  (the PACS answered but refused the conversation)"); return False
    say("  3 association      OK")
    ok = False
    try:
        st = a.send_c_echo(); code = f"0x{st.Status:04X}" if st and "Status" in st else "no status"
        say(f"  4 C-ECHO (ping)    {'OK  ' if code == '0x0000' else 'FAIL'}  {code}")
        st = a.send_c_store(ds); code = f"0x{st.Status:04X}" if st and "Status" in st else "no status"
        ok = code == "0x0000"; say(f"  5 C-STORE (image)  {'OK  ' if ok else 'FAIL'}  {code}")
    except Exception as e: say(f"  5 C-STORE (image)  FAIL  {type(e).__name__}: {e}")
    if a.is_established: a.release()
    if ok:
        tok = base64.b64encode(f"{SECRET['orthanc_user']}:{SECRET['orthanc_password']}".encode()).decode()
        r = urllib.request.Request("http://127.0.0.1:8042/tools/find", json.dumps({"Level": "Instance", "Query": {"SOPInstanceUID": uid}}).encode(), {"Authorization": "Basic " + tok})
        ok = len(json.loads(urllib.request.urlopen(r).read())) == 1; say(f"  6 image in archive {'OK' if ok else 'FAIL'}")
    return ok

# ---------- test 2: admission message ----------
def hl7_test():
    c = load("admissions.json"); mid = "LAB" + time.strftime("%H%M%S") + str(random.randint(10, 99)); name = "TESTPATIENT^SIOBHÁN"
    msg = "\r".join([f"MSH|^~\\&|ADMISSIONS|HOSPITAL|ROUTER|HOSPITAL|{time.strftime('%Y%m%d%H%M%S')}||ADT^A01|{mid}|P|2.5||||||UNICODE UTF-8", f"EVN|A01|{time.strftime('%Y%m%d%H%M%S')}",
                     f"PID|1||TEST-0001^^^LAB^MR||{name}||19700101|F", f"PV1|1|I|{c['ward']}^BED1"]) + "\r"
    say(f"MESSAGE TEST  admission {mid} for {name}, ward {c['ward']} -> router {c['router_host']}:{c['router_port']}")
    b = msg.encode("utf-8"); b = b"\x0b" + b + b"\x1c\r" if c["mllp_framing"] else b
    try:
        with socket.create_connection((c["router_host"], c["router_port"]), 4) as k:
            k.settimeout(8); k.sendall(b); r = b""
            while b"\x1c\r" not in r:
                d = k.recv(65536)
                if not d: break
                r += d
    except socket.timeout: say("  1 reply (ACK)      FAIL  no answer in 8 seconds"); return False
    except OSError as e: say(f"  1 reply (ACK)      FAIL  {e}"); return False
    msa = [l for l in r.decode("utf-8", "replace").strip("\x0b\x1c\r").split("\r") if l.startswith("MSA")]
    ok = bool(msa) and msa[0].split("|")[1] == "AA"; say(f"  1 reply (ACK)      {'OK  ' if ok else 'FAIL'}  {msa[0] if msa else r[:80]}")
    time.sleep(2.5); f = RUN / "ehr.log"; got = [l for l in (f.read_text(encoding="utf-8").splitlines() if f.exists() else []) if f"id={mid} " in l]
    q = queued(); say(f"  2 arrived in EHR   {'OK  ' if got else 'FAIL'}  {got[0] if got else 'not in the EHR log'}"); say(f"  3 router queue     {'OK  ' if q == 0 else 'WARN'}  {q} waiting")
    good = bool(got) and name in got[0]
    if got: say(f"  4 name is correct  {'OK' if good else 'FAIL  sent ' + name}")
    return ok and good and q == 0

# ---------- faults ----------
def edit(f, **k): d = load(f); d.update(k); save(f, d)
def b3(): edit("orthanc.json", DicomModalities={}); restart_orthanc()
def f3(): edit("orthanc.json", DicomModalities={"ct1": {"AET": "CT_SCANNER1", "Host": "127.0.0.1", "Port": 11113}}); restart_orthanc()
def b4(): make_cert("pacs", "localhost", "ca", -366, -1); restart_orthanc()
def f4(): make_cert("pacs", "localhost", "ca"); restart_orthanc()
def b5(): make_ca("newca", "Lab Hospital CA 2027"); make_cert("pacs", "localhost", "newca"); restart_orthanc()
def f5(): (CERT / "scanner-trusted.pem").write_text((CERT / "ca.crt").read_text() + (CERT / "newca.crt").read_text())
def ts(*u): edit("orthanc.json", AcceptedTransferSyntaxes=["1.2.840.10008.1.2", "1.2.840.10008.1.2.1", *u]); restart_orthanc()
def f7():
    start_ehr()
    for _ in range(30):
        if queued() == 0: break
        time.sleep(1)
def f8(): edit("router.json", ward_map={"ED": "EMERGENCY", "ICU": "INTENSIVE-CARE", "ICU2": "INTENSIVE-CARE-2"}); deploy(); reprocess_errors()
FAULTS = {
 1: ("image", "scanner uses the wrong port", lambda: edit("scanner.json", pacs_port=11112), lambda: edit("scanner.json", pacs_port=4242)),
 2: ("image", "scanner calls the PACS by the wrong name (AE title)", lambda: edit("scanner.json", pacs_ae_title="OLDPACS"), lambda: edit("scanner.json", pacs_ae_title="LABPACS")),
 3: ("image", "scanner is not registered on the PACS", b3, f3),
 4: ("image", "PACS certificate has expired", b4, f4),
 5: ("image", "PACS certificate comes from a CA the scanner does not trust", b5, f5),
 6: ("image", "PACS does not accept the scanner's image compression", ts, lambda: ts("1.2.840.10008.1.2.5")),
 7: ("message", "EHR is down, messages queue in the router", stop_ehr, f7),
 8: ("message", "new ward code has no mapping in the router", lambda: edit("admissions.json", ward="ICU2"), f8),
 9: ("message", "sender does not use MLLP framing", lambda: edit("admissions.json", mllp_framing=False), lambda: edit("admissions.json", mllp_framing=True)),
 10: ("message", "wrong character set, accented names are damaged", lambda: (edit("router.json", incoming_charset="ISO-8859-1"), deploy()), lambda: (edit("router.json", incoming_charset="UTF-8"), deploy())),
}
def reset(): baseline(); baseline_certs()
def start():
    RUN.mkdir(exist_ok=True)
    if not (CFG / "orthanc.json").exists() or not (CERT / "pacs.crt").exists(): reset()
    say("Starting PACS, EHR and router (router takes about 30 seconds)..."); start_orthanc(); start_ehr(); start_router(); status()
def stop_all(): stop("orthanc", 8042); stop("router", 8445); stop("ehr", 6662); say("All lab programs stopped.")
def status():
    for n, p, d in (("orthanc", 4242, "PACS, image archive"), ("router", 6661, "hospital message router"), ("ehr", 6662, "patient-record system")): say(f"  {d:26} {'RUNNING' if alive(n) and port_open(p) else 'STOPPED'}  port {p}")
def marks(): return {n: (RUN / f"{n}.log").stat().st_size if (RUN / f"{n}.log").exists() else 0 for n in ("orthanc", "router")}
def server_logs(m, kind):
    n = "orthanc" if kind == "image" else "router"; time.sleep(1)
    with open(RUN / f"{n}.log", "rb") as f: f.seek(m[n]); t = f.read().decode("utf-8", "replace")
    skip = ("HttpServer", "http.cpp", "HTTP ", "/tools/find")
    ls = [l for l in t.splitlines() if l.strip() and not any(x in l for x in skip)]
    say(f"SERVER LOG ({n}), new lines only"); [say("  " + l[:260]) for l in ls[:45]] or say("  (nothing logged)")
    if kind == "message": last_message()
def logs():
    say("PACS LOG, last 12 useful lines")
    ls = [l for l in (RUN / "orthanc.log").read_text("utf-8", "replace").splitlines() if "DICOM" in l or l[:1] in "EW"]; [say("  " + l[:240]) for l in ls[-12:]]
    say("ROUTER LOG, last 8 lines"); [say("  " + l[:240]) for l in (RUN / "router.log").read_text("utf-8", "replace").splitlines()[-8:]]
    last_message(); say(f"Router queue: {queued()} waiting")
def test(kind=None):
    r = [f() for k, f in (("image", image_test), ("message", hl7_test)) if kind in (None, k)]; say("RESULT: " + ("PASS" if all(r) else "FAIL")); return all(r)
def demo(n):
    kind, title, brk, fix = FAULTS[n]; LINES.clear(); say(f"##### CASE {n}: {title}   ({time.strftime('%Y-%m-%d %H:%M')})")
    out = {}
    for stage, act in (("BEFORE (healthy)", None), ("BROKEN", brk), ("AFTER FIX", fix)):
        say(f"\n===== {stage} =====")
        if act: act()
        m = marks(); out[stage] = test(kind)
        if stage == "BROKEN": server_logs(m, kind)
    if n == 7: say(f"Queue after the EHR came back: {queued()}"); say("EHR log, last lines:"); [say("  " + l) for l in (RUN / "ehr.log").read_text(encoding="utf-8").splitlines()[-3:]]
    if n == 8: say("EHR log, last lines (the failed admission was reprocessed first):"); [say("  " + l) for l in (RUN / "ehr.log").read_text(encoding="utf-8").splitlines()[-2:]]
    good = list(out.values()) == [True, False, True]; say(f"\nCASE {n}: {'VERIFIED - healthy, broken, then fixed' if good else 'NOT VERIFIED ' + str(out)}")
    EVID.mkdir(exist_ok=True); (EVID / f"case-{n:02}.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    baseline(); baseline_certs() if n in (4, 5) else None
    if n in (4, 5): restart_orthanc()
    if n == 8: deploy()
    return good
def main(a):
    sys.stdout.reconfigure(encoding="utf-8"); c = a[0] if a else "help"
    if c == "start": start()
    elif c == "stop": stop_all()
    elif c == "status": status()
    elif c == "test": test()
    elif c == "logs": logs()
    elif c == "apply": restart_orthanc(); deploy(); say("Config files reloaded.")
    elif c == "break":
        hidden = a[1:] == ["random"]; n = random.randint(1, 10) if hidden else int(a[1]); FAULTS[n][2](); (RUN / "current-fault.txt").write_text(str(n))
        say("A hidden fault is now active. Run: lab test" if hidden else f"Case {n} is now active: {FAULTS[n][1]}. Run: lab test")
    elif c == "fix":
        n = int(a[1]) if len(a) > 1 else int((RUN / "current-fault.txt").read_text()); FAULTS[n][3](); say(f"Case {n} fixed: {FAULTS[n][1]}. Run: lab test")
    elif c == "reset": reset(); restart_orthanc(); start_ehr(); deploy(); say("Lab is healthy again.")
    elif c == "demo":
        r = {n: demo(n) for n in (FAULTS if a[1] == "all" else [int(a[1])])}; print("\nSUMMARY"); [print(f"  case {n:2}  {'VERIFIED' if v else 'NOT VERIFIED'}  {FAULTS[n][1]}") for n, v in r.items()]
    else: print(__doc__); [print(f"  {n:2}  {v[1]}") for n, v in FAULTS.items()]
if __name__ == "__main__": main(sys.argv[1:])
