"""Verify distance bins against the turn analysis and plot the five long runs."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def data():
    with (ROOT/'distance.csv').open() as f:
        rows=list(csv.DictReader(f))
    with (ROOT/'turn_comparison.csv').open() as f:
        total={r['case']:r for r in csv.DictReader(f) if r['subset']=='all' and int(r['total'])==320**2}
    if len(total)!=5 or {r['case'] for r in rows}!=set(total):
        raise ValueError('Expected five long cases')
    for name,ref in total.items():
        part=[r for r in rows if r['case']==name]
        if [(int(r['start']),int(r['end'])) for r in part]!=[(1+i,40+i) for i in range(0,320,40)]:
            raise ValueError('Bad strip layout')
        for k,v in [('same','same'),('different','different'),('clear','target_clear'),('missing_all','proposal_missing')]:
            if sum(int(r[k]) for r in part)!=int(ref[v]):
                raise ValueError('Turn counts disagree')
        for r in part:
            if int(r['sites'])!=12800 or not 0<sum(int(r[k]) for k in ('same','different','unresolved'))==int(r['clear'])<=12800:
                raise ValueError('Inconsistent totals')
    for j in range(8):
        part=[r for r in rows if int(r['end'])==40*(j+1)]
        yield [sum(int(r[k]) for r in part) for k in ('same','different','unresolved')]


def plot():
    colors=['#167064','#a73b23','#ced7df']
    print('<svg xmlns="http://www.w3.org/2000/svg" width="970" height="535" viewBox="0 0 970 535">')
    print('<title>PHerc0139 turn agreement as a function of distance from the approved edge</title>')
    print('<rect width="970" height="535" fill="#fbfcfb"/><g font-family="DejaVu Sans, sans-serif" fill="#142f3f">')
    def label(x,y,s,sz=15,w=400,anchor='start'):
        print(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{w}" text-anchor="{anchor}">{s}</text>')
    label(23,36,'How far does the tracker stay on the reference turn?',25,700)
    label(23,65,'Five 15.2 mm runs on PHerc. 139, each split into eight consecutive strips. No restarts.')
    for i,txt in enumerate(['Same turn','Different turn','Unresolved']):
        x=[187,337,512][i]
        print(f'<rect x="{x}" y="87" width="14" height="14" fill="{colors[i]}"/>')
        label(x+20,100,txt,14,700)
    label(23,100,'Travel (mm)',14,700)
    for x,t in zip([737,835,939],['Same','Different','Unresolved']):
        label(x,100,t,13,700,'end')
    for i,counts in enumerate(data()):
        y=121+i*42
        x=187.
        label(23,y+19,f'{i*1.8984:.1f} – {(i+1)*1.8984:.1f}',16)
        for j,count in enumerate(counts):
            f=count/sum(counts)
            print(f'<rect x="{x:.3f}" y="{y}" width="{470*f:.3f}" height="26" fill="{colors[j]}"/>')
            x+=470*f
            label([737,835,939][j],y+19,f'{100*f:.1f}%',16,700 if j==0 else 400,'end')
    label(23,479,'Each strip includes 64,000 targets. Percentages use only targets assigned confidently by the second mesh.',14)
    label(23,501,'Unresolved includes missing predictions. Turn agreement is a geometric test, subject to error in both surfaces.',14)
    label(23,522,'Papyrus Ridge  ·  Vesuvius Challenge  ·  M. Nestorović  ·  A. Hadjinicolaou  ·  CC BY-NC 4.0',12)
    print('</g></svg>')


if __name__=='__main__':
    plot()
