"""Fixed PHerc. 139 screen. True = review, False = pass, None = unknown."""
from dataclasses import dataclass


def union(*flags):
    if any(flag is True for flag in flags):
        return True
    return None if None in flags else False


def ratio(counts, a, b):
    if counts is None:
        return None
    n, total = counts
    if type(n) is not int or type(total) is not int or not 0 <= n <= total:
        raise ValueError('Expected a nonnegative count and denominator')
    return b*n < a*total if total else None


@dataclass(frozen=True)
class Evidence:
    vertices: int
    full: tuple | None = None       # (kept, eligible)
    growth: tuple | None = None     # (kept, eligible)
    votes: tuple | None = None      # (majority count, seen)
    refused: bool = False

    def evaluate(self):
        if type(self.vertices) is not int or self.vertices <= 0:
            raise ValueError('Missing valid vertices')
        if type(self.refused) is not bool or (self.refused and (self.full or self.growth)):
            raise ValueError('Invalid cutter status')
        full = self.refused or ratio(self.full,4,5)
        growth = ratio(self.growth,4,5)
        if self.growth and self.full:
            a,b = self.full
            c,d = self.growth
            if c>a or d-c>b-a:
                raise ValueError('Growth must be a subset of full quads')
        winding = sparse = None
        if self.votes is not None:
            low = ratio(self.votes,19,20)
            best,seen = self.votes
            if seen and best==0:
                raise ValueError('Votes lack a winner')
            sparse = ratio((seen,self.vertices),1,2)
            winding = seen<30 or low
        original = union(full,winding)
        return dict(full=full,winding=winding,sparse=sparse,growth=growth,
                    original=original,review=union(original,sparse,growth),
                    complete=None not in (full,winding,sparse,growth))
