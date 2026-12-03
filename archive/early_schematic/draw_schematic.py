from pathlib import Path
from html import escape

OUT=Path(__file__).parent
s=[]
s.append('''<svg xmlns="http://www.w3.org/2000/svg" width="2400" height="1800" viewBox="0 0 2400 1800"><rect width="2400" height="1800" fill="white"/><style>text{font-family:"Noto Sans CJK JP",sans-serif;fill:#172436;font-size:23px} .wire{fill:none;stroke:#15704c;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}.sym{fill:white;stroke:#8d2938;stroke-width:3}.note{font-size:21px;fill:#46576a}.small{font-size:19px}.net{font-size:22px;fill:#15704c;font-weight:600}.title{font-size:39px;font-weight:700}.head{font-size:26px;font-weight:700;fill:#213e5e}</style>''')
def text(x,y,t,cls='',anchor='start'):
 s.append(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(t)}</text>')
def wire(*p):
 s.append('<polyline class="wire" points="'+' '.join(f'{x},{y}' for x,y in p)+'"/>')
def line(x1,y1,x2,y2,c='#8d2938',w=3):
 s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"/>')
def rect(x,y,w,h):
 s.append(f'<rect class="sym" x="{x}" y="{y}" width="{w}" height="{h}"/>')
def dot(x,y):s.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#15704c"/>')
def ground(x,y):
 wire((x,y),(x,y+12))
 for dy,hw in [(12,20),(21,13),(30,6)]:line(x-hw,y+dy,x+hw,y+dy,'#15704c',3)
def label(x,y,t):
 text(x,y-10,t,'net')
def netleft(x,y,t,length=72):
 wire((x,y),(x-length,y));label(x-length,y,t)
def power(x,y,t):
 wire((x,y),(x,y-25));s.append(f'<path d="M{x-10},{y-15} L{x},{y-25} L{x+10},{y-15}" class="wire"/>');text(x,y-37,t,'net','middle')
def panel(x,y,w,h,title):
 s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="none" stroke="#d6dfe7" stroke-width="2"/>')
 text(x+20,y+37,title,'head')
def resistor_h(x,y,ref,val):
 wire((x-55,y),(x-35,y));rect(x-35,y-11,70,22);wire((x+35,y),(x+55,y));text(x,y-35,ref,'','middle');text(x,y+45,val,'','middle')
def resistor_v(x,y,ref,val):
 wire((x,y-52),(x,y-32));rect(x-11,y-32,22,64);wire((x,y+32),(x,y+52));text(x+23,y-5,ref);text(x+23,y+24,val)
def cap(x,top,ref,val,compact=False):
 wire((x,top),(x,top+36));line(x-22,top+36,x+22,top+36);line(x-22,top+51,x+22,top+51);wire((x,top+51),(x,top+83));text(x-39,top+29,'+');text(x+34,top+34,ref)
 if compact:
  text(x,top+141,'470 µF','small','middle');text(x,top+168,'10 V','small','middle')
 else:text(x+34,top+64,val,'small')
 ground(x,top+83)

text(70,76,'BBM 同時動作試験用 回路図','title')
text(70,119,'Pico 2 W（USB給電）／ DRV8874 ×2 ／ MG92B ／ ニクロム線 ／ 単3アルカリ ×4','note')
text(2320,76,'Rev. A  |  2026-11-23','note','end')

panel(70,160,2260,310,'① 電源・配電（各負荷は並列接続）')
# Four-cell battery. Long plate is positive. Negative terminates at common ground.
wire((155,370),(155,330))
for i in range(4):
 y=330-i*21
 line(143,y,167,y);line(132,y-9,178,y-9)
 if i<3:wire((155,y-9),(155,y-21))
wire((155,258),(155,250),(300,250))
text(185,285,'BT1');text(185,322,'単3アルカリ 4本直列');text(185,356,'公称 6 V','note');text(183,250,'+')
ground(155,370)
wire((300,250),(350,250));rect(350,239,80,22);line(358,250,422,250);wire((430,250),(525,250))
text(390,224,'F1  3 A','', 'middle')
# Main SPST.
s.append('<circle class="sym" cx="525" cy="250" r="5"/><circle class="sym" cx="610" cy="250" r="5"/>')
line(530,245,597,219);wire((610,250),(825,250));text(566,310,'SW1 主電源','', 'middle')
dot(825,250);wire((825,250),(825,350));label(825,350,'VBAT：サーボ・ヒータへ')
wire((825,250),(1135,250))
# Motor branch diode: anode on left, cathode (bar) on right.
s.append('<polygon class="sym" points="1135,229 1135,271 1175,250"/>');line(1175,226,1175,274)
wire((1175,250),(1450,250));label(1400,250,'VMOTOR')
text(1155,213,'D1  1N5408','', 'middle');text(1100,306,'A','small');text(1186,306,'K','small')
text(1500,267,'→ 左右DRV8874のVINへ')
text(1020,365,'D1：新品電池の電圧を下げるための直列ダイオード。電圧を安定化する部品ではない。','note')
text(1020,404,'動作中の目安：VMOTOR 4.5～6.0 V ／ サーボ端子 5.0～6.6 V','note')

panel(70,510,650,820,'② Pico 2 W：USBで給電')
rect(220,625,285,510)
text(362,668,'U1','', 'middle');text(362,706,'Raspberry Pi','', 'middle');text(362,741,'Pico 2 W','', 'middle')
# USB supply is physical board connector; no battery connection to supply pins.
wire((110,800),(220,800));rect(110,778,55,44);text(115,852,'USBケーブル','note');text(115,884,'PC / USB電源','note')
pins=[(785,'3V3','36','3V3'),(830,'GP2','4','L_EN'),(875,'GP3','5','L_PH'),(920,'GP4','6','R_EN'),(965,'GP5','7','R_PH'),(1010,'GP8','11','SERVO_PWM'),(1055,'GP9','12','HEAT_EN')]
for y,n,num,net in pins:
 text(490,y+7,n,'small','end');wire((505,y),(660,y));text(515,y-12,num,'small');label(565,y,net)
wire((360,1135),(360,1185));ground(360,1185);text(380,1170,'GND：物理38番','small')
text(100,1250,'数字はPicoの物理ピン番号。未使用ピンは省略。','note')
text(100,1290,'電池＋は VSYS / VBUS / 3V3 へ接続しない。','note')

def motor(y,ref,mref,side,net1,net2,capref):
 panel(770,y,790,380,side+'モータ駆動：Pololu #4035')
 bx,by=940,y+92
 rect(bx,by,270,220)
 text(bx+135,by+33,ref+'  DRV8874','', 'middle')
 power(1070,by,'VMOTOR');text(1080,by+61,'VIN','small')
 # Left-side control pins.
 for offset,pinname,net in [(70,'SLEEP','3V3'),(115,'PMODE',None),(160,'EN/IN1',net1),(200,'PH/IN2',net2)]:
  yy=by+offset;text(bx+12,yy+7,pinname,'small')
  if net is not None:netleft(bx,yy,net,100)
  else:netleft(bx,yy,'GND',100)
 # Ground on module bottom.
 ground(1070,by+220);text(1098,by+218,'GND','small')
 # Motor and its two wires.
 a,b=by+85,by+165
 text(1197,a-10,'OUT1','small','end');text(1197,b-10,'OUT2','small','end')
 wire((1210,a),(1370,a),(1370,a+10));wire((1210,b),(1370,b),(1370,b-10))
 cy=(a+b)/2
 s.append(f'<circle class="sym" cx="1370" cy="{cy}" r="30"/>');text(1370,cy+8,'M','', 'middle')
 text(1370,by+213,mref,'', 'middle')
 # Local decoupling on the motor supply, clear of the motor wires.
 power(1460,by+40,'VMOTOR');cap(1460,by+40,capref,'470 µF / 10 V',True)
 text(795,y+370,'VREF・CS・IMODE・FAULT：外部接続なし（基板標準設定）','small')
motor(510,'U2','M1','③ 左','L_EN','L_PH','C1')
motor(930,'U3','M2','④ 右','R_EN','R_PH','C2')

panel(1610,510,720,380,'⑤ サーボ：MG92B')
rect(2150,680,130,145);text(2215,718,'SV1','', 'middle');text(2215,755,'MG92B','', 'middle')
power(2070,625,'VBAT');wire((2070,625),(2070,690),(2150,690));text(2140,675,'赤：＋','small','end')
wire((2150,770),(1925,770));resistor_h(1870,770,'R1','1 kΩ');wire((1815,770),(1675,770));label(1675,770,'SERVO_PWM');text(2140,755,'橙/黄：信号','small','end')
wire((2150,800),(2070,800),(2070,830));ground(2070,830);text(2140,794,'茶/黒：GND','small','end')
power(1810,610,'VBAT');cap(1810,610,'C3','1000 µF / 10 V')
text(1635,869,'信号入力：3.3 Vでの応答を実機確認。','small')

panel(1610,930,720,730,'⑥ 熱切断：モータ・サーボと同時通電可能')
power(2140,1025,'VBAT');wire((2140,1025),(2140,1050))
# Normally-open manual pushbutton in series with heater supply.
s.append('<circle class="sym" cx="2140" cy="1050" r="5"/><circle class="sym" cx="2140" cy="1120" r="5"/>')
line(2170,1050,2170,1120);line(2170,1085,2200,1085);line(2200,1075,2200,1095)
wire((2140,1120),(2140,1180))
text(1660,1062,'SW2 押している間だけON');text(1660,1099,'DC 3 A以上','note')
# Heating element represented by resistor, not ordinary nylon conductor.
resistor_v(2140,1232,'H1','NiCr80')
wire((2140,1284),(2140,1350))
text(1660,1188,'ニクロム線：試験開始寸法','note');text(1660,1228,'φ0.20 mm × 有効長80 mm','note');text(1660,1268,'約2.78 Ω（20 ℃の計算値）','note')
# N-channel MOSFET. Gate isolated from drain/source channel. Body diode on right.
line(2085,1370,2085,1450);line(2110,1365,2110,1388);line(2110,1400,2110,1420);line(2110,1432,2110,1455)
wire((2140,1350),(2140,1375),(2110,1375));wire((2110,1445),(2140,1445),(2140,1500))
line(2110,1410,2140,1410);line(2140,1410,2140,1445)
# Inward body arrow for N-channel.
s.append('<polygon points="2129,1404 2129,1416 2115,1410" fill="#8d2938"/>')
wire((2140,1375),(2200,1375),(2200,1395));wire((2200,1435),(2200,1445),(2140,1445))
s.append('<polygon class="sym" points="2188,1435 2212,1435 2200,1406"/>');line(2185,1404,2215,1404)
dot(2140,1375);dot(2140,1445)
wire((2030,1410),(2085,1410));resistor_h(1890,1410,'R2','100 Ω');wire((1945,1410),(2030,1410));wire((1835,1410),(1675,1410));label(1675,1410,'HEAT_EN')
dot(2020,1410);wire((2020,1410),(2020,1458));resistor_v(2020,1510,'R3','100 kΩ');ground(2020,1562)
ground(2140,1500)
text(2230,1360,'Q1','small');text(2230,1394,'IRLML6344','small');text(2230,1428,'N-MOS','small')
text(2153,1346,'D','small');text(2065,1391,'G','small');text(2153,1490,'S','small')
text(1640,1630,'SW2を離すと、ソフトの状態に関係なくヒータを遮断。','small')

panel(70,1370,1490,290,'配線上の約束・試験条件')
for y,t in [(1438,'・同じ名前のラベルは接続する。GND記号はすべて共通（電池マイナスへ）。'),(1484,'・電池、モータ、ニクロム線の電流経路は端子台・短い電線で配線する。'),(1530,'・ブレッドボードには制御信号を配線する。大電流を電源レールへ流さない。'),(1576,'・最初は車輪を浮かせる。ニクロム線は耐熱支持し、通電は短時間から。'),(1622,'・単3アルカリ4本で同時動作が成立するかは、負荷中の電圧を測って判断する。')]:text(95,y,t,'note')

line(70,1697,2330,1697,'#b8c6d3',2)
text(70,1738,'BBM評価用・実機未検証。6 mmナイロンロープの切断可否と切断時間は、接触機構を含めて実測する。','note')
text(2330,1772,'C1～C3：電解コンデンサ。＋極性を守る。','small','end')
s.append('</svg>')
(OUT/'BBM_simultaneous_schematic.svg').write_text('\n'.join(s),encoding='utf-8')
print(OUT/'BBM_simultaneous_schematic.svg')
