# Comparación de cargas: CYPETHERM (versión v11) frente al Dictamen V8, Anejo IX

Fuente CYPE: `CYPETHERM_Cargas_termicas_por_zona_v11.pdf`. Método RTSM de ASHRAE.
Datos del cálculo:
- Clima de Málaga con los datos de julio del IDAE: 35,2 °C seca, 22,1 °C húmeda y 14,7 K de oscilación.
- Invierno 4,4 °C; terreno 18,5 °C.
- Recuperador del 75 %.
- Ventanas del proyecto: U 2,30 W/m²K, g 0,55.

Fuente del Dictamen: tabla 77 (refrigeración) y tabla 78 (calefacción).
En el modelo, la recepción forma parte del recinto de la sala, así que se compara con la suma "sala + recepción" del Dictamen.
**⚠ = diferencia mayor que ±15 %.** La misma comparación está en la tabla 78 bis del Word V8. La explicación está en el apartado 15.10 del anejo.

## Refrigeración (carga máxima simultánea, kW)

| Zona | CYPETHERM | Tabla 77 | Diferencia |
|---|---|---|---|
| Sala de actividades + recepción | 67,50 | 67,70 | −0,3 % |
| Zona de máquinas | 8,33 | 7,41 | +12,4 % |
| Administración | 1,63 | 1,47 | +10,9 % |
| Box de masaje | 1,16 | 0,86 | **+34,9 % ⚠** |
| Vestuario masculino | 2,73 | 2,60 | +5,0 % |
| Vestuario femenino | 2,87 | 2,61 | +10,0 % |
| **Total** | **84,22** | **82,64** | **+1,9 %** |

## Calefacción (kW)

| Zona | CYPETHERM | Tabla 78 | Diferencia |
|---|---|---|---|
| Sala de actividades + recepción | 22,74 | 17,70 | **+28,5 % ⚠** |
| Zona de máquinas | 3,13 | 1,07 | **+193 % ⚠** |
| Administración | 0,95 | 0,42 | **+126 % ⚠** |
| Box de masaje | 1,12 | 0,67 | **+67 % ⚠** |
| Vestuario masculino | 2,19 | 1,20 | **+83 % ⚠** |
| Vestuario femenino | 2,32 | 1,20 | **+93 % ⚠** |
| **Total** | **32,45** | **22,26** | **+45,8 % ⚠** |

## Lectura

- **Refrigeración.** Los dos cálculos coinciden: +1,9 % en total y −0,3 % en la sala, que supone el 80 % de la carga. El box de masaje difiere en +0,3 kW por el sol que entra por la ventana V4.
- **Calefacción.** El modelo da más carga que el cálculo manual por tres motivos:
  - incluye los puentes térmicos (14 % del coeficiente K);
  - incluye el volumen superior;
  - incluye la transmisión entre locales a distinta temperatura.
- **Equipos.** Se dimensiona con la mayor carga de cada zona: 84,2 kW de frío (modelo) y 32,5 kW de calor según el modelo. Los equipos instalados (104,8 kW de frío y 118,5 kW de calor) cubren las dos cargas. Ver la tabla de comprobación de equipos en el apartado 15.10 del anejo.

## Datos del modelo

Cada dato se justifica en el apartado 15.9 del anejo.
- **Verano:** 25 °C y 55 % en todos los recintos.
- **Invierno:**
  - 19 °C en la sala (con la recepción) y en la zona de máquinas;
  - 21 °C en la administración;
  - 23 °C en el masaje y los vestuarios.
- **Personas (ASHRAE Fundamentals, cap. 18, tabla 1):**
  - Sala + recepción: 80 personas equivalentes con 191,4 / 279,3 W.
  - Zona de máquinas: 10 personas con 210 / 315 W.
  - Administración y masaje: 2 personas con 75 / 55 W.
  - Vestuarios: 1 persona cada 3 m², con 75 / 55 W.
- **Iluminación (tabla 68):** 8 W/m² en la sala y las máquinas, 7 W/m² en la administración y 6 W/m² en el resto.
- **Equipos:**
  - 8 W/m² en la sala y las máquinas (supuesto S2);
  - 21,5 W/m² en la administración (ASHRAE, densidad de oficina "pesada");
  - sin equipos en el masaje ni en los vestuarios.
- **Aire exterior:** el de las tablas 71 y 72, con el recuperador del 75 %.

