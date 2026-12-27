"""Local two-view diagnostic. The hand fibre is never fed to the CT walker."""
from hashlib import sha256
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter

from case081 import diagnose, CT_SHA
from transfer import branch, check, s


def plot(root, folder, dest):
    stats, dist, xyz = diagnose(root)
    with np.load(folder/'081.npz',allow_pickle=False) as data:
        ct, marks = data['ct'],data['points']
    check(sha256(ct.astype('<f4').tobytes()).hexdigest()==CT_SHA,'different CT')
    true_marks=s.frame(dict(s.rows(root/'hundred.csv'))['081'])[2]
    check(np.allclose(marks,true_marks), 'different marks')
    fit = branch.predict(ct,marks)
    check(fit['strong'] and fit['vote']==branch.NAMES[0] and fit['votes']==9,'different fit')
    line = np.array(fit['trace'])
    image = gaussian_filter(ct,(.85,.40,.40))[12].T
    low,high=np.percentile(image,[.6,99.6])
    ink,teal,muted='#122b3a','#016b66','#475f6c'
    fig = plt.figure(figsize=(10.8,8.3),facecolor='white')
    def note(x,y,value,size=10,color=ink,bold=False):
        fig.text(x,y,value,size=size,color=color,weight='bold' if bold else 'normal')
    note(.06,.949,'PHERC. 139     /     ONESHEET 081     /     ABD ELILAH 1753',10,teal,True)
    note(.06,.895,'Where the hand fibre leaves the CT view',21,ink,True)
    note(.06,.859,'Nine of ten Papyrus Ridge paths supported A. The hand-fibre benchmark favours B.',11)
    ax=fig.add_axes([.06,.525,.88,.305])
    ax.imshow(image,cmap='gray',vmin=low,vmax=high,interpolation='nearest')
    ax.set(xlim=(6,277),ylim=(116,44))
    ax.set_axis_off()
    ax.plot(*line.T,color='#ffad33',ls=(0,(2.5,2)),lw=1.7)
    for (x,y),txt,col in zip(marks,('P','A','B'),('#ffffff','#44ecff','#fa7ef3')):
        ax.scatter(x,y,s=60,edgecolor='black',linewidth=1,c=col,zorder=4)
        ax.text(x+5,y+1.6,txt,color=col,fontsize=11,weight='bold',
                bbox={'facecolor':'#101e23','alpha':.95,'pad':1.5,'edgecolor':'none'})
    ax.plot([16,16+200/s.PITCH],[110]*2,color='white',lw=2.5)
    ax.text(16,106,'0.2 mm',color='white',fontsize=9,weight='bold',
            bbox={'facecolor':'#121818','alpha':.85,'pad':1,'edgecolor':'none'})
    note(.06,.498,'Orange dashed line   Central CT walk from P       A   VOLUTA       B   spiral-fit-repair',10,ink,True)
    note(.06,.469,'The fibre is omitted from the image because it leaves this plane. Its perpendicular distance is shown below.',9.7,muted)
    ax=fig.add_axes([.119,.213,.811,.222])
    x=dist/1000
    ax.axhspan(0,stats['slab_half_width_um'],color='#e4edf2')
    ax.axhspan(0,stats['outer_walk_um'],color='#bcdad9')
    ax.plot(x,abs(xyz[:,2]),color=teal,lw=2.6)
    ax.scatter(x[-1],abs(xyz[-1,2]),s=45,color=teal,zorder=4)
    ax.annotate('192 µm at the key sample',xy=(x[-1],abs(xyz[-1,2])),
                xytext=(-10,-1),textcoords='offset points',ha='right',color=teal,weight='bold',fontsize=10)
    ax.text(1.05,38,'Full CT slab to 57.6 µm',ha='right',color=ink,fontsize=9.5)
    ax.text(1.05,9,'Walk centres to 28.8 µm',ha='right',color=ink,fontsize=9.5)
    ax.set(xlim=(0,1.075),ylim=(0,215),yticks=[0,50,100,150,200])
    ax.set_xlabel('Distance along the hand fibre from P (mm)',color=ink,labelpad=5)
    ax.set_ylabel('Off-plane distance (µm)',color=ink,labelpad=6)
    ax.tick_params(labelsize=9,colors=muted)
    for key,sp in ax.spines.items():
        sp.set_visible(key not in ('top','right'))
        sp.set_color('#869ba3')
    note(.06,.117,'The fibre exits the sampled slab after 0.38 mm. The benchmark miss stands.',11,ink,True)
    note(.06,.089,'This shows a limit of the view. It cannot locate a physical sheet change or establish why OneSheet missed.',9.7,muted)
    note(.06,.049,'CT adapted from Angelotti et al., Vesuvius Challenge, scan 20260102150214 (CC BY-NC 4.0). Fibre lt_20260903T061642538_000048.',8,muted)
    note(.06,.03,'Papyrus Ridge   /   27 Dec 2026      •      P and key from Pray Apostel. Marks from AndreasHad and Abd Elilah.',8,muted)
    fig.savefig(dest,dpi=150)
    plt.close(fig)


if __name__=='__main__':
    plot(*map(Path,sys.argv[1:]))
