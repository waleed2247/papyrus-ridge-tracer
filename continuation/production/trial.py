"""Run one production comparison, postprocess twice and score every target.

Use an existing pinned GrowPatch rerun with --reuse-growpatch or provide
--app, --normal and --m7. Never substitutes the published scalar baseline.
"""
import argparse
from pathlib import Path
from subprocess import run
import sys

from check_direct import paths
from growpatch import TRIALS

HERE=Path(__file__).resolve().parent


def call(script,*args):
    print('Running',script,*args,flush=True)
    run([sys.executable,str(HERE/script),*map(str,args)],check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('up',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('trial',choices=tuple(TRIALS))
    parser.add_argument('--app',type=Path)
    parser.add_argument('--normal',type=Path)
    parser.add_argument('--m7')
    parser.add_argument('--reuse-growpatch',action='store_true')
    parser.add_argument('--new-footprint',action='store_true',
                        help='record a new M7 manifest instead of requiring these exact input tiles')
    parser.add_argument('--corrections-only',action='store_true',
                        help='skip the three expensive geometry evaluations')
    a=parser.parse_args()
    w=a.work.resolve()
    up=a.up.resolve()
    prefix,fits=paths(w,a.trial)
    gp=fits[0]
    switch=['--trial',a.trial]
    dirs=fits[1:] if a.reuse_growpatch else fits
    scores=[w/(prefix+s) for s in ('growpatch','snap','smooth')]
    pins=w/('pins-'+a.trial.lower()+'.json')
    if not a.corrections_only:
        dirs=dirs+scores
    for path in [pins,*dirs]:
        if path.exists():
            parser.error('use fresh destination '+str(path))
    if a.reuse_growpatch:
        if not (gp/(TRIALS[a.trial]+'.npz')).is_file():
            parser.error('missing requested GrowPatch fit')
    else:
        if not all((a.app,a.normal,a.m7)):
            parser.error('supply --app --normal --m7')
        call('growpatch.py',up,w/'cases',a.app.absolute(),a.normal.resolve(),gp,a.m7,*switch)
    level=w/'m7/0'
    require=[] if a.new_footprint else ['--pins',HERE/('m7-'+a.trial.lower()+'.json')]
    call('fetch_support.py',gp,level,pins,*switch,*require)
    call('snap.py',gp,level,fits[1],*switch)
    call('snap.py',gp,level,fits[2],*switch,'--smooth')
    if not a.corrections_only:
        chunks={'A':(200,200,8),'B':(10,10,10)}.get(a.trial,(12,)*3)
        for mode,fit,out,size in zip(('growpatch','snap','smooth'),fits,scores,chunks,strict=True):
            call('measure.py',up,w/'cases',fit,out,mode,*switch,'--chunk',size)


if __name__=='__main__':
    main()
