"""Run the ORIGINAL optimizer CLI on collected NetworkX inputs.
Execute from the optimizer repository root. No replacement algorithms used.
"""
import argparse, subprocess, sys
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--data-dir',type=Path,default=Path('results/real_world')); args=parser.parse_args()
    if not Path('main.py').is_file(): parser.error('Run from the original optimizer repository root containing main.py.')
    for scope,algorithms in [('full',['greedy','absolute','ratio']),('small',['greedy','absolute','ratio','brute-force','branch-and-bound'])]:
        source=args.data_dir/f'networkx_{scope}.json'
        for alg in algorithms:
            cmd=[sys.executable,'main.py','--input',str(source),'--algorithm',alg]
            print('\n>>>',' '.join(cmd),flush=True)
            result=subprocess.run(cmd,capture_output=True,text=True)
            path=args.data_dir/f'optimizer_{scope}_{alg}.txt'
            path.write_text(result.stdout+'\n'+result.stderr)
            print(result.stdout,end=''); print(result.stderr,end='',file=sys.stderr)
            result.check_returncode()
    print('\nOriginal CLI output saved under',args.data_dir)
if __name__=='__main__': main()
