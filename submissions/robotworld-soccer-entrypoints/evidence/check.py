"""Run on Linux with Python 3.11+ and bash. Never run a generated simulator command."""
import sys, hashlib, json, os, subprocess, tempfile, shlex
from pathlib import Path

if len(sys.argv)!=3:
    raise SystemExit("python check.py OCT_SOURCE DEC_SOURCE")
files=json.loads(Path(__file__).with_name("inputs.json").read_text())
batch=["bash","scripts/run_humanoid_soccer.sh","run","--dry-run"]
suite=[sys.executable,"-m","environment.evaluation.runner","--bench","humanoid_soccer","run",
       "--cases","play-soccer","--dry-run","--model","fixture","--codex-home","empty"]
def trial(name,argv,rc,expected):
    proc=subprocess.run(argv,cwd=root,env={"PATH":os.environ["PATH"],"HOME":str(root/"empty"),
        "ROLLOUTS":"1","MODEL":"fixture","WORLD_PYTHON":sys.executable,"PYTHONDONTWRITEBYTECODE":"1"},
        text=True,capture_output=True,timeout=20,check=False)
    lines=[x for x in proc.stdout.splitlines() if " --sim-time " in x]
    if proc.returncode!=rc or len(lines)!=int(rc==0):
        raise RuntimeError(name+" unexpected exit or number of commands "+str(proc.returncode)+" "+proc.stderr[-180:])
    if rc:
        if expected not in proc.stderr: raise RuntimeError(name+" wrong rejection")
        print(name,"exit",rc,expected)
        return
    parts=shlex.split(lines[0])
    def flag(k): return parts[parts.index("--"+k)+1]
    secs=float(flag("sim-time"))
    notes="--controller-notes" in parts
    disabled="--disable-coding-control" in parts
    if not any(s.endswith("/humanoid_soccer/docker/run.py") for s in parts): raise ValueError(name)
    if (secs,flag("seed"),flag("mode"),notes,disabled)!=(expected,"2","direct",expected==20,expected==6):
        raise ValueError(name+" command mismatch")
    print(name,"exit 0",secs,"s",int(secs*50),"steps @50Hz seed=2 mode=direct notes=",notes,"disable_control=",disabled)
for label,src in zip(["a80e4275","a13423fd"],sys.argv[1:]):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"empty").mkdir()
        for f,digest in files.items():
            dest=root/f
            if not dest.resolve().is_relative_to(root.resolve()): raise ValueError(f)
            data=(Path(src)/f).read_bytes().replace(b"\r\n",b"\n").rstrip(b"\n")+b"\n"
            if hashlib.sha256(data).hexdigest()!=digest: raise ValueError("source mismatch "+f)
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
        print(label,len(files),"input hashes OK")
        trial("batch",batch,0,6)
        trial("suite",suite,0,20)
        trial("batch300",batch+["--task-steps","play-soccer=300"],0,6)
        trial("suite1000",suite+["--steps","1000"],0,20)
        trial("batch1000",batch+["--task-steps","play-soccer=1000"],2,"1000 exceeds native horizon 300")
        trial("suite300",suite+["--steps","300"],1,"Soccer case has a fixed step budget")
