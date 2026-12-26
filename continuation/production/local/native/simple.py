"""Conservative M7-only native operator. No CT data or forecast required."""
from ordinary import run as operator


def run(source,out,scan,side,box,level,download=False,pins=None):
    return operator(source,out,scan,side,box,None,level,download,pins)
