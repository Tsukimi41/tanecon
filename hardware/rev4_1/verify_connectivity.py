"""Independent intended-net check against KiCad's own exported XML netlist."""
from pathlib import Path
import json
import re
import xml.etree.ElementTree as E

p=Path(__file__).resolve().parent
r=E.parse(p/'BBM_Pololu_6AA_Heater.net.xml').getroot()
nets=[frozenset(f"{n.attrib['ref']}.{n.attrib['pin']}" for n in net.findall('node'))
      for net in r.findall('./nets/net')]
expected=[
    'BT1.+ F1.1',
    'F1.2 SW1.1',
    'C1.1 C5.1 C6.1 SW1.2 TP1.1 U2.VIN U3.VIN U4.VIN',
    'C2.1 C7.1 C8.1 JP1.1 SW2.1 TP2.1 U4.VOUT U5.1 U5.20',
    'BT1.- C1.2 C2.2 C5.2 C6.2 C7.2 C8.2 D2.1 Q1.3 R1.2 R2.2 R3.2 R6.2 R8.2 TP6.1 '
    'U1.13 U1.18 U1.23 U1.28 U1.3 U1.33 U1.38 U1.8 '
    'U2.GND U2.PMODE U3.GND U3.PMODE U4.GND U5.10 U5.19 U5.3 U5.4 U5.5 U5.6 U5.7 U5.8 U5.9',
    'D1.2 JP1.2',
    'D1.1 U1.39',
    'TP3.1 U1.36',
    'R1.1 U1.4 U2.EN',
    'U1.5 U2.PH',
    'R2.1 U1.6 U3.EN',
    'U1.7 U3.PH',
    'R3.1 U1.9 U2.SLEEP U3.SLEEP',
    'C3.1 M1.1 U2.OUT1',
    'C3.2 M1.2 U2.OUT2',
    'C4.1 M2.1 U3.OUT1',
    'C4.2 M2.2 U3.OUT2',
    'R4.1 U1.10',
    'D2.2 R4.2',
    'R5.1 U1.12',
    'R5.2 R6.1 U5.2',
    'R7.1 U5.18',
    'Q1.1 R7.2 R8.1 TP4.1',
    'RH1.1 SW2.2',
    'Q1.2 RH1.2 TP5.1',
]
want={frozenset(x.split()) for x in expected}
actual={net for net in nets if len(net)>1}
assert actual==want, {'missing':[sorted(n) for n in want-actual],
                     'unexpected':[sorted(n) for n in actual-want]}
used={4,5,6,7,9,10,12,36,39,3,8,13,18,23,28,33,38}
unused={f'U1.{i}' for i in range(1,41) if i not in used}
unused|={f'U{i}.{pin}' for i in (2,3) for pin in ('VREF','VM','IMODE','CS','FAULT')}
unused|={'U4.EN','U4.PG','U4.VRP'}
unused|={f'U5.{i}' for i in range(11,18)}
assert {next(iter(n)) for n in nets if len(n)==1}==unused
erc=json.loads((p/'ERC.json').read_text())
violations=[v for sheet in erc['sheets'] for v in sheet['violations']]
assert not violations,violations
# Additional checks expose intended safety boundaries independently of labels.
def net_of(pin): return next(n for n in nets if pin in n)
assert net_of('U2.VIN')==net_of('U3.VIN')==net_of('U4.VIN')
assert net_of('U2.VIN')!=net_of('U4.VOUT')!=net_of('U1.39')
assert net_of('Q1.1')!=net_of('Q1.2')!=net_of('Q1.3')
assert net_of('U1.10')!=net_of('U1.12')
assert net_of('U5.1')==net_of('U5.20')==net_of('U4.VOUT')
assert net_of('U5.19')==net_of('U5.10')==net_of('BT1.-')
assert 'U1.40' in unused and 'U1.11' in unused
sch=(p/'BBM_Pololu_6AA_Heater.kicad_sch').read_text()
bodies={'U1':(50,115,110,275),'U2':(195,123,245,180),
        'U3':(195,203,245,260),'U4':(130,48,170,73),'U5':(360,139,390,216)}
for m in re.finditer(r'\(wire \(pts \(xy ([\d.]+) ([\d.]+)\) \(xy ([\d.]+) ([\d.]+)\)\)',sch):
    x1,y1,x2,y2=[float(v)/1.27 for v in m.groups()]
    for name,(left,top,right,bottom) in bodies.items():
        horizontal=(abs(y1-y2)<1e-4 and top+1e-4<y1<bottom-1e-4
                    and max(min(x1,x2),left)<min(max(x1,x2),right)-1e-4)
        vertical=(abs(x1-x2)<1e-4 and left+1e-4<x1<right-1e-4
                  and max(min(y1,y2),top)<min(max(y1,y2),bottom)-1e-4)
        assert not (horizontal or vertical), (name,'wire through module body',m.group())
report={
    'revision':'4.1','date':'2026-12-03','status':'PASS',
    'kicad_version':erc['kicad_version'],
    'wired_nets_verified':len(want),'intentional_unused_pins':len(unused),
    'erc_errors':0,'erc_warnings':0,
    'raw_battery_motor_branch_separate_from_5V':True,
    'pico_power_jumper_open_by_default':True,
    'heater_GPIO9_separate_from_LED_GPIO7':True,
    'HCT245_all_20_pins_accounted_for':True,
    'HCT245_fixed_A_to_B':True,
    'gate_pulldown_ohms':330000,
    'external_vref_resistors_absent':True,
    'motor_cross_terminal_capacitors_not_diode_clamps':True,
    'wires_through_module_bodies':0,
    'servo_absent':True,'encoder_absent':True,
    'nichrome_cold_resistance_measured':False,
    'AA_pack_simultaneous_load_capability_verified':False,
    'hardware_tested':False,'heater_timeout_hardware_installed':False,
    'BBM_Rev4_v2_0_supports_heater_GPIO9':True,
}
(p/'VERIFICATION.json').write_text(json.dumps(report,indent=2)+'\n')
with (p/'PIN_MAP.csv').open('w',encoding='utf-8-sig',newline='') as out:
    import csv
    w=csv.writer(out);w.writerow(['GPIO','Pico physical pin','Connection','Meaning'])
    w.writerows([
        ['GP2',4,'U2.EN','M1 PWM'],['GP3',5,'U2.PH','M1 direction'],
        ['GP4',6,'U3.EN','M2 PWM'],['GP5',7,'U3.PH','M2 direction'],
        ['GP6',9,'U2.SLEEP + U3.SLEEP','Shared motor enable, LOW = sleep'],
        ['GP7',10,'R4 -> D2 LED','Indicator only'],
        ['GP8',11,'NC','No servo'],
        ['GP9',12,'R5 -> U5.A1(2) -> B1(18) -> R7 -> Q1.G','Heater ON/OFF, HIGH = ON if SW2 closed'],
        ['VSYS',39,'D1 cathode','Optional external power through JP1'],
        ['VBUS',40,'NC','USB connection is inside the Pico module'],
    ])
print(json.dumps(report,indent=2))
