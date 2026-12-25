"""Fake patient-record system (EHR). Receives HL7 over MLLP on 127.0.0.1:6662, stores it, answers AA."""
import socketserver, time, pathlib
RUN = pathlib.Path(__file__).resolve().parent.parent / "run"
class H(socketserver.BaseRequestHandler):
    def handle(self):
        buf = b""
        while True:
            try: d = self.request.recv(65536)
            except OSError: return
            if not d: return
            buf += d
            while b"\x0b" in buf and b"\x1c\r" in buf:
                raw = buf[buf.index(b"\x0b") + 1:buf.index(b"\x1c\r")]
                buf = buf[buf.index(b"\x1c\r") + 2:]
                text = raw.decode("utf-8", "replace")
                seg = {l.split("|")[0]: l.split("|") for l in text.split("\r") if l}
                msh, pid, pv1 = seg.get("MSH", []), seg.get("PID", []), seg.get("PV1", [])
                g = lambda s, i: s[i] if len(s) > i else ""
                with open(RUN / "ehr.log", "a", encoding="utf-8") as f:
                    f.write(f"{time.strftime('%H:%M:%S')} RECEIVED id={g(msh,9)} type={g(msh,8)} patient={g(pid,3)} name={g(pid,5)} ward={g(pv1,3)}\n")
                ack = f"MSH|^~\\&|EHR|LAB|{g(msh,2)}|{g(msh,3)}|{time.strftime('%Y%m%d%H%M%S')}||ACK|A{g(msh,9)}|P|2.5\rMSA|AA|{g(msh,9)}\r"
                self.request.sendall(b"\x0b" + ack.encode() + b"\x1c\r")
class S(socketserver.ThreadingTCPServer):
    daemon_threads = True
if __name__ == "__main__":
    with S(("127.0.0.1", 6662), H) as s: s.serve_forever()
