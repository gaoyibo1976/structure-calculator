"""R1 专项对照，非生产验算。计算只接受几何与钢筋量，表值仅供事后比较。"""
import csv
from decimal import Decimal, ROUND_HALF_UP
from math import pi, sin, isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AREA = {"7.1": 40, "9.0": 64, "10.7": 90, "12.6": 125, "14.0": 154}


def probe(d, t, dp, ap, release=33500, net=True):
    """单位 mm、N、MPa；只处理同心 PHC，As=0。"""
    a = pi*t*(d-t)
    ac = a-ap if net else a
    n = 200000/38000
    pt = 994/(1+200000/release*ap/ac)
    cpt = pt*ap/ac
    creep = (2*n*cpt+40)/(1+2*n*cpt/pt)
    relax = .035*(pt-2*creep)
    pe = pt-creep-relax
    pc = pe*ap/ac
    p0_loss = 994-creep-relax
    p0_compat = pe+n*pc
    a0 = a+(n-1)*ap
    i0 = pi*(d**4-(d-2*t)**4)/64+(n-1)*ap*dp**2/8
    w0 = 2*i0/d
    if net:
        assert isclose(pc*a0, p0_compat*ap, rel_tol=1e-12)
    def bending(z, axial_kn=0):
        f = .94*35.9*a
        alpha = (1000*axial_kn+(.55*z+.45*1000)*ap)/(f+(400+.45*(1000-z))*ap)
        at = .45*(1-alpha)
        assert 0 <= alpha <= 1 and 0 <= at <= 1
        assert abs(alpha*(f+400*ap)-at*(1000-z)*ap-z*ap-1000*axial_kn)<1e-6
        return ((f*(d-t)+400*ap*dp)*sin(pi*alpha)+(1000-z)*ap*dp*sin(pi*at))/(2*pi*1e6)
    return dict(pc=pc, loss_mr=bending(p0_loss), compat_mr=bending(p0_compat),
                pt=pt, creep=creep, relax=relax, pe=pe, p0_loss=p0_loss, p0_compat=p0_compat,
                mcr1=pc*w0/1e6, mcr2=(pc+1.9*3.11)*w0/1e6,
                ncr1=pc*a0/1000, ncr2=(pc+3.11)*a0/1000,
                nt=.85*ap, nr07=.7*35.9*a/1000, nr08=.8*35.9*a/1000,
                a=a, a0=a0, i0=i0, w0=w0, ac=ac,
                **({f"section_at_{k}kn": bending(p0_loss,k) for k in (1000,2000)}
                   if (d,t,dp)==(400,95,308) and ap in (630,640) else {}))


def shown(value, step):
    return Decimal(str(value)).quantize(Decimal(step), rounding=ROUND_HALF_UP)


def main():
    with (ROOT/"page_samples.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows)==len({tuple(r.values())[:6] for r in rows})==30
    for page in ("24", "25"):
        sample = [r for r in rows if r["pdf_page"]==page]
        assert len(sample)==15
        for release, net in [(33500, True), (33500, False), (36000, True), (38000, True)]:
            hits = [0,0,0]
            for r in sample:
                args = [int(r[x]) for x in ("d_mm","t_mm","dp_mm")]
                p = probe(*args, int(r["bars"])*AREA[r["diam_mm"]], release, net)
                if page=="24" and args[0]==400 and r["sigma_pc_mpa"] in ("5.75","5.84") and net and release==33500:
                    print(r["bars"], {k:round(v,6) for k,v in p.items()})
                    for k in (1000,2000):
                        b = p[f"section_at_{k}kn"]
                        print("N kN / B and B-N*ea in kNm",k,round(b,3),round(b-k*.02,3))
                for i,k in enumerate(("pc","loss_mr","compat_mr")):
                    truth = Decimal(r["mr_knm" if i else "sigma_pc_mpa"])
                    ok = shown(p[k],"1" if i else "0.01")==truth
                    hits[i] += ok
                    if not ok and i<2 and release==33500 and net:
                        print("DIFF", args,r["bars"],r["diam_mm"],k,p[k],truth)
            print(page,release,"net" if net else "gross","pc/loss/compat",hits)


if __name__ == "__main__":
    main()
