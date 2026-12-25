"""Draw split-specific comparisons of five methods without source volumes."""
import csv
from decimal import Decimal
from pathlib import Path
from summary import collect, GROUPS, ROOT

METHODS = [("cc","Components","#788895"), ("villa","Villa with CT","#95669c"),
           ("loomline","Loomline","#5080aa"), ("ridge","Ridge v2.1","#08766f"),
           ("repair","Repair","#b35027")]


def plot():
    rows = collect()
    with (ROOT/"scores/villa_context.csv").open() as stream:
        for v in csv.DictReader(stream):
            cube = rows[v["cube"]]
            if any(Decimal(cube["cc"][k]) != Decimal(v["cc_"+k])
                   for k in ("erl", "erl_merge_penalized")) or v["split"] != cube["cc"]["split"]:
                raise ValueError("Villa context row mismatch")
            cube["villa"] = v
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1030" height="950" viewBox="0 0 1030 950">',
           '<title>ScrollGT v3 raw and merge-penalized expected run length by size and split</title>',
           '<rect width="1030" height="950" fill="#f7f6f1"/>',
           '<g font-family="DejaVu Sans, Arial, sans-serif" fill="#18384a">']
    def text(x, y, value, size=14, weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{value}</text>')
    text(20,35,"Expected run length by benchmark split",24,700)
    text(20,64,"ScrollGT v3   /   2-voxel tolerance   /   Means in voxels   /   Higher is better",16)
    text(385,98,"RAW ERL",14,700)
    text(708,98,"MERGE-PENALIZED ERL",14,700)
    for g,(side,split,scroll,n) in enumerate(GROUPS):
        cubes = [r for i,r in rows.items() if r["cc"]["split"]==split
                 and i.startswith(scroll.lower()+"_") and int(r["cc"]["side"])==side]
        if len(cubes)!=n:
            raise ValueError("wrong group size")
        y = 111 + 151*g
        out.append(f'<path d="M20 {y}H1010" stroke="#b9c9c8"/>')
        text(20,y+31,scroll+"   "+str(side)+"³",18,700)
        text(20,y+56,split.replace("_"," ").capitalize(),15)
        text(20,y+79,f"{n} cubes",14)
        for j,(id_,name,color) in enumerate(METHODS):
            yy = y+26+j*26
            text(203,yy,name,15,650 if j>2 else 400)
            for x,metric,limit in ((385,"erl",250),(708,"erl_merge_penalized",120)):
                v=sum(Decimal(c[id_][metric]) for c in cubes)/n
                if v>limit:
                    raise ValueError("axis overflow")
                w=float(v)*215/limit
                out.append(f'<rect x="{x}" y="{yy-12}" width="215" height="12" fill="#e3e8e5"/>')
                out.append(f'<rect x="{x}" y="{yy-12}" width="{w:.2f}" height="12" fill="{color}"/>')
                text(x+288, yy, f"{v:.2f}",14,600 if j>2 else 400,"end")
    text(20,890,"Scales start at zero and end at 250 (raw) or 120 (penalized). Compare methods within each group.",15)
    text(20,916,"Villa uses scan context. Repair adds inferred voxels. The other three methods label the unchanged mask.",15)
    out.append("</g></svg>")
    return "\n".join(out)+"\n"


if __name__=="__main__":
    print(plot(),end="")
