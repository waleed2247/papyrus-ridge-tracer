"""Draw both incremental referrals in the second PHerc. 332 screen. Standard library only."""
from tally332 import read, cases
from html import escape

screen = read('screen_next')
scores = read('scores_next')
ids = [p for p,y,f in cases('screen','_next') if f['extended'] and not f['review']]
if ids!=['next_5500_019','next_5500_030']:
    raise ValueError('Expected both incremental referrals')
ink, muted, yes, no, other = '#163048','#42596e','#03736d','#d5dfea','#b94114'


def label(x,y,text,size=18,color=ink,bold=400,align='start'):
    print(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{bold}" '
          f'text-anchor="{align}">{escape(text)}</text>')


if __name__=='__main__':
    print('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 461" font-family="DejaVu Sans, sans-serif">')
    print('<title>Growth votes on the two additional PHerc. 332 review cases</title>')
    print('<rect width="940" height="461" fill="white"/>')
    label(30,40,'Where the track votes stop',29,ink,700)
    label(30,72,'PHerc. 332    /    Two added reviews    /    Both passed the four original checks',18,muted)
    for i,p in enumerate(ids):
        x=30+460*i
        r=screen[p]
        s=scores[p]
        if 'X' in r['states']:
            raise ValueError('Unexpected off-window point')
        label(x,119,'Patch '+p[-3:],23,ink,700)
        color=other if int(s['failed']) else yes
        label(x+410,119,'Failure caught' if int(s['failed']) else 'False alarm',21,color,700,'end')
        for j,key in enumerate(('start','growth')):
            name='Start' if j==0 else 'Growth'
            label(x+95+220*j,157,name+'   '+r[key+'_seen']+'/100',18,muted,600,'middle')
        for code,fill in [('A',yes),('.',no),('D',other)]:
            d = []
            for k,c in enumerate(r['states']):
                row,col=divmod(k,20)
                if c==code:
                    d.append(f'M{x+19*col+30*(col//10)} {173+19*row}h16v16h-16Z')
            if d:
                print(f'<path fill="{fill}" d="{"".join(d)}"/>')
        label(x,394,f"{int(s['wrong']):,} / 1,600 outside tolerance",19,ink,600)
    for x,c,text in [(30,yes,'Majority vote'),(266,no,'No track nearby'),(540,other,'Other winding')]:
        print(f'<rect x="{x}" y="422" width="16" height="16" fill="{c}"/>')
        label(x+25,437,text,17,muted)
    print('</svg>')
