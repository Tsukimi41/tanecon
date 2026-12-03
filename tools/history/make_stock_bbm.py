from pathlib import Path
base=Path('/workspace/scratch/41715fd39751/build_bbm_kicad.py').read_text()
prefix=base.split("note('BBM |",1)[0]
prefix=prefix.replace("BBM_KiCad_Integrated'","BBM_Stock_Only'").replace('BBM_Integrated','BBM_Stock_Only')
exec(prefix)
# Retain only the symbols actually used. All modules are prebuilt carrier boards.
LIB={k:v for k,v in LIB.items() if k in ['R_H','R_V','C_V','CP_V','FM90','DRV8874_Carrier','PWR_FLAG']}
symbol('Battery3AA','BT',[poly([(-3,-3),(3,-3)]),poly([(-1.5,-1),(1.5,-1)]),poly([(-3,1),(3,1)]),poly([(-1.5,3),(1.5,3)]),stxt('+',-4,-4)], [('+','+',0,-6,270,'power_out',3),('-','-',0,6,90,'power_out',3)],'Three 1.5 V alkaline AA cells in SERIES. Nominal 4.5 V, unregulated.',False)
symbol('LED_H','D',[poly([(-2,-2),(-2,2),(2,0),(-2,-2)]),poly([(2,-2),(2,2)]),poly([(0,-3),(2,-5),(1,-5)]),poly([(2,-3),(4,-5),(3,-5)])],[('2','A',-4,0,0,'passive',2),('1','K',4,0,180,'passive',2)],'Indicator only. No heater current is tested.',False)
symbol('FS90_SERVO','A',[rect(-5,-15,25,14,'background'),stxt('FS90R / FS90',10,-10,1.5),stxt('ONE servo',10,10,1.1)],[('3','SIGNAL',-10,-6,0,'input',5),('2','RED +VBAT',-10,0,0,'power_in',5),('1','BROWN GND',-10,6,0,'power_in',5)],'FS90R preferred: documented 3.3 V signal compatibility. FS90 uses same wiring but check signal acceptance.')
used={4:('GP2',100,84),5:('GP3',100,90),6:('GP4',100,154),7:('GP5',100,160),9:('GP6',100,112),10:('GP7',100,198),11:('GP8',100,140)}
pp=[];unused=[];gnds=[]
for n,name in allnames.items():
    if n in used:
        name,x,y=used[n];a=180;typ='output'
    elif name in ('GND','AGND'):
        x,y=45+5*len(gnds),205;a=90;typ='power_in';gnds.append((x,y))
    else:
        x,y=30,80+5*len(unused);a=0;typ='power_out' if n==36 else ('power_in' if n in (39,40) else 'passive');unused.append((x,y))
    pp.append((str(n),name,x-65,y-135,a,typ,5))
symbol('Pico2W','U',[rect(-30,-70,30,65,'background'),stxt('Raspberry Pi',0,-64,1.6),stxt('Pico 2 W',0,-59,2),stxt('USB power from PC',0,-49,1.2),stxt('GPIO = 3.3 V',0,-42,1.2),stxt('VSYS / VBUS:',0,29,1.1),stxt('no external wire',0,35,1.1),stxt('Pin numbers are',0,46,1.05),stxt('physical header pins',0,52,1.05)],pp,'USB-powered Pico 2 W. Prebuilt module contains its internal USB power circuit. Do not connect battery to VBUS or VSYS.')

note('BBM | STOCK PARTS ONLY | NO DC-DC CONVERTER',13,11,2.5)
note('3 x alkaline AA -> actuators / PC USB -> Pico 2 W / common GND / one sheet',13,16,1.3)
BT=part('Battery3AA','BT1',18,33,'3 x AA alkaline in SERIES',refpos=(28,29),valpos=(30,43))
wire(BT['+'],(18,25),(50,25),(50,58),(310,58));label('VBAT_3AA_UNREG',110,58)
wire(BT['-'],(18,215),(310,215));label('GND',22,215)
note('4.5 V nominal; NOT a regulated 5 V rail.\nUse THREE cells only. Do not add cells.\nUnplug battery to disconnect actuator power.',55,28,1.25)
note('UNDERVOLTAGE EXPERIMENT - OPERATION NOT GUARANTEED\nDRV8874 requires >= 4.5 V at its supply. FM90 / servo: specified 4.8-6 V.\nFresh cells may permit brief unloaded motion; starting together can cause\nvoltage sag, driver shutdown, servo jitter or no motion. Not a 20 min test.',150,29,1.15)
P=part('Pico2W','U1',65,135,refpos=(46,61),hideval=True)
for z in unused:nc(z)
for z in gnds:wire(z,(z[0],210));dot(z[0],210)
wire((45,210),(80,210));wire((65,210),(65,215));dot(65,210);dot(65,215)
for i,cy in [(1,100),(2,170)]:
    U=part('DRV8874_Carrier',f'U{i+1}',185,cy,refpos=(181,cy-31),hideval=True)
    pinp,pind=('4','5') if i==1 else ('6','7')
    wire(P[pinp],U['EN']);wire(P[pind],U['PH']);label(f'M{i}_PWM',102,cy-16);label(f'M{i}_DIR',102,cy-10)
    if i==1:wire(U['VIN'],(185,58));dot(185,58)
    else:wire(U['VIN'],(225,138),(225,58));dot(225,58)
    gx=230 if i==1 else 235
    wire(U['GND'],(gx,cy+35),(gx,215));dot(gx,215)
    mx=143 if i==1 else 146
    wire(U['PMODE'],(mx,cy+18),(mx,215));dot(mx,215)
    rx=132 if i==1 else 129
    R=part('R_H',f'R{i}',rx,cy+24,'4k7',refpos=(rx,cy+19),valpos=(rx,cy+29));wire(R['2'],U['VREF']);wire(R['1'],(rx-4,215));dot(rx-4,215)
    for n in ('VM','IMODE','CS','FAULT'):nc(U[n])
    M=part('FM90',f'M{i}',280,cy-10,'FM90 (2 wires)',refpos=(281,cy-24),valpos=(280,cy+4))
    wire(U['OUT1'],M['1']);wire(U['OUT2'],M['2'])
    C=part('C_V',f'C{i}',245,cy-10,'100n (optional)',refpos=(241,cy-10),valpos=(257,cy-10));wire(C['1'],(245,cy-16));wire(C['2'],(245,cy-4));dot(245,cy-16);dot(245,cy-4)
    if i==1:U2=U
    else:U3=U
wire(P['9'],(118,112),U2['SLEEP']);wire((118,112),(118,182),U3['SLEEP']);dot(118,112);label('DRV_ENABLE',102,112)
R=part('R_V','R3',112,121,'100k',refpos=(106,118),valpos=(106,125));wire(R['1'],(112,112));dot(112,112);wire(R['2'],(112,215));dot(112,215)
C=part('CP_V','C3',260,107,'100uF / >=10V',refpos=(250,105),valpos=(244,111));wire(C['1'],(260,58));dot(260,58);wire(C['2'],(260,215));dot(260,215)
C=part('CP_V','C4',250,183,'100uF / >=10V',refpos=(264,181),valpos=(267,187));wire(C['1'],(250,145),(225,145),(225,138));dot(225,138);wire(C['2'],(250,215));dot(250,215)
A=part('FS90_SERVO','A1',280,130,refpos=(281,111),hideval=True)
R=part('R_H','R4',240,140,'1k',refpos=(240,134),valpos=(240,145));wire(P['11'],R['1']);label('SERVO_PULSE',104,140);wire(R['2'],(255,140),(255,124),A['3'])
wire(A['2'],(265,130),(265,58));dot(265,58);wire(A['1'],(267,136),(267,148),(305,148),(305,215));dot(305,215)
C=part('CP_V','C5',310,155,'100-470uF / >=10V',refpos=(310,146),valpos=(306,168));wire(C['1'],(310,58));dot(310,58);wire(C['2'],(310,215));dot(310,215)
R=part('R_H','R5',260,207,'1k',refpos=(260,201),valpos=(260,211));wire(P['10'],(105,198),(105,207),R['1']);label('RELEASE_LED_CMD',151,207)
D=part('LED_H','D1',280,207,'LED',refpos=(280,198),valpos=(284,211));wire(R['2'],D['2']);wire(D['1'],(290,207),(290,215));dot(290,215)
note('LED = command indicator only. No nichrome / no heater power test.',15,221,1.15)
note('PMODE tied to GND. GPIO LOW at boot: PWM=0, ENABLE=0, LED=0.\nR1/R2: ~0.94 A motor current limit with SLEEP=3.3 V (Pololu #4035 only).\nNo motor/servo power from Pico 3V3 or VBUS. Keep all returns common.',150,221,1.0)
note('FS90R: 50 Hz; ~1500 us stop. FS90: 1500 us centre.\nUse loose/unloaded actuators. Stop if servo buzzes or jitters.\nC1-C5 optional if unavailable; correct electrolytic polarity.\n1SS106 / BAT54CT are not used in the power path.',55,45,1.0)

# Reuse the tested native KiCad writer.
footer=base.split('# Split only at intentional nodes, pin ends, and wire endpoints;',1)[1]
footer='# Split only at intentional nodes, pin ends, and wire endpoints;'+footer
footer=footer.replace('BBM_Integrated','BBM_Stock_Only').replace('(paper "A2")','(paper "User" 420 330)').replace('BBM - Pico 2 W / FM90 / Servo / Dummy','BBM STOCK ONLY - 3AA / USB / NO DC-DC').replace('(rev "1.0")','(rev "2.0-stock")').replace('Dot = connected. Crossing without a dot = not connected. No real heater.','3AA low-voltage experiment / no real heater')
exec(footer)
