import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import *
S = getSampleStyleSheet(); F = []
H = lambda t: F.append(Paragraph(t, S['Heading2']))
P = lambda t: F.append(Paragraph(t, S['BodyText']))
def T(rows):
    F.append(Table(rows, style=[('GRID',(0,0),(-1,-1),.4,'grey'),('BACKGROUND',(0,0),(-1,0),'#e8e8e8'),('FONTSIZE',(0,0),(-1,-1),8)], hAlign='LEFT'))

H('CFO memo: should Zippto keep night delivery?')
P('<b>Decision:</b> Do not keep nights as they run today. (1) End free night delivery and charge Rs 25. (2) Keep night delivery in Bengaluru and Mumbai. (3) Pause or consolidate night stores in Gurugram and Hyderabad. Review after 4 weeks.')
P('<b>Evidence 1: nights lose money.</b> Contribution margin is Rs -21.52 per night order against Rs 97.17 by day. Night orders have lower AOV (Rs 475 vs 575), higher rider cost (Rs 58) and carry about Rs 70 of store cost each.')
P('<b>Evidence 2: the loss is uneven.</b> Among fee-paying (control) users, night margin per order is Rs +10.7 in Bengaluru and +4.5 in Mumbai, but -37.3 in Gurugram and -38.5 in Hyderabad (store cost allocated over all orders in that city).')
P('<b>Evidence 3: free delivery does not build a lasting habit.</b> Night orders per user rose 14.9% overall, but the weekly lift fell from 36.6% (week 9) to 0.0% (week 16). Night conversion and day orders did not change significantly. Contribution per assigned user fell Rs 14.19 (95% CI -20.41 to -7.96).')
P('<b>Risks:</b> City figures use current volume; charging everyone will lower night orders and raise store cost per order, so Mumbai may be only break-even. No night fee other than Rs 0 and Rs 25 was tested. Closing stores was not tested and could lose some day loyalty. 8 weeks is short; week 16 is a single week.')
F.append(PageBreak())

H('M1 Data quality')
T([['Issue','Rows affected','Fix'],
 ['Duplicate order rows','3,702','One row per order_id (app copy kept)'],
 ['UTC timestamps (legacy_pos, Z suffix)','102,224 raw','+5:30 to IST before any date or hour logic'],
 ['Non-standard city spellings','102,359 raw','City taken from the store master'],
 ['Test orders (C_TEST_QA, GMV Rs 1)','917 raw, 900 after dedup','Removed'],
 ['Refunds as negative rows (<id>-R)','10,005 after dedup','Joined to parent order; use parent time'],
 ['Cancelled orders','8,661 after test removal','Excluded']])
P('Counts: 340,249 raw, then 336,547 after dedup, 335,647 after removing tests, 316,981 delivered. Refund rows are stamped 6 hours after their order, so using their own time would move money between day and night.')
H('M2 Unit economics')
P('Margin = 22% x (GMV - discount) + delivery fee - rider cost by IST hour - Rs 7 packaging - store cost. Store cost = Rs 2,300 x 16 night stores x 56 nights, including empty nights, spread over each city’s night orders. As the cost sheet defines it, the headline figure does not deduct refunds; also removing the 22% margin on refunded GMV gives night Rs -24.36 and day Rs 94.88. <b>Night orders are not margin-positive.</b>')
h = pd.read_csv('cm_hourband_city.csv')
T([['Hour band']+list(h.columns[1:])]+[[r[0]]+[f'{v:.1f}' for v in r[1:]] for r in h.values.tolist()])
H('M3 The 12 answers (queries in answers.md)')
T([['Q','Answer'],['1','316,981 delivered orders'],['2','Net GMV (Rs): Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52'],['3','16.89% night'],['4','AOV: night Rs 475.08, day Rs 575.30'],['5','On-time: night 80.31%, day 66.58%'],['6','Margin per order: night Rs -21.52, day Rs 97.17'],['7','Hyderabad (Rs -52.14)'],['8','85.72% of 8,968 night customers'],['9','Refund rate: night 2.719%, day 1.810%'],['10','3,702'],['11','102,224'],['12','Free 0.7467, control 0.6501, lift 14.85%']])
H('M4 Experiment readout')
P('Randomisation: 21,098 free vs 20,902 control (sample ratio p=0.34), city mix balanced (p=0.49), pre-launch orders (p=0.83) and GMV (p=0.53) balanced. Night fees match assignment exactly (free Rs 0, control Rs 25). Welch t-test, 95% CI, user as the unit.')
r = pd.read_csv('experiment_results.csv')
T([['Metric','Free','Control','Diff (95% CI)','p']]+[[x.metric,f'{x.free:.3f}',f'{x.control:.3f}',f'{x["diff"]:.3f} ({x.ci_low:.3f}, {x.ci_high:.3f})',f'{x.p:.4f}'] for _,x in r.iterrows()])
P('AOV and margin per order are averaged per buyer. Buyers are a post-treatment group, so read those two as descriptive. <b>Novelty:</b> lift declines by about 4.3 points per week (linear fit, p=0.002). The 8-week average overstates the lasting effect.')
H('Bonus')
P('Night users vs others, day orders per user since launch: 3.439 vs 3.437. No sign that night users order more by day (a correlation, not a causal test). Night demand forecast (linear trend x weekday factor; 14-day holdout error 4.4%): about 3,439, 3,388, 3,337 and 3,286 orders in the four weeks from 23 November.')
H('M7 AI judgment')
P('<b>Where AI helped:</b> Claude (Anthropic) profiled the data, wrote the SQL pipeline, experiment tests, dashboard and this report draft.')
P('<b>Checks:</b> row counts reconciled at each step; duplicate pairs compared field by field; night fees compared with experiment assignment; pre-launch balance tested.')
P('<b>Where AI was wrong:</b> its first refund check joined the refund order_id directly to orders and reported all 10,128 refund rows as orphans. The ids carry a -R suffix; after stripping it, every refund matched a delivered order.')
SimpleDocTemplate('report.pdf', pagesize=A4, topMargin=40, bottomMargin=40).build(F)
