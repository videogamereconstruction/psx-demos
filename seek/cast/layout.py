"""rectangles of people.png (128 x 256)"""
from meshkit import Chart
V = dict(coatf=Chart(0, 0, 44, 94), coatb=Chart(44, 0, 44, 94), sleeve=Chart(88, 0, 26, 48),
         handl=Chart(114, 0, 14, 24), handr=Chart(114, 24, 14, 24), scarf=Chart(88, 48, 40, 12),
         scend=Chart(88, 60, 12, 34), skirt=Chart(100, 60, 28, 16), stock=Chart(100, 76, 28, 18),
         head=Chart(0, 94, 72, 44), bun=Chart(72, 94, 18, 18), boot=Chart(90, 94, 38, 26), sole=Chart(90, 120, 18, 6),
         cuff=Chart(108, 120, 8, 6), wisp=Chart(72, 112, 18, 26), neck=Chart(90, 126, 26, 12), spare=Chart(116, 120, 12, 18))
J = dict(head=Chart(0, 138, 72, 44), vestf=Chart(72, 138, 28, 34), vestb=Chart(100, 138, 28, 34),
         shortf=Chart(0, 182, 30, 26), shortb=Chart(30, 182, 30, 26), sleeve=Chart(60, 182, 24, 32), hand=Chart(84, 172, 14, 20),
         leg=Chart(98, 172, 30, 26), shoe=Chart(98, 198, 30, 16), ear=Chart(84, 192, 14, 14), sole=Chart(84, 206, 14, 4), bow=Chart(84, 210, 14, 4), collar=Chart(0, 208, 60, 6))
L = dict(body=Chart(0, 214, 48, 42), glass=Chart(48, 214, 32, 42), brass=Chart(80, 214, 32, 42), cap=Chart(112, 214, 16, 42))
