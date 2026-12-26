"""Run the three sampling offsets and dense diagnostic on the lower-band predictions."""
from argparse import ArgumentParser
from pathlib import Path

from phases332 import sweep, track_overlay, save


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('source','band','pred','out'):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    link=track_overlay.upstream(a.source)
    save(a.out,list(sweep(link,a.band,[('screen_lower',a.pred)])))
