"""核对签发包和盲录件，独立于后续生产模块。无回包时仍可用 --portable 核对公开签发数据。"""
import argparse
import csv
import hashlib
import json
import math
import unicodedata
from collections import Counter
from decimal import Decimal
from pathlib import Path
from probe import AREA, probe, shown

HERE = Path(__file__).resolve().parent
PACKETS = HERE.parents[2] / "incoming"
DIGESTS = {
    "A01": "B692946D33A5E144FBB1ECE8DD626BB8A4437096DC08AF10573B373DD60480AC",
    "A02": "804E9FAA7F35319D276F6C9E894094163ABE8FC56381E948CDF78C0BE30A6365",
}
METRICS = ("pc", "mr", "mcr1", "mcr2", "nt", "ncr1", "ncr2", "nr07", "nr08")
REF = ("sigma_pc_mpa", "mr_knm", "mcr1_knm", "mcr2_knm", "nt_kn",
       "ncr1_kn", "ncr2_kn", "nr_side_hammer_kn", "nr_top_kn")


def rows(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def packet(name):
    path = PACKETS / name / "raw.csv"
    assert hashlib.sha256(path.read_bytes()).hexdigest().upper() == DIGESTS[name]
    items = [r for r in rows(path) if r["pdf_page"]=="24"]
    assert len(items)==34
    return items


def verify_record(p, ref, packets):
    variant = p["key"].split("/")[1]
    assert variant == f"{p['bars']}x{p['diam_mm']}"
    assert p["key"] == ref["key"] and ref["pdf_page"]=="24"
    assert ref["source_row"] == {"7x10.7":"6","10x9.0":"7"}[variant]
    assert p["bar_area_mm2"] == AREA[p["diam_mm"]]
    assert (p["d_mm"],p["t_mm"],p["dp_mm"],p["as_mm2"]) == (400,95,308,0)
    assert p["kind"]=="AB" and p["series"]=="PHC"
    bar = variant.replace("x","φD")
    expected = ["400","95","AB",bar if variant=="7x10.7" else "("+bar+")","φb4","308"]
    expected.extend(list(ref.values())[3:])
    for records in packets:
        group = [r for r in records if r["variant"]==variant]
        assert len({r["field"] for r in group})==17
        assert [unicodedata.normalize("NFKC",r["raw_value"]).replace("^","") for r in group] == expected
    z = probe(400,95,308,p["bars"]*p["bar_area_mm2"])
    for metric, field in zip(METRICS, REF):
        value = z["loss_mr" if metric=="mr" else metric]
        assert shown(value, "0.01" if metric=="pc" else "1")==Decimal(ref[field]),field
    return z


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser()
    parser.add_argument("--portable",action="store_true")
    args = parser.parse_args()
    packets = [] if args.portable else [packet(n) for n in DIGESTS]
    spec = json.loads((HERE/"inputs.json").read_text(encoding="utf8"))
    assert spec["schema"]=="PHC-G1.1" and spec["mode"]=="atlas"
    assert spec["method"]=="PHC-23G409-R1"
    assert spec["material"] == dict(grade="C80",fc_mpa=35.9,ftk_mpa=3.11,ec_mpa=38000,
        ec_release_mpa=33500,release_basis="C45_PROXY",ep_mpa=200000,fptk_mpa=1420,
        fpy_mpa=1000,fpy_comp_mpa=400,alpha_1=.94,gamma_cr=1.9,control_ratio=.7,
        creep_factor=2,shrinkage=.0002,relaxation_ratio=.035,tension_factor=.85)
    assert spec["processes"]==["hammer","side_press","top_press"]
    refs = rows(HERE/"reference.csv")
    assert len(refs)==len(spec["piles"])==len({r["key"] for r in refs})==2
    for p,r in zip(spec["piles"],refs):
        z = verify_record(p,r,packets)
        assert math.isclose(z["a"],91027.64713776426,rel_tol=1e-12)
        print(r["key"],"9/9", "sample only")
    cases=rows(HERE/"page_samples.csv")
    assert len(cases)==len({tuple(r.values())[:6] for r in cases})==30
    for page in ("24","25"):
        counts = Counter()
        for r in cases:
            if r["pdf_page"]!=page:
                continue
            args0 = [int(r[x]) for x in ("d_mm","t_mm","dp_mm")]
            z=probe(*args0,int(r["bars"])*AREA[r["diam_mm"]])
            for field in ("pc","loss_mr","compat_mr"):
                target=Decimal(r["sigma_pc_mpa" if field=="pc" else "mr_knm"])
                counts[field]+=int(shown(z[field],"0.01" if field=="pc" else "1")==target)
        assert (counts["pc"],counts["loss_mr"],counts["compat_mr"])==(15,15,8 if page=="24" else 4)
        print(page,counts)
    print("PASS. Source packets checked:",len(packets))


if __name__=="__main__":
    main()
