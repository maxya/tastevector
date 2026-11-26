import argparse
import json
import os
import sys
from .core import Invalid, load, train, rank, next_pair, evaluate

def main(argv=None):
    p=argparse.ArgumentParser(prog="tastevector");s=p.add_subparsers(dest="cmd",required=True)
    for name in ("train","rank","next","evaluate"):
        c=s.add_parser(name);c.add_argument("--data",required=True)
        if name=="train": c.add_argument("--out",required=True)
        if name in ("rank","next"):
            c.add_argument("--profile",required=True);c.add_argument("--task",required=True)
    a=p.parse_args(argv)
    try:
        d=load(a.data)
        if a.cmd=="train":
            profile=train(d)
            fd=os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w",encoding="utf-8") as f:
                json.dump(profile,f,indent=2,allow_nan=False);f.write("\n")
            print("Local profile written. Treat it as private.")
        else:
            result=evaluate(d) if a.cmd=="evaluate" else (rank if a.cmd=="rank" else next_pair)(load(a.profile),d,a.task)
            print(json.dumps(result,indent=2,allow_nan=False))
        return 0
    except (Invalid,OSError,UnicodeError,TypeError,ValueError,OverflowError,RecursionError) as e:
        print("Rejected: "+(str(e) if isinstance(e,Invalid) else "local_input_or_io_error"),file=sys.stderr);return 2

if __name__=="__main__": raise SystemExit(main())
