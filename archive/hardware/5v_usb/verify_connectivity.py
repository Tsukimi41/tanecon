"""Check the exported KiCad netlist against the intended connections."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET

p = Path(__file__).resolve().parent
r = ET.parse(p / 'BBM_5V_USB.net.xml').getroot()
nets = [frozenset(f"{n.attrib['ref']}.{n.attrib['pin']}" for n in net.findall('node'))
        for net in r.findall('./nets/net')]
expected = [
    'BT1.+ F1.1',
    'F1.2 U4.VIN',
    'A1.2 C3.1 C4.1 C5.1 U2.VIN U3.VIN U4.VOUT',
    'A1.1 BT1.- C3.2 C4.2 C5.2 D1.1 R3.2 '
    'U1.13 U1.18 U1.23 U1.28 U1.3 U1.33 U1.38 U1.8 '
    'U2.GND U2.PMODE U3.GND U3.PMODE U4.GND',
    'U1.4 U2.EN',
    'U1.5 U2.PH',
    'U1.6 U3.EN',
    'U1.7 U3.PH',
    'R3.1 U1.9 U2.SLEEP U3.SLEEP',
    'R5.1 U1.10',
    'R4.1 U1.11',
    'A1.3 R4.2',
    'D1.2 R5.2',
    'C1.1 M1.1 U2.OUT1',
    'C1.2 M1.2 U2.OUT2',
    'C2.1 M2.1 U3.OUT1',
    'C2.2 M2.2 U3.OUT2',
]
actual = {net for net in nets if len(net) > 1}
want = {frozenset(s.split()) for s in expected}
assert actual == want, {
    'missing': [sorted(n) for n in want - actual],
    'unexpected': [sorted(n) for n in actual - want],
}
unused = {'U1.' + str(n) for n in [1, 2, 12, 14, 15, 16, 17, 19, 20, 21, 22,
                                  24, 25, 26, 27, 29, 30, 31, 32, 34, 35,
                                  36, 37, 39, 40]}
unused |= {f'U{i}.{pin}' for i in (2, 3) for pin in ('VM', 'IMODE', 'CS', 'FAULT', 'VREF')}
unused |= {'U4.EN', 'U4.VRP', 'U4.PG'}
assert {next(iter(n)) for n in nets if len(n) == 1} == unused
erc = json.loads((p / 'ERC.json').read_text())
violations = [v for sheet in erc['sheets'] for v in sheet['violations']]
assert not violations, violations
result = {
    'revision': '3.1-VREF-OPEN',
    'status': 'PASS', 'kicad_version': erc['kicad_version'],
    'wired_nets_verified': len(want), 'intentional_unused_pins': len(unused),
    'erc_errors': 0, 'erc_warnings': 0,
    'raw_battery_isolated_from_actuator_positive_and_pico_power_pins': True,
    'driver_pmode_grounded_and_shared_sleep_gpio6': True,
    'gpio_map_compatible_with_original_stock_only_firmware': True,
    'external_vref_resistors_removed_both_drivers': True,
    'user_reported_motor_motion_with_fixed_inputs_and_no_external_vref_resistor': True,
    'gpio_controlled_motor_motion_verified': False,
    'hardware_tested': False,
    'output_voltage_measured': False,
    'simultaneous_motor_start_verified': False,
}
(p / 'VERIFICATION.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
