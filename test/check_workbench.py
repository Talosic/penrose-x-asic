"""Standard-library endpoint tests against real compiler and optimizer."""
import json,sys,threading,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"software"))
from demo_server import Handler,ThreadingHTTPServer
server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}"
def get(path):return urllib.request.urlopen(url+path).read()
def post(data):
    req=urllib.request.Request(url+"/api/compile",data=json.dumps(data).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
try:
    assert b"PENROSE-X" in get("/")
    ex=json.loads(get("/api/examples"))
    assert len(ex)>=37
    for name,spec in ex.items():
        opt=name=="optimizer_two_mode"
        status,r=post(dict(spec=spec,tx=165,optimize=opt))
        assert status==200,(name,r)
        assert r["descriptor_count"]<=32 and len(r["host_records"])==19*r["descriptor_count"]+3
        if opt:assert r["descriptor_count"]==22 and r["source_states"]==40 and r["certificate"]
    assert post(dict(spec=ex["optimizer_two_mode"],optimize=False))[0]==400
    assert post(dict(spec=ex["optimizer_two_mode"],tx=256,optimize=True))[0]==400
    print(f"PASS workbench HTTP: {len(ex)} examples; optimizer; host record counts; rejected overflow and payload.")
finally:server.shutdown();server.server_close()
