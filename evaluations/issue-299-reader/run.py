"""Send every request to each model through llama-server, with the START-DOCS.bat server arguments.

Usage: python3 run.py --server <llama-server> --requests requests.jsonl --out <folder> <model.gguf>...
Writes <folder>/<model name>.jsonl (one answer per request) and, on Windows, <model name>.peak.txt
(the server's peak working set in bytes). Stop: kill the pid in <folder>/run.pid.
Standard library only.
"""
import argparse, json, os, subprocess, sys, time, urllib.error, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--server", required=True, help="llama-server binary the installer put on the drive")
ap.add_argument("--requests", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--threads", default="4")
ap.add_argument("--port", default="8081")
ap.add_argument("--limit", type=int, default=3 * 3600, help="whole-job time limit, seconds")
ap.add_argument("models", nargs="+")
a = ap.parse_args()

START = time.time()
os.makedirs(a.out, exist_ok=True)
reqs = [json.loads(l) for l in open(a.requests, encoding="utf-8")]
with open(os.path.join(a.out, "run.pid"), "w") as f:
    f.write(str(os.getpid()))
URL = f"http://127.0.0.1:{a.port}"


def get(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status


def peak(pid):  # Windows only: peak working set of the server process
    if os.name != "nt":
        return None
    out = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Process -Id {pid}).PeakWorkingSet64"],
                         capture_output=True, text=True).stdout.strip()
    return int(out) if out.isdigit() else None


for model in a.models:
    arm = os.path.basename(model)[:-5] if model.endswith(".gguf") else os.path.basename(model)
    log = open(os.path.join(a.out, f"{arm}.server.log"), "w", encoding="utf-8")
    # START-DOCS.bat: -c 4096 -ngl 0 -t 4 --offline --host 127.0.0.1 --port 8081 --cors-origins localhost --path <folder>
    args = [a.server, "-m", model, "-c", "4096", "-ngl", "0", "-t", a.threads, "--offline", "--host", "127.0.0.1",
            "--port", a.port, "--cors-origins", "localhost", "--path", a.out]
    srv = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
    t0 = time.time()
    while True:
        try:
            if get(f"{URL}/health") == 200:
                break
        except Exception:
            pass
        if srv.poll() is not None or time.time() - t0 > 300:
            srv.kill()
            sys.exit(f"server {arm} did not start")
        time.sleep(1)
    print(arm, "server up", round(time.time() - t0, 1), "s", flush=True)
    out = open(os.path.join(a.out, f"{arm}.jsonl"), "w", encoding="utf-8")
    for r in reqs:
        if time.time() - START > a.limit:
            srv.kill()
            sys.exit("job time limit")
        rec = {"id": r["id"], "arm": arm}
        if r["body"] is None:
            rec["skipped"] = "0 passages"
        else:
            data = json.dumps(r["body"]).encode()
            q = urllib.request.Request(f"{URL}/v1/chat/completions", data=data,
                                       headers={"Content-Type": "application/json"})
            t = time.time()
            try:
                with urllib.request.urlopen(q, timeout=900) as resp:
                    res = json.load(resp)
                    rec["http"] = resp.status
                ch = res["choices"][0]
                rec.update(content=ch["message"]["content"], finish=ch.get("finish_reason"), usage=res.get("usage"),
                           timings=res.get("timings"))
            except urllib.error.HTTPError as e:
                rec.update(http=e.code, error=e.read().decode("utf-8", "replace")[:500])
            except Exception as e:
                rec.update(http=None, error=repr(e))
            rec["seconds"] = round(time.time() - t, 2)
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        out.flush()
        print(arm, r["id"], rec.get("seconds"), rec.get("finish"), rec.get("http"), flush=True)
    out.close()
    pk = peak(srv.pid)
    if pk is not None:
        with open(os.path.join(a.out, f"{arm}.peak.txt"), "w") as f:
            f.write(f"{pk}\n")
    print(arm, "peak working set", pk, flush=True)
    srv.terminate()
    srv.wait(30)
    log.close()
print("DONE", round(time.time() - START), "s", flush=True)
