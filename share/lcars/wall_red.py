import random, math, os, sys
SD=sys.argv[1]; OUT=sys.argv[2]
W,H=3840,2160; random.seed(1701)
O='#ff2a2a'; PE='#ff8a7a'; LA='#c0303a'; PW='#ff5c4d'; RU='#8a1520'; TA='#ff6a50'; BL='#ffb3a8'
o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">','''<defs>
<radialGradient id="sky" cx="45%" cy="45%" r="80%"><stop offset="0" stop-color="#1a0507"/><stop offset="0.6" stop-color="#04050b"/><stop offset="1" stop-color="#010103"/></radialGradient>
<radialGradient id="neb" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#8f1d1d" stop-opacity="0.35"/><stop offset="0.5" stop-color="#4a0d12" stop-opacity="0.18"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<radialGradient id="neb2" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#b85a2a" stop-opacity="0.16"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<radialGradient id="planet" cx="30%" cy="28%" r="80%"><stop offset="0" stop-color="#5a2a2a"/><stop offset="0.35" stop-color="#2a0e10"/><stop offset="0.7" stop-color="#0a1222"/><stop offset="1" stop-color="#020306"/></radialGradient>
<radialGradient id="atmo" cx="50%" cy="50%" r="50%"><stop offset="0.9" stop-color="#ff6a5a" stop-opacity="0"/><stop offset="0.955" stop-color="#ff6a5a" stop-opacity="0.45"/><stop offset="1" stop-color="#ff6a5a" stop-opacity="0"/></radialGradient>
<linearGradient id="streak" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#cfe3ff" stop-opacity="0"/><stop offset="1" stop-color="#cfe3ff" stop-opacity="0.9"/></linearGradient>
<filter id="b"><feGaussianBlur stdDeviation="40"/></filter>
</defs>''',
f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
'<ellipse cx="1500" cy="800" rx="1300" ry="650" fill="url(#neb)" transform="rotate(-18 1500 800)"/>',
'<ellipse cx="2300" cy="1500" rx="900" ry="420" fill="url(#neb2)" transform="rotate(12 2300 1500)"/>']
for _ in range(700):
    x,y=random.uniform(0,W),random.uniform(0,H); r=random.choice([0.8,1,1,1.4,1.8,2.4]); a=random.uniform(.15,.85)
    c=random.choice(['#ffffff','#dfe9ff','#fff1dc','#cfe0ff'])
    o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{c}" opacity="{a:.2f}"/>')
# warp streaks radiating from a vanishing point
vx,vy=1750,980
for _ in range(110):
    ang=random.uniform(0,2*math.pi); d0=random.uniform(250,1700); L=random.uniform(60,420)*(d0/1000)
    x1,y1=vx+math.cos(ang)*d0,vy+math.sin(ang)*d0; deg=math.degrees(ang)
    o.append(f'<rect x="{x1:.0f}" y="{y1-1.2:.0f}" width="{L:.0f}" height="{random.choice([1.5,2,2.5])}" fill="url(#streak)" opacity="{random.uniform(.25,.7):.2f}" transform="rotate({deg:.1f} {x1:.0f} {y1:.0f})"/>')
# planet, lower right, partly off-screen
px,py,pr=3150,1820,760
o.append(f'<circle cx="{px}" cy="{py}" r="{pr*1.06:.0f}" fill="url(#atmo)"/>')
o.append(f'<circle cx="{px}" cy="{py}" r="{pr}" fill="url(#planet)"/>')
o.append(f'<path d="M {px-pr*0.95:.0f} {py-pr*0.3:.0f} A {pr} {pr} 0 0 1 {px+pr*0.2:.0f} {py-pr*0.98:.0f}" stroke="#ff9a8a" stroke-width="5" fill="none" opacity="0.55"/>')
# ---- LCARS frame ----
F='font-family="Antonio" font-weight="600"'
T=150; X=70; CW=230   # top-bar y, left x, column width
def txt(x,y,s,size=34,fill='#000',anchor='end'): o.append(f'<text x="{x}" y="{y}" {F} font-size="{size}" fill="{fill}" text-anchor="{anchor}" letter-spacing="2">{s}</text>')
o.append('<g opacity="0.92">')
# top elbow
bh=56; E1=650
o.append(f'<path d="M {X} {E1} L {X} {T+150} A 150 150 0 0 1 {X+150} {T} L 2350 {T} L 2350 {T+bh} L {X+CW+60} {T+bh} A 60 60 0 0 0 {X+CW} {T+bh+60} L {X+CW} {E1} Z" fill="{O}"/>')
txt(X+CW-18,E1-22,'01-4471')
# top bar segments + pill end
segs=[(2370,2680,LA),(2700,2780,RU),(2800,3420,PW),(3440,3560,PE)]
for a,b,c in segs: o.append(f'<rect x="{a}" y="{T}" width="{b-a}" height="{bh}" fill="{c}"/>')
o.append(f'<path d="M 3580 {T} L {3760-bh/2} {T} A {bh/2} {bh/2} 0 0 1 {3760-bh/2} {T+bh} L 3580 {T+bh} Z" fill="{O}"/>')
txt(3740,T+120,'RED ALERT',size=78,fill=O)
txt(3740,T+175,'ALL HANDS TO BATTLE STATIONS · SHIELDS UP',size=34,fill=LA)
txt(3740,T+250,f'STARDATE {SD}',size=56,fill=PE)
# left column blocks
y=E1+14
for h,c,lab in [(150,PE,'02-7719'),(260,LA,'03-1138'),(90,RU,'04-2246'),(200,PW,'05-9862'),(120,TA,'06-3301')]:
    o.append(f'<rect x="{X}" y="{y}" width="{CW}" height="{h}" fill="{c}"/>'); txt(X+CW-18,y+h-18,lab); y+=h+14
# bottom elbow
B=1930; E2=y
o.append(f'<path d="M {X} {E2} L {X+CW} {E2} L {X+CW} {B-bh-60} A 60 60 0 0 0 {X+CW+60} {B-bh} L 2100 {B-bh} L 2100 {B} L {X+150} {B} A 150 150 0 0 1 {X} {B-150} Z" fill="{LA}"/>')
txt(X+CW-18,E2+48,'07-0047')
segs=[(2120,2300,O),(2320,3000,PE),(3020,3100,RU),(3120,3560,PW)]
for a,b,c in segs: o.append(f'<rect x="{a}" y="{B-bh}" width="{b-a}" height="{bh}" fill="{c}"/>')
o.append(f'<path d="M 3580 {B-bh} L {3760-bh/2} {B-bh} A {bh/2} {bh/2} 0 0 1 {3760-bh/2} {B} L 3580 {B} Z" fill="{LA}"/>')
# small readout grid next to the column
for r in range(6):
    for cidx in range(4):
        v=random.randint(10,9999); col=random.choice([PE,LA,PW,O,BL])
        txt(X+CW+120+cidx*150,E1+60+r*52,f'{v:04d}',size=30,fill=col,anchor='start')
for i,w in enumerate([900,760,620]):
    o.append(f'<rect x="{3760-w}" y="{T+290+i*46}" width="{w}" height="26" rx="13" fill="{O}" opacity="{0.9-i*0.25}"/>')
o.append('</g>')
o.append('</svg>')
open(OUT,'w').write('\n'.join(o))
