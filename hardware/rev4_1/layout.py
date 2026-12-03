"""New one-sheet BBM layout. Executed by build_schematic.py in its namespace."""
PROJECT='BBM_Pololu_6AA_Heater'
symbol('Battery6AA','BT',[poly([(-3,-3),(3,-3)]),poly([(-1.5,-1),(1.5,-1)]),poly([(-3,1),(3,1)]),poly([(-1.5,3),(1.5,3)]),stxt('+',-4,-4)], [('+','+',0,-6,270,'power_out',3),('-','-',0,6,90,'power_out',3)],'Six alkaline AA cells in series, 9 V nominal. Pack positive is fused.',False)
symbol('D36V50F5','U',[rect(-20,-12,20,13,'background'),stxt('D36V50F5',0,-6,1.7),stxt('Pololu #4091',0,-1,1.1),stxt('FIXED 5 V',0,4,1.2)], [('VIN','VIN',-25,-3,0,'power_in',5),('VOUT','VOUT',25,-3,180,'power_out',5),('GND','GND',0,18,90,'power_in',5),('EN','EN',-25,8,0,'input',5),('PG','PG',25,8,180,'open_collector',5),('VRP','VRP',25,12,180,'power_out',5)],'Use labelled pads of the assembled #4091, not pin numbers. EN internally pulled up; PG and VRP unused.')
symbol('Pololu3202','M',[circle(0,0,8),stxt('M',0,0,3)], [('1','A',-10,-6,0,'passive',2),('2','B',-10,6,0,'passive',2)],'Pololu #3202, 9.68:1 25D HP 12 V, no encoder. This BBM supplies raw 6AA voltage, not regulated 12 V.')
symbol('JP_V','JP',[circle(0,-2,.4),circle(0,2,.4)], [('1','',0,-4,270,'passive',2),('2','',0,4,90,'passive',2)],'Removable power jumper. OPEN by default; fit only for battery-powered Pico.',False)
symbol('NiCr_Heater','RH',[poly([(0,-10),(0,-7),(-2,-5),(2,-3),(-2,-1),(2,1),(-2,3),(2,5),(0,7),(0,10)])], [('1','HOT+',0,-10,270,'passive',0),('2','DRAIN',0,10,90,'passive',0)],'Actual nichrome element. Wire alloy/diameter/length and cold resistance of the purchased item are unverified. Measure before heating. For bring-up use one 10 ohm 10 W resistor instead.')
# Gate-source arrow points into the N-channel; show the intrinsic source-to-drain diode.
symbol('IRLZ44N','Q',[circle(0,0,5),poly([(-3,-3),(-3,3)]),poly([(-2,-3),(-2,-1.4)]),poly([(-2,-.7),(-2,.7)]),poly([(-2,1.4),(-2,3)]),poly([(-2,-2.2),(0,-2.2),(0,-10)]),poly([(-2,2.2),(0,2.2),(0,10)]),poly([(-2,0),(0,0),(0,2.2)]),poly([(-.4,-.8),(-2,0),(-.4,.8)]),poly([(-10,0),(-3,0)]),poly([(0,-2.2),(3,-2.2),(3,-.8)]),poly([(3,2.2),(0,2.2)]),poly([(3,2.2),(3,.8)]),poly([(2.2,.8),(3,-.8),(3.8,.8),(2.2,.8)]),poly([(2,-.8),(4,-.8)])], [('1','G',-15,0,0,'input',5),('2','D',0,-10,270,'passive',0),('3','S',0,10,90,'passive',0)],'IRLZ44NPBF TO-220: face marked side, leads downward, 1=G, 2=D/tab, 3=S. 5 V gate via HCT245; not a direct 3.3 V gate design.')

used={4:('GP2',115,134),5:('GP3',115,140),6:('GP4',115,214),7:('GP5',115,220),9:('GP6',115,162),10:('GP7',115,245),12:('GP9',115,260)}
pp=[];unused=[];gnds=[]
for n,name in allnames.items():
    if n in used:
        name,x,y=used[n];a=180;typ='output'
    elif n==39:x,y,a,typ=77,110,270,'power_in'
    elif n==36:x,y,a,typ=95,110,270,'power_out'
    elif name in ('GND','AGND'):
        x,y,a,typ=65+5*len(gnds),280,90,'power_in';gnds.append((x,y))
    else:
        x,y,a,typ=45,126+6*len(unused),0,('power_in' if n==40 else 'passive');unused.append((x,y))
    pp.append((str(n),name,x-80,y-200,a,typ,5))
symbol('Pico2W','U',[rect(-30,-85,30,75,'background'),stxt('Raspberry Pi',0,-78,1.7),stxt('Pico 2 W',0,-73,2),stxt('PC USB',0,-62,1.3),stxt('or JP1 + D1',0,-56,1.1),stxt('GPIO: 3.3 V',0,-48,1.2),stxt('GP8 = unused',0,30,1.15),stxt('GP9 = heater',0,38,1.15),stxt('Pin numbers:',0,55,1.05),stxt('physical header pins',0,61,1.05)],pp,'Actual Pico 2 W 40-header-pin numbering. VBUS is externally unconnected. USB power circuit is inside the module.')
bp=[('20','VCC',0,-18,270,'power_in',5),('10','GND',0,69,90,'power_in',5),
    ('1','DIR A->B',-20,-4,0,'input',5),('19','~OE',-20,10,0,'input',5),
    ('2','A1',-20,2,0,'input',5),('18','B1',20,2,180,'tri_state',5)]
for k in range(2,9):
    yy=20+6*(k-2)
    bp.extend([(str(k+1),f'A{k}',-20,yy,0,'input',5),
               (str(19-k),f'B{k}',20,yy,180,'tri_state',5)])
symbol('SN74HCT245N','U',[rect(-15,-13,15,64,'background'),stxt('SN74HCT245N',0,-9,1.3),stxt('DIP20 / 5 V',0,-4,1.1)],bp,'HCT TTL-compatible octal transceiver. DIR=5V fixes A to B, ~OE=GND enables outputs. A1=2 feeds B1=18; unused A inputs grounded, unused B outputs externally open. Pin electrical types model this hardwired A-to-B mode.')

note('BBM | Pololu #3202 x2 + DRV8874 x2 + NICHROME / MOSFET',15,12,2.25)
note('REV 4.1 | 6AA alkaline retained | NO SERVO | raw battery for motors, regulated 5 V for heater',15,18,1.25)

BT=part('Battery6AA','BT1',25,35,'6 x AA alkaline / nominal 9 V',refpos=(39,26),valpos=(45,45))
F=part('Fuse_H','F1',62,29,'3 A DC + holder',refpos=(62,23),valpos=(62,36))
S=part('SW_H','SW1',93,29,'MAIN / >=3 A DC',refpos=(93,23),valpos=(94,36))
wire(BT['+'],(25,29),F['1']);wire(F['2'],S['1']);wire(S['2'],(112,29),(112,57))
wire(BT['-'],(20,41),(20,290),(450,290));label('GND / STAR RETURN',25,290)
wire((112,40),(335,40));dot(112,40);label('VBAT_SW / about 9 V (NOT 5 V)',205,40)
part('PWR_FLAG','#FLG01',120,40);dot(120,40)
B=part('D36V50F5','U4',150,60,refpos=(150,43),hideval=True)
wire((112,57),B['VIN']);wire(B['VOUT'],(185,57),(185,85),(450,85));label('+5V_REG',260,85)
wire(B['GND'],(150,80),(20,80));dot(150,80);dot(20,80)
for p in ('EN','PG','VRP'):nc(B[p])
C=part('CP_V','C1',112,70,'100uF / 25V',refpos=(101,67),valpos=(100,72));wire((112,57),C['1']);wire(C['2'],(20,76));dot(112,57);dot(20,76)
C=part('CP_V','C2',195,70,'1000uF / 10V',refpos=(207,67),valpos=(207,72));wire(C['1'],(195,57),(185,57));dot(185,57);wire(C['2'],(195,80),(20,80));dot(20,80)
note('U4 EN: open = enabled. PG / VRP: no external wire.\nF1 is the existing 3 A fuse: simultaneous load can exceed it.\nDo not increase F1 just to prevent trips.',345,28,1.5)
note('12 V motors are under-driven by 6AA (~9 V).\nAlkaline voltage falls on startup/heating: all-load operation\nand rope-cutting performance are NOT verified.',345,53,1.5)

P=part('Pico2W','U1',80,200,refpos=(55,111),hideval=True)
for p in unused:nc(p)
for p in gnds:wire(p,(p[0],285));dot(p[0],285)
wire((65,285),(100,285));wire((85,285),(85,290));dot(85,285);dot(85,290)
# An explicit open power jumper preserves the existing USB-only BBM by default.
wire((77,85),(185,85));dot(185,85)
J=part('JP_V','JP1',77,92,'OPEN: USB / FIT: battery',refpos=(59,91),valpos=(51,99));wire((77,85),J['1'])
D=part('Schottky_V','D1',77,103,'1N5822',refpos=(64,103),valpos=(64,108));wire(J['2'],D['2']);wire(D['1'],P['39'])
wire((77,108),(84,108),(84,102));dot(77,108);label('VSYS',84,108);part('PWR_FLAG','#FLG02',84,102)
T=part('TP','TP3',95,104,'3V3',refpos=(105,103),valpos=(105,107));wire(T['1'],P['36'])
note('D1 band / cathode -> VSYS pin 39. Never use VBUS pin 40.\nJP1 OPEN keeps Pico PC-USB powered; GND stays common.',25,57,1.5)

drivers=[]
for i,cy in [(1,150),(2,230)]:
    U=part('DRV8874_Carrier',f'U{i+1}',220,cy,refpos=(220,cy-32),hideval=True);drivers.append(U)
    ep,dp=('4','5') if i==1 else ('6','7')
    wire(P[ep],U['EN']);wire(P[dp],U['PH']);label(f'M{i}_PWM',117,cy-16);label(f'M{i}_DIR',117,cy-10)
    if i==1:wire(U['VIN'],(220,40));dot(220,40)
    else:wire(U['VIN'],(335,198),(335,40));dot(335,40)
    gx=175 if i==1 else 178
    wire(U['PMODE'],(gx,cy+18),(gx,290));dot(gx,290)
    wire(U['GND'],(220,cy+39),(310+i*5,cy+39),(310+i*5,290));dot(310+i*5,290)
    for p in ('VREF','VM','IMODE','CS','FAULT'):nc(U[p])
    M=part('Pololu3202',f'M{i}',290,cy-10,'#3202 / 12V HP / no encoder',refpos=(300,cy-23),valpos=(289,cy+5))
    wire(U['OUT1'],M['1']);wire(U['OUT2'],M['2'])
    C=part('C_V',f'C{i+2}',265,cy-10,'100n',refpos=(258,cy-11),valpos=(273,cy-9));wire(C['1'],(265,cy-16));wire(C['2'],(265,cy-4));dot(265,cy-16);dot(265,cy-4)
    ry=cy-4;rx=135 if i==1 else 140
    R=part('R_V',f'R{i}',rx,ry,'10k',refpos=(rx-7,ry-2),valpos=(rx-7,ry+2));wire(R['1'],(rx,cy-16));dot(rx,cy-16);wire(R['2'],(rx,290));dot(rx,290)
    cx=270 if i==1 else 280; capy=110 if i==1 else 190
    C=part('CP_V',f'C{i+4}',cx,capy,'470uF / 25V',refpos=(cx+10,capy-2),valpos=(cx+12,capy+3))
    if i==1:wire(C['1'],(cx,40));dot(cx,40)
    else:wire(C['1'],(335,184));dot(335,184)
    wire(C['2'],(cx+20,capy+6),(cx+20,capy+10),(325,capy+10),(325,290));dot(325,290)
wire(P['9'],(155,162),drivers[0]['SLEEP']);wire((155,162),(155,242),drivers[1]['SLEEP']);dot(155,162)
R=part('R_V','R3',150,182,'100k',refpos=(143,180),valpos=(143,185));wire(R['1'],(150,162));dot(150,162);wire(R['2'],(150,290));dot(150,290)
label('DRV_SLEEP / GP6',116,162)
note('BOTH DRIVERS: PMODE -> GND. VREF -> external OPEN.\nKeep on-board 10k / 2k49 / 20k resistors fitted.\nSLEEP=3.3 V gives ~2.9 A chop threshold (not continuous).\nCarrier continuous current ~2.1 A; motor stall is not allowed.',187,277,1.5)

# LED remains GP7, distinct from the new heater GPIO GP9.
R=part('R_H','R4',122,245,'1k',refpos=(122,239),valpos=(122,251));wire(P['10'],R['1'])
D=part('LED_V','D2',126,261,'LED / GP7',refpos=(116,259),valpos=(116,264));wire(R['2'],D['2']);wire(D['1'],(126,290));dot(126,290)

# Full 20-pin HCT245, fixed A-to-B direction. DIP14 125 wiring is NOT valid here.
A=part('SN74HCT245N','U5',375,152,refpos=(375,135),hideval=True)
wire(A['20'],(375,85));dot(375,85);wire(A['10'],(375,290));dot(375,290)
wire(A['1'],(342,148),(342,125),(375,125));dot(375,125)
wire(A['19'],(350,162),(350,290));dot(350,290)
for k in range(2,9):
    yy=172+6*(k-2)
    wire(A[str(k+1)],(350,yy));dot(350,yy)
    nc(A[str(19-k)])
R=part('R_H','R5',305,275,'1k',refpos=(305,269),valpos=(305,281));wire(P['12'],(120,260),(120,275),R['1']);wire(R['2'],(330,275),(330,154),A['2']);label('HEAT_CMD / GP9',191,275)
R=part('R_V','R6',340,282,'100k',refpos=(333,280),valpos=(333,284));wire(R['1'],(340,275),(330,275));dot(330,275);wire(R['2'],(340,290));dot(340,290)
C=part('C_V','C7',395,110,'100n',refpos=(386,108),valpos=(387,113));wire(C['1'],(395,85));dot(395,85);wire(C['2'],(455,116),(455,290),(450,290));dot(450,290)
C=part('CP_V','C8',420,110,'10uF / 10V',refpos=(431,108),valpos=(431,113));wire(C['1'],(420,85));dot(420,85);wire(C['2'],(455,116));dot(420,116);dot(455,116)

R=part('R_H','R7',407,154,'1k',refpos=(407,148),valpos=(407,160));wire(A['18'],R['1']);wire(R['2'],(415,154),(415,260))
Q=part('IRLZ44N','Q1',435,260,'IRLZ44NPBF / G-D-S',refpos=(447,254),valpos=(434,284));wire((415,260),Q['1'])
R=part('R_V','R8',415,280,'330k G-S',refpos=(405,278),valpos=(405,283));wire(R['1'],(415,260));dot(415,260);wire(R['2'],(415,290));dot(415,290);wire(Q['3'],(435,290));dot(435,290)
S=part('SW_V','SW2',450,173,'HEAT ARM / >=5A DC',refpos=(434,167),valpos=(431,180));wire(S['1'],(450,85));dot(450,85);wire(S['2'],(450,205),(435,205))
H=part('NiCr_Heater','RH1',435,224,'NiCr: MEASURE cold R',refpos=(420,214),valpos=(431,239));wire(H['1'],(435,205));wire(H['2'],Q['2'])
label('HEAT_5V_ARMED',435,205)

for ref,x,y,value in [('TP1',290,40,'VBAT'),('TP2',290,85,'5V'),('TP4',415,248,'GATE'),('TP5',435,244,'DRAIN'),('TP6',445,290,'GND')]:
    T=part('TP',ref,x,y,value,refpos=(x+7,y-4),valpos=(x+7,y));
    if ref=='TP4':wire(T['1'],(415,260));dot(415,260)
    elif ref=='TP5':wire(T['1'],Q['2']);dot(435,244)
    else:dot(x,y)

note('HEATER: GP9 -> HCT245 -> 1k -> gate.\nDIR=5 V, OE=GND: A1 -> B1.\nSW2 OPEN before power/reset/rewiring.\nON/OFF <=1 Hz. No heater PWM.\nRH1: measure cold resistance first.\nBring-up load: 10ohm / 10W.\nR8: 330k (or 100k x3 in series).',379,222,1.3)
note('ONE SHEET / solid dot = connected / crossings without a dot = separate nets.\nHigh-current battery, motor and heater wires: short, heavier wire, OFF the breadboard.\nStar return at battery/U4 distribution; do not route heater current through Pico GND wiring.',15,308,1.5)
note('BBM Rev4 v2.0 controls GP9 heater. LED GP7 stays LED.\nNo servo, no encoder, no cell monitor or heater current sensor.\nThis is a connected BBM circuit, not a verified full-load power source.',238,308,1.5)

# Generate geometry. Crossing wires join ONLY at explicitly split endpoints or dots.
ends={p for a,b in wires for p in (a,b)} | dots
for c in component_info:ends.update(c['pins'].values())
segs=set()
for a,b in wires:
    ps=[p for p in ends if (a[0]==b[0]==p[0] and min(a[1],b[1])<=p[1]<=max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<=p[0]<=max(a[0],b[0]))]
    ps=sorted(set(ps),key=lambda p:(p[0],p[1]))
    for aa,bb in zip(ps,ps[1:]):segs.add((aa,bb))
wtext='\n'.join(f'(wire (pts (xy {xy(a)}) (xy {xy(b)})) (stroke (width 0) (type default)) (uuid {q(uid())}))' for a,b in sorted(segs))
dtext='\n'.join(f'(junction (at {xy(p)}) (diameter 0) (color 0 0 0 0) (uuid {q(uid())}))' for p in sorted(dots))
cached='\n'.join(t.replace('(symbol '+q(n),'(symbol '+q('BBM:'+n),1) for n,(t,_,_) in LIB.items())
sch=f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0")
 (uuid {q(ROOT)}) (paper "A2")
 (title_block (title "BBM - 6AA / Pololu 3202 x2 / MOSFET nichrome heater")
   (date "2026-12-03") (rev "4.1") (company "CanSat BBM - assembled modules, one sheet")
   (comment 1 "No servo. Raw battery -> motor drivers; D36V50F5 -> 5 V heater. All returns common.")
   (comment 2 "Heater cold resistance and simultaneous-load power capability require measurement."))
 (lib_symbols {cached}) {dtext} {wtext} {''.join(items)} {''.join(parts)} (embedded_fonts no))'''
(OUT/f'{PROJECT}.kicad_sch').write_text(sch)
(OUT/'BBM.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+'\n'.join(t for t,_,_ in LIB.values())+'\n)')
(OUT/'sym-lib-table').write_text('(sym_lib_table (lib (name "BBM")(type "KiCad")(uri "${KIPRJMOD}/BBM.kicad_sym")(options "")(descr "Self-contained BBM modules and parts")))\n')
(OUT/f'{PROJECT}.kicad_pro').write_text(json.dumps({'meta':{'filename':f'{PROJECT}.kicad_pro','version':1},'text_variables':{}},indent=2))
(OUT/'component_pins.json').write_text(json.dumps(component_info,ensure_ascii=False,indent=2))
with (OUT/'BOM.csv').open('w',newline='',encoding='utf-8-sig') as o:
    w=csv.writer(o);w.writerow(['Reference','Value','Symbol','Notes'])
    for c in component_info:
        if not c['ref'].startswith('#'):w.writerow([c['ref'],c['value'],c['symbol'],c['description']])
print(json.dumps({'parts':len(component_info),'segments':len(segs),'junctions':len(dots)},indent=2))
