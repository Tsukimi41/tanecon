from pathlib import Path
import xml.etree.ElementTree as E
import json
p=Path(__file__).parent
root=E.parse(p/'BBM_Integrated.net.xml').getroot()
nets=[frozenset(x.attrib['ref']+'.'+x.attrib['pin'] for x in n.findall('node')) for n in root.find('nets')]
expected=[
'R16.1 R17.1 R3.1 R4.1 U1.36',
'A1.2 C2.1 C5.1 C6.1 C7.1 C8.1 C9.1 D1.2 SW2.1 TP1.1 U2.VOUT U3.VIN U4.VIN U5.10 U5.13 U5.14',
'R13.1 SW2.2 SW3.1 SW6.1',
'A1.1 BT1.- C1.2 C2.2 C5.2 C6.2 C7.2 C8.2 C9.2 Q1.3 R1.1 R12.2 R2.1 R5.2 R6.2 R7.2 R8.2 R9.2 SW4.2 SW5.2 TP2.1 U1.13 U1.18 U1.23 U1.28 U1.3 U1.33 U1.38 U1.8 U2.GND U3.GND U3.PMODE U4.GND U4.PMODE U5.1 U5.12 U5.4 U5.7 U5.9',
'R9.1 U1.10 U5.5',
'U1.5 U3.PH',
'R5.1 U1.4 U3.EN',
'U1.7 U4.PH',
'R6.1 U1.6 U4.EN',
'R7.1 U1.9 U3.SLEEP U4.SLEEP',
'R8.1 U1.11 U5.2',
'C1.1 SW1.2 U2.VIN',
'D1.1 U1.39',
'R3.2 U1.12 U3.FAULT',
'R4.2 U1.14 U4.FAULT',
'A1.3 R10.2',
'BT1.+ F1.1',
'D2.2 R13.2',
'D2.1 Q1.2 R14.2 R15.2 TP5.1',
'F1.2 SW1.1',
'C3.2 M1.2 U3.OUT2',
'C3.1 M1.1 U3.OUT1',
'C4.2 M2.2 U4.OUT2',
'C4.1 M2.1 U4.OUT1',
'Q1.1 R11.2 R12.1',
'R1.2 U3.VREF',
'R2.2 U4.VREF',
'R14.1 SW3.2',
'R15.1 SW6.2',
'TP3.1 U3.CS',
'TP4.1 U4.CS',
'R16.2 SW5.1 U1.15',
'R17.2 SW4.1 U1.30',
'R10.1 U5.3',
'R11.1 U5.6',
]
want={frozenset(s.split()) for s in expected}
actual={n for n in nets if len(n)>1}
assert actual==want,{'missing':[sorted(x) for x in want-actual],'unexpected':[sorted(x) for x in actual-want]}
nc={'U1.'+str(n) for n in [1,2,16,17,19,20,21,22,24,25,26,27,29,31,32,34,35,37,40]}
nc|={'U2.EN','U2.PG','U2.VRP','U3.VM','U3.IMODE','U4.VM','U4.IMODE','U5.8','U5.11'}
assert {next(iter(n)) for n in nets if len(n)==1}==nc
erc=json.loads((p/'ERC.json').read_text())
violations=[v for sh in erc['sheets'] for v in sh['violations']]
assert not violations,violations
result={'kicad_version':erc['kicad_version'],'verified_wired_nets':len(want),'explicit_unused_pins':len(nc),'erc_errors':0,'erc_warnings':0,'status':'PASS','hardware_tested':False}
(p/'VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
