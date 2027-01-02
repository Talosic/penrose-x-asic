"""Local-only PENROSE-X compiler workbench; Python standard library server."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from protocol_compile import compile_spec
from protocol_optimize import optimize
from assemble import commands, encode

ROOT=Path(__file__).resolve().parent
MAX_BODY=512_000

def examples():
    result={}
    p=ROOT/"protocol_specs"
    for f in sorted(p.glob("compiler_*.json")):
        result[f.stem]=json.loads(f.read_text())
    f=p/"optimizer_two_mode.json"
    if f.is_file():result["optimizer_two_mode"]=json.loads(f.read_text())
    f=ROOT/"unseen_protocol_corpus.json"
    if f.is_file():
        for entry in json.loads(f.read_text())["entries"]:
            result[f"post_freeze_{entry['contract']['id']:02}"]=entry["specification"]
    return result

def compile_request(data):
    spec=data["spec"]
    if not isinstance(spec,dict):raise ValueError("Protocol must be a JSON object")
    tx=data.get("tx",165)
    if type(tx) is not int or not 0<=tx<=255:raise ValueError("TX must be an integer from 0 to 255")
    opt=data.get("optimize",False)
    if type(opt) is not bool:raise ValueError("Optimize must be true or false")
    cert=None
    if opt:
        reduced,words,cert=optimize(spec)
        _,report=compile_spec(reduced)
    else:
        words,report=compile_spec(spec)
    return dict(source_states=len(spec["states"]),descriptor_count=len(words),
                capacity=32,clock_hz=report["clock_hz"],report=report,certificate=cert,
                firmware=words,hex_words=[f"{encode(w):016x}" for w in words],
                host_records=commands(words,tx))

class Handler(BaseHTTPRequestHandler):
    def send_body(self,status,body,kind):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(body)
    def json(self,status,data):
        self.send_body(status,json.dumps(data).encode(),"application/json; charset=utf-8")
    def do_GET(self):
        if self.path=="/":
            self.send_body(200,(ROOT/"workbench/index.html").read_bytes(),"text/html; charset=utf-8")
        elif self.path=="/api/examples":
            self.json(200,examples())
        else:self.json(404,{"error":"Not found"})
    def do_POST(self):
        if self.path!="/api/compile":return self.json(404,{"error":"Not found"})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=MAX_BODY:raise ValueError("Request too large or empty")
            data=json.loads(self.rfile.read(n))
            self.json(200,compile_request(data))
        except (ValueError,KeyError,TypeError,IndexError,OverflowError,ZeroDivisionError,RecursionError) as e:
            self.json(400,{"error":str(e)})
        except Exception as e:
            self.log_error("Compiler exception: %s",e)
            self.json(500,{"error":"Unexpected compiler error; see local terminal"})
    def log_message(self,fmt,*args):super().log_message(fmt,*args)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    a=p.parse_args()
    server=ThreadingHTTPServer(("127.0.0.1",a.port),Handler)
    print(f"PENROSE-X workbench: http://127.0.0.1:{server.server_port}",flush=True)
    print("Press Ctrl+C to stop.",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
