"""Build a PHerc. 139 comparison or validate the JSON saved by a reviewer."""
import argparse
import json
from pathlib import Path

from . import build, feedback


def make(a):
    from ..session import SiteSession
    from .local_ct import local_site
    if any(a.out.resolve().is_relative_to(p.resolve()) for p in (a.pack,a.manifest.parent)):
        raise ValueError("Use a fresh output folder outside the original pack and CT folder")
    with SiteSession(a.pack/'segments') as session:
        if a.place is not None:
            from ..markers import locate
            marker=next((x for x in locate(a.pack) if x.place==a.place),None)
            if marker is None:
                raise ValueError("Place ID missing")
            v=marker.inspect(session,tear=a.tear)
        else:
            v=session.inspect(*a.center,tear=a.tear,host_diagonal=True)
    site=local_site(v,a.manifest)
    # A hash ties the exported page to the exact native window, even on repeated crops.
    site['window_sha256']=v.report['window_sha256']
    data=build.field(site)
    a.out.mkdir(exist_ok=False)
    build.save(a.out/'comparison.html',data)
    build.save(a.out/'trace-only.html',build.masked(data))
    report=dict(v.report,place=a.place,kit=data['kit'])
    with (a.out/'case.json').open('x',encoding='utf8') as stream:
        json.dump(report,stream,indent=2,allow_nan=False)
    print(v.report['decision'],*v.report['reasons'])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('new',help='Build CT-only and comparison pages for a nominated site')
    q.add_argument('pack',type=Path)
    q.add_argument('manifest',type=Path)
    arg=q.add_mutually_exclusive_group(required=True)
    arg.add_argument('--place',type=int)
    arg.add_argument('--center',type=int,nargs=3,metavar=('TURN','ROW','COL'))
    q.add_argument('--tear',action='store_true')
    q.add_argument('--out',type=Path,required=True)
    r=sub.add_parser('read',help='Validate a review using the corresponding full comparison HTML')
    r.add_argument('comparison',type=Path)
    r.add_argument('feedback',type=Path)
    r.add_argument('--out',type=Path,required=True)
    r.add_argument('--trace',action='store_true',help='Expect feedback from trace-only.html')
    e=sub.add_parser('archive',help='Rebuild historical comparison from the original six-site CT file')
    e.add_argument('original',type=Path)
    e.add_argument('diagnostics',type=Path)
    e.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    if a.cmd=='new':
        make(a)
    elif a.cmd=='archive':
        build.save(a.out,build.examples(a.original,a.diagnostics))
    else:
        feedback.convert(feedback.load(a.feedback),build.read_page(a.comparison),a.out,trace=a.trace)


if __name__=='__main__':
    main()
