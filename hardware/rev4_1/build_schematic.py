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
symbol('Schottky_V','D',[poly([(-2,-2),(2,-2),(0,2),(-2,-2)]),poly([(-2.5,1),(-2.5,2),(2.5,2),(2.5,3)])], [('2','A',0,-4,270,'passive',2),('1','K',0,4,90,'passive',2)],'Schottky diode: A top, K bottom',False)
symbol('LED_V','D',[poly([(-2,-2),(2,-2),(0,2),(-2,-2)]),poly([(-2.3,2),(2.3,2)]),poly([(2,-2),(4,-4),(3,-4)]),poly([(3,0),(5,-2),(4,-2)])], [('2','A',0,-4,270,'passive',2),('1','K',0,4,90,'passive',2)],'Red indicator LED: A top, K bottom',False)
symbol('TP','TP',[circle(0,-1.2,1),poly([(0,0),(0,-.2)])], [('1','',0,0,90,'passive',0)],'Measurement testpoint',False)
symbol('PWR_FLAG','#FLG',[poly([(0,0),(0,-1),(-1,-2),(1,-2),(0,-1)])], [('1','',0,0,90,'power_out',0)],'ERC power-source flag',False)
drv_pins=[('VIN','VIN',0,-32,270,'power_in',5),('GND','GND',0,35,90,'power_in',5),('EN','EN/IN1 PWM',-30,-16,0,'input',5),('PH','PH/IN2 DIR',-30,-10,0,'input',5),('SLEEP','SLEEP',-30,12,0,'input',5),('PMODE','PMODE',-30,18,0,'input',5),('VREF','VREF',-30,24,0,'passive',5),('OUT1','OUT1',30,-16,180,'power_out',5),('OUT2','OUT2',30,-4,180,'power_out',5),('FAULT','nFAULT',30,12,180,'open_collector',5),('CS','CS',30,24,180,'output',5),('VM','VM',30,-26,180,'power_out',5),('IMODE','IMODE',30,20,180,'passive',5)]
symbol('DRV8874_Carrier','U',[rect(-25,-27,25,30,'background'),stxt('DRV8874',0,-22,1.8),stxt('Pololu #4035 module',0,-18,1.1),stxt('factory: 10k SLEEP-VREF',0,6,.95),stxt('2k49 CS-GND / IMODE 20k',0,10,.9)],drv_pins,'Pololu carrier, not bare TI IC. Pin numbers are carrier pad names.')

allnames={1:'GP0',2:'GP1',3:'GND',4:'GP2',5:'GP3',6:'GP4',7:'GP5',8:'GND',9:'GP6',10:'GP7',11:'GP8',12:'GP9',13:'GND',14:'GP10',15:'GP11',16:'GP12',17:'GP13',18:'GND',19:'GP14',20:'GP15',21:'GP16',22:'GP17',23:'GND',24:'GP18',25:'GP19',26:'GP20',27:'GP21',28:'GND',29:'GP22',30:'RUN',31:'GP26/ADC0',32:'GP27/ADC1',33:'AGND',34:'GP28/ADC2',35:'ADC_VREF',36:'3V3_OUT',37:'3V3_EN',38:'GND',39:'VSYS',40:'VBUS'}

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
       (instances (project "BBM_Pololu_6AA_Heater" (path "/{ROOT}" (reference {q(ref)}) (unit 1)))))'''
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


LIB={k:v for k,v in LIB.items() if k in ["R_H","R_V","C_V","CP_V","Fuse_H","SW_H","SW_V","Schottky_V","LED_V","TP","PWR_FLAG","DRV8874_Carrier"]}

exec(compile((OUT/'layout.py').read_text(), str(OUT/'layout.py'), 'exec'))
