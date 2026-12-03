from pathlib import Path
import uuid, json, csv, math

OUT=Path(__file__).resolve().parent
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
       (instances (project "BBM_5V_USB" (path "/{ROOT}" (reference {q(ref)}) (unit 1)))))'''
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

# Retain only the symbols actually used. All modules are prebuilt carrier boards.
LIB={k:v for k,v in LIB.items() if k in ['R_H','R_V','C_V','CP_V','FM90','DRV8874_Carrier','PWR_FLAG','Fuse_H']}
symbol('Battery6AA','BT',[poly([(-3,-3),(3,-3)]),poly([(-1.5,-1),(1.5,-1)]),poly([(-3,1),(3,1)]),poly([(-1.5,3),(1.5,3)]),stxt('+',-4,-4)], [('+','+',0,-6,270,'power_out',3),('-','-',0,6,90,'power_out',3)],'Six 1.5 V alkaline AA cells in SERIES. Nominal 9 V. Only connect to regulator input.',False)
symbol('LED_H','D',[poly([(-2,-2),(-2,2),(2,0),(-2,-2)]),poly([(2,-2),(2,2)]),poly([(0,-3),(2,-5),(1,-5)]),poly([(2,-3),(4,-5),(3,-5)])],[('2','A',-4,0,0,'passive',2),('1','K',4,0,180,'passive',2)],'Indicator only. No heater current is tested.',False)
symbol('FS90_SERVO','A',[rect(-5,-15,25,14,'background'),stxt('FS90R / FS90',10,-10,1.5),stxt('ONE servo',10,10,1.1)],[('3','SIGNAL',-10,-6,0,'input',5),('2','RED +5V',-10,0,0,'power_in',5),('1','BROWN GND',-10,6,0,'power_in',5)],'FS90R preferred: documented 3.3 V signal compatibility. FS90 uses same wiring but check signal acceptance.')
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

symbol('D36V50F5','U',[
    rect(-22,-15,22,15,'background'),
    stxt('D36V50F5',0,-11,1.55),
    stxt('Pololu #4091',0,-6,1.1),
    stxt('FIXED 5 V',0,1,1.2)], [
    ('VIN','VIN',-28,-6,0,'power_in',6),
    ('VOUT','VOUT',28,-6,180,'power_out',6),
    ('GND','GND',0,20,90,'power_in',5),
    ('EN','EN',-28,8,0,'input',6),
    ('VRP','VRP',28,1,180,'power_out',6),
    ('PG','PG',28,8,180,'open_collector',6)],
    'Pololu #4091 D36V50F5 fixed 5 V. Labels are pad names, NOT physical pin numbers. Duplicated power pads share the same net. EN open = enabled; PG and VRP unused.')

note('BBM | 6AA + REGULATED 5 V | USB PICO 2 W',13,11,2.3)
note('REV 3.1 / VREF external OPEN / GP2-GP8 unchanged / 1-second unloaded BBM test',13,16,1.2)
BT=part('Battery6AA','BT1',18,33,'6 x AA / 9 V nominal',refpos=(28,29),valpos=(35,44))
F=part('Fuse_H','F1',43,25,'3 A DC fuse + holder',refpos=(43,20),valpos=(44,33))
BU=part('D36V50F5','U4',100,35,refpos=(100,18.5),hideval=True)
wire(BT['+'],(18,25),F['1'])
wire(F['2'],(60,25),(60,29),BU['VIN'])
part('PWR_FLAG','#FLG01',65,29);dot(65,29)
wire(BU['VOUT'],(137,29),(137,58),(310,58));label('+5V_REG',150,58)
wire(BT['-'],(18,215),(310,215));label('GND',22,215)
wire(BU['GND'],(18,55));dot(18,55)
for n in ('EN','VRP','PG'):nc(BU[n])
note('POWER: 6 AA -> U4 -> regulated 5 V.\nRAW BATTERY MUST NOT CONNECT TO MOTORS OR SERVO.\nU4 EN open = ON; PG / VRP unused. Use labelled pads.\nREV 3.1: old VREF-to-GND resistors R1/R2 REMOVED.\nVREF is internally pulled to SLEEP on Pololu #4035.',150,25,1.1)
note('Pico remains USB-powered. Common GND only.\nDo not connect 5 V / raw battery to Pico VBUS, VSYS or 3V3.\nFuse F1: 3 A DC, e.g. amon 3653 + holder 3366.\nDisconnect BOTH USB and battery before rewiring.',150,43,1.0)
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
    # No external VREF resistor. The Pololu carrier retains its factory pull-up.
    # R1/R2 identifiers are deliberately not reused so old parts can be removed.
    for n in ('VM','IMODE','CS','FAULT','VREF'):nc(U[n])
    note('VREF: OPEN',130,cy+24,1.15)
    M=part('FM90',f'M{i}',280,cy-10,'FM90 (2 wires)',refpos=(281,cy-24),valpos=(280,cy+4))
    wire(U['OUT1'],M['1']);wire(U['OUT2'],M['2'])
    C=part('C_V',f'C{i}',245,cy-10,'100n (optional)',refpos=(241,cy-10),valpos=(257,cy-10));wire(C['1'],(245,cy-16));wire(C['2'],(245,cy-4));dot(245,cy-16);dot(245,cy-4)
    if i==1:U2=U
    else:U3=U
wire(P['9'],(118,112),U2['SLEEP']);wire((118,112),(118,182),U3['SLEEP']);dot(118,112);label('DRV_ENABLE',102,112)
R=part('R_V','R3',112,121,'100k',refpos=(106,118),valpos=(106,125));wire(R['1'],(112,112));dot(112,112);wire(R['2'],(112,215));dot(112,215)
C=part('CP_V','C3',260,107,'100uF / >=10V',refpos=(250,105),valpos=(244,111));wire(C['1'],(260,58));dot(260,58);wire(C['2'],(260,215));dot(260,215)
C=part('CP_V','C4',250,183,'100uF / >=10V',refpos=(244,180),valpos=(240,189));wire(C['1'],(250,145),(225,145),(225,138));dot(225,138);wire(C['2'],(250,215));dot(250,215)
A=part('FS90_SERVO','A1',280,130,refpos=(281,111),hideval=True)
R=part('R_H','R4',240,140,'1k',refpos=(240,134),valpos=(240,143));wire(P['11'],R['1']);label('SERVO_PULSE',104,140);wire(R['2'],(255,140),(255,124),A['3'])
wire(A['2'],(265,130),(265,58));dot(265,58);wire(A['1'],(267,136),(267,148),(305,148),(305,215));dot(305,215)
C=part('CP_V','C5',310,155,'100-470uF / >=10V',refpos=(310,146),valpos=(292,150));wire(C['1'],(310,58));dot(310,58);wire(C['2'],(310,215));dot(310,215)
R=part('R_H','R5',265,207,'1k',refpos=(265,201),valpos=(265,211));wire(P['10'],(105,198),(105,207),R['1']);label('RELEASE_LED_CMD',151,207)
D=part('LED_H','D1',280,207,'LED',refpos=(280,198),valpos=(284,211));wire(R['2'],D['2']);wire(D['1'],(290,207),(290,215));dot(290,215)
note('LED = release-command indicator only. No real nichrome is connected.',15,221,1.15)
note('BOTH PMODE -> GND. BOTH SLEEP -> GP6 (physical pin 9).\nVREF external OPEN: old R1/R2 removed. Factory current limit remains.\n1-second unloaded BBM only. GPIO simultaneous motion NOT YET VERIFIED.',150,221,1.0)
note('FS90R: 50 Hz; ~1500 us stop. FS90: position control.\nFirmware: MOTOR_DUTY_PERCENT=100; RUN_MS=1000.\nRemove fixed-test EN/SLEEP-to-3V3 and PH-to-GND jumpers.\nC1/C2: nonpolar 100 nF; C3/C4/C5: electrolytics rated >=10 V.\nModule symbols show electrical connections, NOT breadboard hole positions.',15,234,1.0)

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
 (uuid {q(ROOT)}) (paper "User" 420 330)
 (title_block (title "BBM - 6AA / D36V50F5 5V / USB Pico 2 W")
   (date "2026-11-27") (rev "3.1") (company "CanSat BBM - module-level, one sheet")
   (comment 1 "USB powers Pico. U4 powers actuators at 5 V. Crossing without dot = no connection."))
 (lib_symbols {cached})
 {dtext} {wtext} {''.join(items)} {''.join(parts)}
 (embedded_fonts no))'''
(OUT/'BBM_5V_USB.kicad_sch').write_text(sch)
(OUT/'BBM.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+'\n'.join(t for t,_,_ in LIB.values())+'\n)')
(OUT/'sym-lib-table').write_text('(sym_lib_table (lib (name "BBM")(type "KiCad")(uri "${KIPRJMOD}/BBM.kicad_sym")(options "")(descr "Self-contained BBM modules and components")))\n')
(OUT/'BBM_5V_USB.kicad_pro').write_text(json.dumps({'meta':{'filename':'BBM_5V_USB.kicad_pro','version':1},'text_variables':{}},indent=2))
(OUT/'component_pins.json').write_text(json.dumps(component_info,ensure_ascii=False,indent=2))
with (OUT/'BOM.csv').open('w',newline='',encoding='utf-8-sig') as o:
    w=csv.writer(o);w.writerow(['Reference','Value','Symbol','Notes'])
    for c in component_info:
        if not c['ref'].startswith('#'):w.writerow([c['ref'],c['value'],c['symbol'],c['description']])
print(json.dumps({'schematic':str(OUT/'BBM_5V_USB.kicad_sch'),'parts':len(component_info),'wires':len(segs),'junctions':len(dots)},indent=2))
