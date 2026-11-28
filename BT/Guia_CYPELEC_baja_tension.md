# Guía CYPELEC REBT: instalación de baja tensión del gimnasio (Anejo X)

Programa: **CYPELEC REBT** (CYPE 2027.a), sobre el mismo proyecto de BIMserver.center que IFC Builder y CYPETHERM.
Objetivo: reproducir en CYPELEC la instalación calculada en el Anejo X y exportar sus **listados** y su **esquema unifilar**. Ese esquema sustituye o complementa al plano 019 si se quiere entregar el de CYPE.
Todos los datos de esta guía salen de `BT/calc` (mismos valores que el anejo). Si CYPELEC da diferencias superiores al 5 % en secciones, caídas de tensión o Icc, revisa el dato de entrada antes de cambiar el anejo.

> Esta parte no se ha podido ejecutar desde la sesión en la nube: CYPELEC solo funciona con interfaz gráfica en Windows. Los pasos son manuales y llevan unos 45 minutos.

## 1. Abrir el proyecto
1. Abre CYPELEC REBT > **Archivo > Nuevo**. Nombre: `Teretana_BT`.
2. **Vincular a proyecto BIMserver.center**: el mismo que usaste para IFC Builder (ver `Modelos_CYPE/LEEME - como abrir los modelos.txt`, opción A o B).
3. Importa el **Modelo arquitectónico** (IFC Builder v9). CYPELEC leerá las plantas *Planta baja*, *Nave* y *Cubierta* y los 11 recintos.

## 2. Datos generales (Obra > Datos generales)
| Campo | Valor | Origen |
|---|---|---|
| Normativa | REBT (RD 842/2002) | — |
| Tensión | 400/230 V trifásica, 50 Hz | REBT art. 4 |
| Esquema de conexión a tierra | TT | ITC-BT-08 |
| Tipo de suministro | Local de pública concurrencia | ITC-BT-28 (aforo 119 > 50) |
| Cables | RZ1-K (AS) 0,6/1 kV, Cu, XLPE; L-PCI: SZ1-K (AS+) | ITC-BT-28 apdo. 4 |
| Caída de tensión máx. | DI 1,5 %; alumbrado 3 %; otros usos 5 % | ITC-BT-15, ITC-BT-19 |
| Temperatura ambiente | 40 °C (bandejas bajo cubierta y recinto); 35 °C (plenum) | Supuesto S-BT16 |
| Factor de potencia por defecto | 0,95 | — |
| Icc en el origen (red) | 7,84 kA trifásica en la CGP (CT 630 kVA, ucc 4 %, 150 m Al 240) | Supuesto S-BT11 |
| Resistencia de tierra | 10,11 Ω | Anejo X apdo. 10 |

## 3. Instalación de enlace
- **CGP + medida (CPM)** en la fachada de C/ Hernán Hesse (coord. modelo x = 39,20; y = 84,00). Fusibles gG 160 A.
- **Derivación individual**: 4 × 1 × 70 + TT 35 mm² RZ1-K (AS), unipolares en tubo empotrado (método B1), L = 2,72 m, tubo Ø75 mm.
- **CGMP** en la administración (x = 39,60; y = 84,00), IGA 4P 125 A, Icu 25 kA.

## 4. Cuadros secundarios
| Cuadro | Ubicación (x; y) | Línea de alimentación |
|---|---|---|
| CS-CLIMA | 59,40; 75,70 (recinto exterior) | L-CLIMA: RZ1-K (AS) 4×25 + TT16, método E, L = 29,4 m, 80 A |
| CS-ACS | 39,10; 95,00 (cuarto ACS) | L-ACS: RZ1-K (AS) 5G6, método E, L = 19,3 m, 20 A |
| C-PCI | 39,80; 97,60 (sala de bombas) | L-PCI: SZ1-K (AS+) 5G6, método E, L = 22,2 m, 16 A solo magnético, antes del IGA |

## 5. Circuitos (introducir uno a uno: Cuadro > Añadir circuito)
Introduce para cada circuito la **potencia**, el **cos φ**, la **fase**, el **método de instalación**, la **longitud** (la de la tabla, medida sobre el modelo) y las **protecciones**. Activa los coeficientes ITC-BT-44 (1,8) en los circuitos de alumbrado y ITC-BT-47 (1,25) en los de motor.

| Cuadro | Circ. | Descripción | P (W) | cos φ | Fase | Coef. | Método | kG (circuitos agrupados) | L (m) | Cable | Magnetotérmico | Diferencial |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CGMP | A1 | Alumbrado sala de actividades (5 campanas de 100 W) – línea 1/3 | 500 | 0,95 | L3 | ×1,8 | E | 0,73 | 30,7 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CGMP | A2 | Alumbrado sala de actividades (5 campanas de 100 W) – línea 2/3 | 500 | 0,95 | L1 | ×1,8 | E | 0,73 | 35,7 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CGMP | A3 | Alumbrado sala de actividades (5 campanas de 100 W) – línea 3/3 | 500 | 0,95 | L3 | ×1,8 | E | 0,73 | 50,7 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CGMP | A4 | Alumbrado locales de pública concurrencia (zona de máquinas, acceso, vestuarios, masaje) – línea 4/3 | 333 | 0,95 | L1 | ×1,8 | E | 0,73 | 45,5 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CGMP | A5 | Alumbrado locales de pública concurrencia (zona de máquinas, acceso, vestuarios, masaje) – línea 5/3 | 333 | 0,95 | L2 | ×1,8 | E | 0,73 | 43,7 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CGMP | A6 | Alumbrado locales de pública concurrencia (zona de máquinas, acceso, vestuarios, masaje) – línea 6/3 | 193 | 0,95 | L1 | ×1,8 | E | 0,73 | 41,9 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CGMP | A7 | Alumbrado administración, cuarto de ACS y sala de bombas | 208 | 0,95 | L3 | ×1,8 | E | 0,73 | 35,8 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CGMP | A8 | Alumbrado exterior (fachadas y aparcamiento), reloj astronómico | 150 | 0,95 | L3 | ×1,8 | B2 | 1,00 | 37,8 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CGMP | AE1 | Alumbrado de emergencia – línea 1 (8 aparatos autónomos) | 29 | 0,90 | L1 | — | E | 0,73 | 37,1 | 3G2,5 | 2P 6 A C | 2P 6 A 30 mA clase A |
| CGMP | AE2 | Alumbrado de emergencia – línea 2 (8 aparatos autónomos) | 28 | 0,90 | L1 | — | E | 0,73 | 41,4 | 3G2,5 | 2P 6 A C | 2P 6 A 30 mA clase A |
| CGMP | AE3 | Alumbrado de emergencia – línea 3 (9 aparatos autónomos) | 29 | 0,90 | L2 | — | E | 0,73 | 37,8 | 3G2,5 | 2P 6 A C | 2P 6 A 30 mA clase A |
| CGMP | AE4 | Alumbrado de emergencia – línea 4 (7 aparatos autónomos) | 22 | 0,90 | L2 | — | E | 0,73 | 26,7 | 3G2,5 | 2P 6 A C | 2P 6 A 30 mA clase A |
| CGMP | F1 | Tomas de uso general sala de actividades (8 × 2P+T 16 A, h = 1,20 m) | 2.000 | 0,95 | L3 | — | E | 0,73 | 67,2 | 3G4 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CGMP | F2 | Equipo de sonido, megafonía y pantallas de la sala | 1.500 | 0,95 | L2 | — | B1 | 0,70 | 28,4 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CGMP | F3 | Cinta de correr 1 (zona de máquinas), toma dedicada 2P+T 16 A | 2.200 | 0,90 | L3 | ×1,25 motor | E | 0,73 | 54,8 | 3G4 | 2P 16 A C | 2P 25 A 30 mA clase A-SI |
| CGMP | F4 | Cinta de correr 2 (zona de máquinas), toma dedicada 2P+T 16 A | 2.200 | 0,90 | L3 | ×1,25 motor | E | 0,73 | 53,2 | 3G4 | 2P 16 A C | 2P 25 A 30 mA clase A-SI |
| CGMP | F5 | Cinta de correr 3 (zona de máquinas), toma dedicada 2P+T 16 A | 2.200 | 0,90 | L1 | ×1,25 motor | E | 0,73 | 51,6 | 3G4 | 2P 16 A C | 2P 25 A 30 mA clase A-SI |
| CGMP | F6 | Cinta de correr 4 (zona de máquinas), toma dedicada 2P+T 16 A | 2.200 | 0,90 | L2 | ×1,25 motor | E | 0,73 | 50,0 | 3G4 | 2P 16 A C | 2P 25 A 30 mA clase A-SI |
| CGMP | F7 | Tomas zona de máquinas (pantallas y consolas, 4 × 2P+T 16 A) | 1.000 | 0,95 | L3 | — | E | 0,73 | 53,4 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CGMP | F8 | Recepción: puesto de trabajo, TPV y control de accesos | 1.200 | 0,95 | L2 | — | B1 | 0,70 | 10,6 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CGMP | F9 | Administración: 2 puestos de trabajo, impresora y armario de comunicaciones | 2.000 | 0,95 | L1 | — | B1 | 0,70 | 8,3 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CGMP | F10 | Box de masaje: camilla eléctrica y tomas | 1.000 | 0,95 | L1 | — | B1 | 0,70 | 13,8 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CGMP | F11 | Vestuario masculino: 2 secadores de pared y tomas (fuera de los volúmenes 0-2, ITC-BT-27) | 2.400 | 1,00 | L1 | — | E | 0,73 | 18,1 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CGMP | F12 | Vestuario femenino: 2 secadores de pared y tomas (fuera de los volúmenes 0-2, ITC-BT-27) | 2.400 | 1,00 | L2 | — | E | 0,73 | 29,8 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CGMP | F13 | Tomas de servicio: cuarto de ACS, sala de bombas y recibidor (2P+T 16 A IP55) | 1.000 | 0,95 | L2 | — | E | 0,73 | 24,3 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CS-CLIMA | C1 | Unidad exterior VRF-A (40 kW frío), compresor inverter | 14.500 | 0,95 | L1-L2-L3 | ×1,25 motor | B2 | 1,00 | 5,2 | 5G6 | 4P 32 A C | 4P 40 A 100 mA clase B |
| CS-CLIMA | C2 | Unidad exterior VRF-B (40 kW frío), compresor inverter | 14.500 | 0,95 | L1-L2-L3 | ×1,25 motor | B2 | 1,00 | 4,1 | 5G6 | 4P 32 A C | 4P 40 A 100 mA clase B |
| CS-CLIMA | C3 | Split de conductos SP-ZM (10,0 kW) – unidad exterior | 3.600 | 0,95 | L1-L2-L3 | ×1,25 motor | B2 | 1,00 | 3,2 | 5G2,5 | 4P 10 A C | 4P 25 A 100 mA clase B |
| CS-CLIMA | C4 | Multi-split MS-1 (8,0 kW) – unidad exterior (alimenta sus 3 UI) | 2.800 | 0,95 | L1 | ×1,25 motor | B2 | 1,00 | 8,4 | 3G2,5 | 2P 20 A C | 2P 25 A 30 mA clase A-SI |
| CS-CLIMA | C5 | Multi-split MS-2 (6,8 kW) – unidad exterior (alimenta sus 2 UI) | 2.400 | 0,95 | L2 | ×1,25 motor | B2 | 1,00 | 7,2 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CS-CLIMA | C6 | UTA-01: 2 ventiladores EC de 2,2 kW | 4.400 | 0,95 | L1-L2-L3 | ×1,25 motor | B2 | 1,00 | 6,8 | 5G2,5 | 4P 10 A C | 4P 25 A 100 mA clase B |
| CS-CLIMA | C7 | Unidades interiores UI-1 y UI-3 de la sala (0,45 kW c/u) | 900 | 0,95 | L3 | ×1,25 motor | E | 0,73 | 28,8 | 3G2,5 | 2P 6 A C | 2P 6 A 30 mA clase A-SI |
| CS-CLIMA | C8 | Unidades interiores UI-2 y UI-4 de la sala (0,45 kW c/u) | 900 | 0,95 | L3 | ×1,25 motor | E | 0,73 | 20,5 | 3G2,5 | 2P 6 A C | 2P 6 A 30 mA clase A-SI |
| CS-CLIMA | C9 | Control centralizado, sondas de CO₂ y compuertas motorizadas | 300 | 0,90 | L2 | — | B2 | 1,00 | 0,4 | 3G2,5 | 2P 10 A C | 2P 10 A 30 mA clase A |
| CS-CLIMA | C10 | Toma de servicio IP65 y proyector del recinto exterior | 1.030 | 0,95 | L3 | — | B2 | 1,00 | 12,1 | 3G2,5 | 2P 16 A C | 2P 16 A 30 mA clase A-SI |
| CS-ACS | T1 | Termo eléctrico ACS-1 (500 l, 3 × 2 kW), contactor y programador | 6.000 | 1,00 | L1-L2-L3 | — | B2 | 0,70 | 3,3 | 5G2,5 | 4P 10 A C | 4P 25 A 30 mA clase A |
| CS-ACS | T2 | Termo eléctrico ACS-2 (500 l, 3 × 2 kW), contactor y programador | 6.000 | 1,00 | L1-L2-L3 | — | B2 | 0,70 | 3,4 | 5G2,5 | 4P 10 A C | 4P 25 A 30 mA clase A |
| CS-ACS | T3 | Circuladores de retorno de ACS (2 × 25 W) y reloj programador | 50 | 0,85 | L1 | ×1,25 motor | B2 | 0,70 | 3,1 | 3G2,5 | 2P 6 A C | 2P 6 A 30 mA clase A-SI |
| C-PCI | P1 | Bomba principal contra incendios 4,0 kW (arranque estrella-triángulo) | 4.651 | 0,84 | L1-L2-L3 | ×1,25 motor | B2 | 0,80 | 4,4 | 5G2,5 | 4P 10 A D | Cuadro del fabricante del grupo (UNE 23500) |
| C-PCI | P2 | Bomba jockey 0,75 kW (arranque directo) | 962 | 0,78 | L1-L2-L3 | ×1,25 motor | B2 | 0,80 | 5,2 | 5G2,5 | 4P 6 A C | Cuadro del fabricante del grupo (UNE 23500) |

Valores de control que debe dar CYPELEC (tolerancia ±5 %):
- I_b del IGA: 116,4 A; potencia simultánea de cálculo: 77,68 kW.
- Icc3 en el CGMP: 7,68 kA; en CS-CLIMA: 4,87 kA.
- Caída de tensión máxima: F3 (cinta 1) 2,85 % desde el CGMP.

CYPELEC aplica su propio coeficiente de simultaneidad por cuadro. Para el CGMP introduce los de la tabla de previsión del anejo: 0,50 en tomas de uso general y 0,75 en cintas, o fija Ks = 1 y compara solo los circuitos.

## 6. Recintos y receptores sobre el modelo (opcional, para la medición)
Coloca los receptores en su recinto con las coordenadas de los planos 015 y 016 (son las del modelo IFC). Las campanas de la sala van a +5,20 m, las UI a +4,50 m y el resto en el falso techo a +2,50 m.

## 7. Cálculo y exportación
1. **Calcular** (F5). Revisa los avisos en *Comprobaciones*.
2. **Listados > Justificación de cálculo**, **Comprobaciones** y **Mediciones** → exporta en PDF a `BT/Listados_CYPELEC/`.
3. **Planos > Esquema unifilar** → exporta en DXF/DWG y PDF a `BT/Listados_CYPELEC/` (formato A2 o A3, con el cajetín de los planos del proyecto si se usa una plantilla).
4. Publica el modelo en BIMserver.center (Compartir).
5. Avisa para incorporar los listados al Anejo X (apdo. 16, párrafo marcado en amarillo) y quitar la marca.
