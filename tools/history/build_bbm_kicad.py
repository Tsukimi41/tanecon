from pathlib import Path
import uuid, json, csv, math

OUT=Path('/workspace/scratch/41715fd39751/BBM_KiCad_Integrated')
OUT.mkdir(exist_ok=True)
G=1.27
ROOT=str(uuid.uuid4())
def uid(): return str(uuid.uuid4())
def q(s): return json.dumps(str(s),ensure_ascii=False)
def f(v): return f'{v:.5f}'.rstrip('0').rstrip('.') if v else '0'
def xy(p): return f'{f(p[0]*G)} {f(p[1]*G)}'
def eff(size=1.27,justify=''):
    return f'(effects (font (size {size} {size})) {justify})'
def poly(points,width=.254):
    return '(polyline (pts '+' '.join(f'(xy {xy((x,-y))})' for x,y in points)+f') (stroke (width {width}) (type default)) (fill (type none)))'
def rect(x1,y1,x2,y2,fill='none'):
    return f'(rectangle (start {xy((x1,-y1))}) (end {xy((x2,-y2))}) (stroke (width 0.254) (type default)) (fill (type {fill})))'
def circle(x,y,r):
    return f'(circle (center {xy((x,-y))}) (radius {f(r*G)}) (stroke (width 0.254) (type default)) (fill (type none)))'
def stxt(s,x,y,size=1.27): return f'(text {q(s)} (at {xy((x,-y))} 0) {eff(size)})'

LIB={}; parts=[]; wires=[]; dots=set(); items=[]; component_info=[]
def symbol(name,ref,graphics,pins,desc='',show_names=True):
    # pin tuple: number, name, x, y in drawing coordinates, inward angle, type, length
    pintext=''
    for num,pname,x,y,angle,typ,L in pins:
        pintext+=f'(pin {typ} line (at {xy((x,-y))} {angle}) (length {f(L*G)}) (name {q(pname)} {eff(1.15)}) (number {q(num)} {eff(1.0)}))\n'
    text=f'''(symbol {q(name)} (pin_names (offset 1.016){' (hide yes)' if not show_names else ''})
      (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" {q(ref)} (at 0 5.08 0) {eff()})
      (property "Value" {q(name)} (at 0 2.54 0) {eff()})
      (property "Footprint" "" (at 0 0 0) {eff()} (hide yes))
      (property "Datasheet" "" (at 0 0 0) {eff()} (hide yes))
      (property "Description" {q(desc)} (at 0 0 0) {eff()} (hide yes))
      (symbol {q(name+'_0_1')} {''.join(graphics)})
      (symbol {q(name+'_1_1')} {pintext}) (embedded_fonts no))'''
    # hidden belongs inside effects, not property
    text=text.replace(f'{eff()} (hide yes)',eff()[:-1]+' (hide yes))')
    LIB[name]=(text,pins,desc)

symbol('R_H','R',[rect(-2,-.8,2,.8)], [('1','',-4,0,0,'passive',2),('2','',4,0,180,'passive',2)],'Resistor, horizontal',False)
symbol('R_V','R',[rect(-.8,-2,.8,2)], [('1','',0,-4,270,'passive',2),('2','',0,4,90,'passive',2)],'Resistor, vertical',False)
symbol('C_V','C',[poly([(-2,-.8),(2,-.8)]),poly([(-2,.8),(2,.8)])], [('1','',0,-6,270,'passive',5.2),('2','',0,6,90,'passive',5.2)],'Ceramic nonpolar capacitor',False)
symbol('CP_V','C',[poly([(-2,-.8),(2,-.8)]),poly([(-2,.8),(2,.8)]),stxt('+',-3,-1.5)], [('1','+',0,-6,270,'passive',5.2),('2','-',0,6,90,'passive',5.2)],'Polarized capacitor: top positive',False)
symbol('Fuse_H','F',[rect(-2,-.9,2,.9),poly([(-4,0),(4,0)])], [('1','',-4,0,0,'passive',2),('2','',4,0,180,'passive',2)],'Inline DC fuse',False)
symbol('SW_H','SW',[circle(-2,0,.35),circle(2,0,.35),poly([(-2,0),(1,-2)])], [('1','',-4,0,0,'passive',2),('2','',4,0,180,'passive',2)],'SPST normally open',False)
symbol('SW_V','SW',[circle(0,-2,.35),circle(0,2,.35),poly([(0,-2),(2,1)])], [('1','',0,-4,270,'passive',2),('2','',0,4,90,'passive',2)],'SPST normally open',False)
symbol('Button_V','SW',[circle(0,-2,.35),circle(0,2,.35),poly([(2,-2),(2,2)]),poly([(2.5,0),(4,0)])], [('1','',0,-4,270,'passive',2),('2','',0,4,90,'passive',2)],'Momentary normally open button',False)
symbol('Battery6AA','BT',[poly([(-3,-3),(3,-3)]),poly([(-1.5,-1),(1.5,-1)]),poly([(-3,1),(3,1)]),poly([(-1.5,3),(1.5,3)]),stxt('+',-4,-4)], [('+','+',0,-6,270,'power_out',3),('-','-',0,6,90,'power_out',3)],'Six AA cells in series, alkaline preferred',False)
symbol('Schottky_V','D',[poly([(-2,-2),(2,-2),(0,2),(-2,-2)]),poly([(-2.5,1),(-2.5,2),(2.5,2),(2.5,3)])], [('2','A',0,-4,270,'passive',2),('1','K',0,4,90,'passive',2)],'Schottky diode: A top, K bottom',False)
symbol('LED_V','D',[poly([(-2,-2),(2,-2),(0,2),(-2,-2)]),poly([(-2.3,2),(2.3,2)]),poly([(2,-2),(4,-4),(3,-4)]),poly([(3,0),(5,-2),(4,-2)])], [('2','A',0,-4,270,'passive',2),('1','K',0,4,90,'passive',2)],'Red indicator LED: A top, K bottom',False)
symbol('TP','TP',[circle(0,-1.2,1),poly([(0,0),(0,-.2)])], [('1','',0,0,90,'passive',0)],'Measurement testpoint',False)
symbol('PWR_FLAG','#FLG',[poly([(0,0),(0,-1),(-1,-2),(1,-2),(0,-1)])], [('1','',0,0,90,'power_out',0)],'ERC power-source flag',False)
symbol('IRLZ44N','Q',[circle(0,0,5),poly([(-3,-3),(-3,3)]),poly([(-2,-3),(-2,3)]),poly([(-2,-3),(0,-3),(0,-10)]),poly([(-2,3),(0,3),(0,10)]),poly([(-2,0),(0,0),(0,3)]),poly([(-.5,1),(-2,0),(-.5,-1)]),poly([(-10,0),(-3,0)])], [('1','G',-15,0,0,'input',5),('2','D',0,-10,270,'passive',0),('3','S',0,10,90,'passive',0)],'Infineon IRLZ44N TO-220: 1 G, 2 D/tab, 3 S')
symbol('FM90','M',[circle(0,0,8),stxt('M',0,0,3),poly([(-6,-6),(-8,-6)]),poly([(-6,6),(-8,6)])], [('1','RED',-10,-6,0,'passive',2),('2','BLACK',-10,6,0,'passive',2)],'FEETECH FM90 two-wire brushed DC gearmotor')
symbol('FS90_SERVO','A',[rect(-5,-15,25,14,'background'),stxt('FS90R / FS90',10,-9,1.5),stxt('3-wire servo',10,10,1.15)], [('3','SIGNAL',-10,-6,0,'input',5),('2','RED +5V',-10,0,0,'power_in',5),('1','BROWN GND',-10,6,0,'power_in',5)],'One servo connector: FS90R continuous or FS90 positional; not both')
symbol('D36V50F5','U',[rect(-20,-12,20,13,'background'),stxt('D36V50F5',0,-5,1.8),stxt('Pololu #4091',0,1,1.2),stxt('5.5-50V -> 5V',0,11,1.15)], [('VIN','VIN',-25,-3,0,'power_in',5),('VOUT','VOUT',25,-3,180,'power_out',5),('GND','GND',0,18,90,'power_in',5),('EN','EN',-25,7,0,'input',5),('PG','PG',25,7,180,'open_collector',5),('VRP','VRP',25,12,180,'power_out',5)],'Prebuilt Pololu D36V50F5 regulator, use labelled pads; EN internally pulled up')
drv_pins=[('VIN','VIN',0,-32,270,'power_in',5),('GND','GND',0,35,90,'power_in',5),('EN','EN/IN1 PWM',-30,-16,0,'input',5),('PH','PH/IN2 DIR',-30,-10,0,'input',5),('SLEEP','SLEEP',-30,12,0,'input',5),('PMODE','PMODE',-30,18,0,'input',5),('VREF','VREF',-30,24,0,'passive',5),('OUT1','OUT1',30,-16,180,'power_out',5),('OUT2','OUT2',30,-4,180,'power_out',5),('FAULT','nFAULT',30,12,180,'open_collector',5),('CS','CS',30,24,180,'output',5),('VM','VM',30,-26,180,'power_out',5),('IMODE','IMODE',30,20,180,'passive',5)]
symbol('DRV8874_Carrier','U',[rect(-25,-27,25,30,'background'),stxt('DRV8874',0,-22,1.8),stxt('Pololu #4035 module',0,-18,1.1),stxt('factory: 10k SLEEP-VREF',0,6,.95),stxt('2k49 CS-GND / IMODE 20k',0,10,.9)],drv_pins,'Pololu carrier, not bare TI IC. Pin numbers are carrier pad names.')

# Pico: all forty physical header pins. Used signals are grouped functionally.
pico_used={4:('GP2',115,100,'output'),5:('GP3',115,106,'output'),6:('GP4',115,180,'output'),7:('GP5',115,186,'output'),9:('GP6',115,122,'output'),10:('GP7',115,240,'output'),11:('GP8',115,160,'output'),12:('GP9',115,152,'input'),14:('GP10',115,232,'input'),15:('GP11',115,260,'input'),30:('RUN',45,270,'input')}
allnames={1:'GP0',2:'GP1',3:'GND',4:'GP2',5:'GP3',6:'GP4',7:'GP5',8:'GND',9:'GP6',10:'GP7',11:'GP8',12:'GP9',13:'GND',14:'GP10',15:'GP11',16:'GP12',17:'GP13',18:'GND',19:'GP14',20:'GP15',21:'GP16',22:'GP17',23:'GND',24:'GP18',25:'GP19',26:'GP20',27:'GP21',28:'GND',29:'GP22',30:'RUN',31:'GP26/ADC0',32:'GP27/ADC1',33:'AGND',34:'GP28/ADC2',35:'ADC_VREF',36:'3V3_OUT',37:'3V3_EN',38:'GND',39:'VSYS',40:'VBUS'}
pp=[]; unused=[]; gnds=[]
for num,name in allnames.items():
    if num in pico_used:
        name,x,y,typ=pico_used[num];a=180 if x==115 else 0
    elif num==39: x,y,a,typ=77,77,270,'power_in'
    elif num==36: x,y,a,typ=95,77,270,'power_out'
    elif name in ('GND','AGND'):
        x,y,a,typ=65+5*len(gnds),285,90,'power_in';gnds.append((x,y))
    else:
        x,y,a,typ=45,94+6*len(unused),0,'passive';unused.append((x,y))
    pp.append((str(num),name,x-80,y-181,a,typ,5))
symbol('Pico2W','U',[rect(-30,-99,30,99,'background'),stxt('Raspberry Pi',0,-92,1.8),stxt('Pico 2 W',0,-87,2.2),stxt('USB is onboard',0,40,1.2),stxt('GPIO = 3.3V only',0,47,1.2),stxt('Physical header pin numbers',0,55,1.0),stxt('No external 5V at VBUS',0,62,1.0)],pp,'Pico 2 W module: actual 40-pin numbering, logical drawing layout')

bp=[('14','VCC +5V',0,-32,270,'power_in',5),('7','GND',0,53,90,'power_in',5),('1','1OE',-18,-20,0,'input',3),('2','1A SERVO',-18,-7,0,'input',3),('3','1Y',18,-7,180,'tri_state',3),('4','2OE',-18,10,0,'input',3),('5','2A HEAT',-18,15,0,'input',3),('6','2Y',18,15,180,'tri_state',3),('10','3OE',-18,25,0,'input',3),('9','3A',-18,31,0,'input',3),('8','3Y NC',18,31,180,'tri_state',3),('13','4OE',-18,37,0,'input',3),('12','4A',-18,43,0,'input',3),('11','4Y NC',18,43,180,'tri_state',3)]
symbol('SN74AHCT125N','U',[rect(-15,-27,15,48,'background'),stxt('SN74AHCT125N',0,-22,1.4),stxt('DIP-14',0,-17,1.1),stxt('3.3V -> 5V',0,-12,1.0)],bp,'Full DIP-14 pinout, AHCT TTL-compatible inputs, two unused channels disabled')

def part(name,ref,x,y,value=None,refpos=None,valpos=None,hideval=False):
    txt,pins,desc=LIB[name]; value=value or name
    ids={str(p[0]):uid() for p in pins};u=uid()
    refpos=refpos or (x,y-7); valpos=valpos or (x,y+7)
    small=ref.startswith('#')
    def prop(k,v,pos,hide=False):
        return f'(property {q(k)} {q(v)} (at {xy(pos)} 0) (effects (font (size 1.27 1.27))'+(' (hide yes)' if hide else '')+'))'
    inst=f'''(symbol (lib_id "BBM:{name}") (at {xy((x,y))} 0) (unit 1)
       (exclude_from_sim no) (in_bom {'no' if small else 'yes'}) (on_board {'no' if small else 'yes'}) (dnp no) (uuid {q(u)})
       {prop('Reference',ref,refpos,small)} {prop('Value',value,valpos,hideval or small)}
       {prop('Footprint','',(x,y),True)} {prop('Datasheet','',(x,y),True)}
       {''.join(f'(pin {q(n)} (uuid {q(z)}))' for n,z in ids.items())}
       (instances (project "BBM_Integrated" (path "/{ROOT}" (reference {q(ref)}) (unit 1)))))'''
    parts.append(inst)
    P={str(p[0]):(x+p[2],y+p[3]) for p in pins}
    component_info.append(dict(ref=ref,value=value,symbol=name,pins=P,description=desc))
    return P
def wire(*points):
    for a,b in zip(points,points[1:]):
        if a==b:continue
        assert a[0]==b[0] or a[1]==b[1],(a,b)
        wires.append((a,b))
def dot(x,y): dots.add((x,y))
def label(s,x,y): items.append(f'(label {q(s)} (at {xy((x,y))} 0) {eff(1.27,"(justify left bottom)")} (uuid {q(uid())}))')
def note(s,x,y,size=1.27):items.append(f'(text {q(s)} (at {xy((x,y))} 0) {eff(size,"(justify left top)")} (uuid {q(uid())}))')
def nc(p):items.append(f'(no_connect (at {xy(p)}) (uuid {q(uid())}))')

note('BBM | Pico 2 W + DRV8874 x2 + FM90 x2 + FS90R/FS90 + dummy heater',18,12,2.7)
note('ONE SHEET / WIRED POWER AND SIGNALS / 6xAA alkaline -> regulated 5V',18,17,1.45)
BT=part('Battery6AA','BT1',25,35,'6xAA alkaline / 9V nominal',refpos=(32,27),valpos=(47,41))
F=part('Fuse_H','F1',65,29,'3A DC fuse',refpos=(65,22),valpos=(65,35))
S=part('SW_H','SW1',95,29,'MAIN POWER',refpos=(95,22),valpos=(95,35))
BU=part('D36V50F5','U2',150,32,refpos=(150,18),hideval=True)
nc(BU['EN']);nc(BU['PG']);nc(BU['VRP'])
wire(BT['+'],(25,22),(55,22),(55,29),F['1']);wire(F['2'],S['1']);wire(S['2'],BU['VIN'])
wire(BT['-'],(25,50),(20,50),(20,300));wire(BU['GND'],(150,55),(20,55));dot(20,55)
wire(BU['VOUT'],(185,29),(185,60));wire((77,60),(450,60));dot(185,60)
wire((20,300),(410,300));dot(20,300)
label('GND',25,300);label('+5V',190,60);label('VBAT_SW',105,29)
part('PWR_FLAG','#FLG01',115,29);dot(115,29)
C=part('CP_V','C1',115,41,'100uF / 16V',refpos=(122,39),valpos=(126,44));wire(C['1'],(115,29));wire(C['2'],(115,55));dot(115,55)
C=part('CP_V','C2',190,47,'1000uF / 10V',refpos=(201,44),valpos=(204,50));wire(C['1'],(190,29),(185,29));dot(185,29);wire(C['2'],(190,57),(20,57));dot(20,57)
note('Six cells recommended. Keep U2 input >= 5.5V under load.\nNo raw battery voltage to Pico, FM90 or servo.',220,25,1.35)
P=part('Pico2W','U1',80,181,refpos=(52,78),hideval=True)
for z in unused:nc(z)
for z in gnds:wire(z,(z[0],290));dot(z[0],290)
wire((65,290),(100,290));wire((85,290),(85,300));dot(85,290);dot(85,300)
D=part('Schottky_V','D1',77,66,'SS34',refpos=(69,65),valpos=(69,70));wire((77,60),D['2']);dot(77,60);wire(D['1'],P['39']);label('VSYS',77,74)
part('PWR_FLAG','#FLG02',77,74);dot(77,74)
wire(P['36'],(95,70),(308,70));label('+3V3',100,70)
note('USB may stay connected: D1 blocks 5V-rail backfeed.\nUSB powers Pico only; battery/U2 powers actuators.',220,42,1.3)

for idx,cy,eng,phg,gndx,refx,cx,rfx in [(1,116,'4','5',320,163,265,300),(2,196,'6','7',330,165,270,308)]:
    U=part('DRV8874_Carrier',f'U{idx+2}',205,cy,refpos=(182,cy-31),hideval=True)
    wire(P[eng],U['EN']);wire(P[phg],U['PH']);label(f'M{idx}_PWM',120,cy-16);label(f'M{idx}_DIR',120,cy-10)
    if idx==1:wire(U['VIN'],(205,60));dot(205,60)
    else:wire(U['VIN'],(205,160),(325,160),(325,60));dot(325,60)
    wire(U['GND'],(205,cy+39),(gndx,cy+39),(gndx,300));dot(gndx,300)
    gx=170 if idx==1 else 173
    wire(U['PMODE'],(gx,cy+18),(gx,300));dot(gx,300)
    R=part('R_H',f'R{idx}',refx,cy+24,'4k7',refpos=(refx-2,cy+18),valpos=(refx,cy+29))
    wire(R['2'],U['VREF']);wire(R['1'],(R['1'][0],300));dot(R['1'][0],300)
    nc(U['VM']);nc(U['IMODE'])
    T=part('TP',f'TP{idx+2}',248,cy+24,'CS ~1.1V/A',refpos=(251,cy+25),valpos=(257,cy+29));wire(U['CS'],T['1'])
    M=part('FM90',f'M{idx}',285,cy-10,'FM90 2-wire',refpos=(285,cy-23),valpos=(285,cy+4))
    wire(U['OUT1'],M['1']);wire(U['OUT2'],M['2'])
    C=part('C_V',f'C{idx+2}',255,cy-10,'100n',refpos=(250,cy-10),valpos=(261,cy-10));wire(C['1'],(255,cy-16));wire(C['2'],(255,cy-4));dot(255,cy-16);dot(255,cy-4)
    C=part('CP_V',f'C{idx+4}',cx,cy+22,'470uF / 10V',refpos=(cx+9,cy+20),valpos=(cx+13,cy+25));wire(C['1'],(cx,60));dot(cx,60);wire(C['2'],(cx,300));dot(cx,300)
    fy=152 if idx==1 else 232;pin='12' if idx==1 else '14'
    wire(U['FAULT'],(315,cy+12),(315,fy),P[pin]);label(f'nFAULT_{idx}',120,fy)
    R=part('R_V',f'R{idx+2}',rfx,fy-7,'10k',refpos=(rfx+5,fy-9),valpos=(rfx+5,fy-5));wire(R['1'],(rfx,70));dot(rfx,70);wire(R['2'],(rfx,fy));dot(rfx,fy)
    erx=142 if idx==1 else 136;ery=114 if idx==1 else 194
    R=part('R_V',f'R{idx+4}',erx,ery,'10k',refpos=(erx-6,ery),valpos=(erx-6,ery+4));wire(R['1'],(erx,cy-16));dot(erx,cy-16);wire(R['2'],(erx,300));dot(erx,300)
    if idx==1:L=U
    else:RDRV=U
wire(P['9'],(155,122),(155,208),RDRV['SLEEP']);wire((155,128),L['SLEEP']);dot(155,128)
label('MOTOR_ENABLE',120,122)
R=part('R_V','R7',150,145,'100k',refpos=(144,141),valpos=(144,147));wire(R['1'],(150,122));dot(150,122);wire(R['2'],(150,300));dot(150,300)
note('PMODE = GND before SLEEP rises.\nEN/IN1 = PWM; PH/IN2 = direction.\nR1/R2 + SLEEP=3.3V: limit ~0.94A/driver.\nIMODE: fitted 20k pull-down; VM: NC.\nDo not short motor terminals to GND.',180,244,1.2)
note('C3/C4: nonpolar 100n directly across motor leads.\nC5/C6: local bulk capacitors at driver VIN/GND.\nCS testpoints are for a high-impedance meter;\nno extra CS resistor and no direct Pico ADC wire.',235,272,1.1)

B=part('SN74AHCT125N','U5',350,175,refpos=(337,144),hideval=True)
wire(B['14'],(350,60));dot(350,60);wire(B['7'],(350,300));dot(350,300)
wire(B['1'],(328,155),(328,300));wire(B['4'],(328,185));dot(328,185);dot(328,300)
wire(B['10'],(326,200),(326,144),(350,144),B['14']);wire(B['13'],(326,212),(326,200));dot(326,200)
wire(B['9'],(328,206));dot(328,206);wire(B['12'],(328,218));dot(328,218)
nc(B['8']);nc(B['11'])
wire(P['11'],(130,160),(130,168),B['2']);label('SERVO_CMD_3V3',132,168)
wire(P['10'],(135,240),(135,245),(310,245),(310,190),B['5']);label('HEAT_CMD_3V3',140,245)
for rr,x,y,nety in [('R8',145,175,168),('R9',140,270,245)]:
    R=part('R_V',rr,x,y,'100k',refpos=(x-7,y-2),valpos=(x-7,y+2));wire(R['1'],(x,nety));dot(x,nety);wire(R['2'],(x,300));dot(x,300)
C=part('C_V','C7',375,150,'100n',refpos=(369,148),valpos=(381,151));wire(C['1'],(375,60));dot(375,60);wire(C['2'],(370,156),(370,300));dot(370,300)
C=part('CP_V','C8',385,150,'10uF / 10V',refpos=(391,147),valpos=(395,152));wire(C['1'],(385,60));dot(385,60);wire(C['2'],(370,156));dot(370,156)
R=part('R_H','R10',380,168,'1k',refpos=(380,163),valpos=(380,173));wire(B['3'],R['1'])
A=part('FS90_SERVO','A1',420,174,refpos=(425,155),hideval=True);wire(R['2'],A['3']);wire(A['2'],(405,174),(405,60));dot(405,60);wire(A['1'],(400,180),(400,300));dot(400,300)
C=part('CP_V','C9',420,205,'470uF / 10V',refpos=(428,202),valpos=(432,207));wire(C['1'],(420,195),(405,195),(405,174));dot(405,174);wire(C['2'],(400,211));dot(400,211)
note('A1: connect ONE of FS90R / FS90.\n50Hz, nominal 1500us centre/neutral.\nFS90R = speed; FS90 = position.\nBrown/black=GND, red=5V, orange=signal.',325,25,1.3)

Q=part('IRLZ44N','Q1',410,280,'IRLZ44N / TO-220',refpos=(420,275),valpos=(425,286))
R=part('R_H','R11',380,190,'1k',refpos=(380,185),valpos=(380,195));wire(B['6'],R['1']);wire(R['2'],(390,190),(390,280),Q['1'])
R=part('R_V','R12',395,294,'100k G-S',refpos=(387,290),valpos=(387,297));wire(R['1'],Q['1']);wire(R['2'],(395,300));dot(395,300);wire(Q['3'],(410,300));dot(410,300)
S=part('SW_V','SW2',450,222,'DUMMY ARM',refpos=(439,219),valpos=(438,224));wire(S['1'],(450,60));dot(450,60);wire(S['2'],(450,230),(395,230));label('DUMMY_5V_ARMED',410,230)
R=part('R_V','R13',395,244,'1k',refpos=(388,242),valpos=(388,247));wire(R['1'],(395,230));dot(395,230)
D=part('LED_V','D2',395,256,'RED / COMMAND',refpos=(384,254),valpos=(383,259));wire(R['2'],D['2']);wire(D['1'],(395,265),(440,265));wire(Q['2'],(410,265));dot(410,265)
for ref,x in [('R14',420),('R15',440)]:
    sn='SW3' if x==420 else 'SW6'
    S=part('SW_V',sn,x,238,'LOAD A' if x==420 else 'LOAD B',refpos=(x-7,235),valpos=(x-7,240));wire(S['1'],(x,230));dot(x,230)
    R=part('R_V',ref,x,254,'10R / 10W',refpos=(x-7,252),valpos=(x-7,257));wire(S['2'],R['1']);wire(R['2'],(x,265));dot(x,265)
T=part('TP','TP5',445,265,'DUMMY_DRAIN',refpos=(445,270),valpos=(441,273));wire((440,265),T['1']);dot(440,265)
note('DUMMY ONLY - not a real nichrome heater\nSW3/SW6 OFF: LED ~3mA\nOne load ON: ~0.5A / 2.5W\nBoth ON: ~1A / 5W\n10W resistors: mount OFF the breadboard.',325,41,1.3)

R=part('R_V','R16',125,250,'10k',refpos=(118,248),valpos=(118,253));wire(R['1'],(125,75),(95,75),(95,70));dot(95,70);wire(R['2'],(125,260));dot(125,260)
wire(P['15'],(130,260),(130,276));S=part('Button_V','SW5',130,280,'TEST / active LOW',refpos=(123,277),valpos=(127,287));wire(S['2'],(130,300));dot(130,300)
R=part('R_V','R17',40,245,'10k',refpos=(33,243),valpos=(33,248));wire(R['1'],(40,75),(95,75));dot(95,75);wire(R['2'],(40,270),P['30']);dot(40,270)
S=part('Button_V','SW4',30,280,'RESET',refpos=(22,277),valpos=(23,286));wire((40,270),(30,270),S['1']);wire(S['2'],(30,300));dot(30,300)
T=part('TP','TP1',215,60,'5V TEST',refpos=(215,55),valpos=(219,57));dot(215,60)
T=part('TP','TP2',25,300,'GND TEST',refpos=(25,305),valpos=(32,308));dot(25,300)
note('POWER WIRING: use short, heavier wires for the 5V/GND backbones.\nReturn motor, servo and dummy-load currents to the common distribution point.\nDo not pass all actuator current through one breadboard contact.',18,311,1.35)
note('GPIO map: GP2/3 left PWM/DIR | GP4/5 right PWM/DIR | GP6 driver enable\nGP7 dummy ON/OFF | GP8 servo pulses | GP9/10 faults | GP11 TEST button\nStart: enable LOW, heater LOW, motor PWM=0; set direction, then enable.\nTEST can start both motors, servo and dummy in one software command.',180,257,1.25)

# Split only at intentional nodes, pin ends, and wire endpoints; crossings without dots remain separate.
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
 (title_block (title "BBM - Pico 2 W / FM90 / Servo / Dummy")
   (date "2026-11-26") (rev "1.0") (company "CanSat BBM - module-level, one sheet")
   (comment 1 "Dot = connected. Crossing without a dot = not connected. No real heater."))
 (lib_symbols {cached})
 {dtext} {wtext} {''.join(items)} {''.join(parts)}
 (embedded_fonts no))'''
(OUT/'BBM_Integrated.kicad_sch').write_text(sch)
(OUT/'BBM.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+'\n'.join(t for t,_,_ in LIB.values())+'\n)')
(OUT/'sym-lib-table').write_text('(sym_lib_table (lib (name "BBM")(type "KiCad")(uri "${KIPRJMOD}/BBM.kicad_sym")(options "")(descr "Self-contained BBM modules and components")))\n')
(OUT/'BBM_Integrated.kicad_pro').write_text(json.dumps({'meta':{'filename':'BBM_Integrated.kicad_pro','version':1},'text_variables':{}},indent=2))
(OUT/'component_pins.json').write_text(json.dumps(component_info,ensure_ascii=False,indent=2))
with (OUT/'BOM.csv').open('w',newline='',encoding='utf-8-sig') as o:
    w=csv.writer(o);w.writerow(['Reference','Value','Symbol','Notes'])
    for c in component_info:
        if not c['ref'].startswith('#'):w.writerow([c['ref'],c['value'],c['symbol'],c['description']])
print(json.dumps({'schematic':str(OUT/'BBM_Integrated.kicad_sch'),'parts':len(component_info),'wires':len(segs),'junctions':len(dots)},indent=2))
