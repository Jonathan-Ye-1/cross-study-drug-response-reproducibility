"""Regenerate the gCSI adaptation and PRISM screening report figures."""
import argparse
import csv
import json
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", required=True, type=Path)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
root = Path(__file__).resolve().parents[1]
followups = root / "B_txgemma/followups"
extension = followups / "extended_aac"
config = json.loads((followups / "gcsi_target_adaptation.json").read_text())
models = config["b_comparison"]["overall"]["results"]
source, target = models["source_lora"], models["target_lora"]

blue, orange, slate, grid, ink = map(HexColor, ('#20548D','#B84B1B','#667582','#D8DEE4','#182733'))
def text(c, x, y, string, *, centered=False, right=False, bold=False, size=9, color=ink):
    c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
    c.setFillColor(color)
    (c.drawCentredString if centered else c.drawRightString if right else c.drawString)(x,y,string)

def axis(c, left, width, bottom, top, maximum, ticks, suffix=''):
    for value in ticks:
        x = left + width * value / maximum
        c.setStrokeColor(grid)
        c.setLineWidth(.45)
        c.line(x,bottom,x,top)
        text(c,x,bottom-12,f'{value:g}{suffix}',centered=True,size=8)
    return lambda value: left + width * value / maximum

c = canvas.Canvas(str(args.output / "gcsi_target_adaptation.pdf"), pagesize=(290, 129))
x = axis(c, 91, 181, 25, 101, .5, [0,.1,.2,.3,.4,.5])
for label, y, key in [('Pooled',83,'spearman'),('Mean within-drug',49,'mean_per_drug_spearman')]:
    text(c, 3,y-3,label,bold=True,size=8.4)
    for dy, value, color in ((5,float(source[key]),slate),(-5,float(target[key]),blue)):
        c.setFillColor(color)
        c.rect(x(0),y+dy-2.6,x(value)-x(0),5.2,fill=1,stroke=0)
        text(c,x(value)+3,y+dy-2.8,f'{value:.3f}',size=8)
for x0, label, color in [(63,'Source LoRA',slate),(144,'Source + target LoRA',blue)]:
    c.setFillColor(color); c.rect(x0,115,7,6,fill=1,stroke=0)
    text(c,x0+10,114,label,size=8)
text(c,181,2,'Spearman correlation',centered=True,size=8.5)
c.save()

def lookup(path, **criteria):
    with path.open() as f:
        return next(r for r in csv.DictReader(f) if all(r[k]==v for k,v in criteria.items()))
full = lookup(extension / 'top10/full/top10_comparison.csv', study='PRISM',group='unseen',model='LightGBM')
pair = lookup(extension / 'top10/expression_only/top10_fingerprint_comparison.csv', study='PRISM',drug_group='unseen')
items = [('Full LightGBM',float(full['top10_recall']),slate),
         ('Screening XGBoost\n+ fingerprints',float(pair['full_top10_recall']),blue),
         ('Screening XGBoost\nexpression only',float(pair['cell_only_top10_recall']),orange)]
c = canvas.Canvas(str(args.output / "prism_top10_recovery.pdf"), pagesize=(297,134))
x = axis(c,102,173,27,127,16,[0,4,8,12,16],'%')
for (label,value,color), y in zip(items,(110,79,48)):
    for i, line in enumerate(label.splitlines()):
        text(c,3,y+3-9*i,line,size=8.5,bold=i==0)
    c.setFillColor(color)
    c.rect(x(0),y-4,x(100*value)-x(0),8,fill=1,stroke=0)
    text(c,x(100*value)+4,y-3,f'{100*value:.2f}%',size=8.5,bold=True)
text(c,188,3,'Mean top-decile recovery',centered=True,size=8.5)
c.save()
