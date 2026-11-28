# Guía para sacar los listados de CYPE: climatización del gimnasio

Instalado en este PC: **CYPE 2027.a**, con IFC Builder, CYPETHERM (HVAC/cargas) y CYPETHERM HE Plus (CTE 2019).
Son programas Open BIM que trabajan sobre un proyecto de **BIMserver.center**. Necesitas una cuenta gratuita en bimserver.center y estar conectado.

## Flujo de trabajo (orden recomendado)

1. **IFC Builder: geometría**
   - Crea un proyecto nuevo en BIMserver.center, por ejemplo "Teretana Gimnasio".
   - Importa como plantilla el DXF `Planos Ref PI OT 26-27 V22 - Instalaciones.dxf` (planta 002) y ajusta la escala para que la fachada de C/ Esteban Salazar Chapela mida unos 33,5 m.
   - Planta baja con cota 0,00. Dibuja los muros de fachada (h ≈ 6,40 m de media; 5,90 m en alero y 6,90 m en cumbrera) y la cubierta.
   - Dibuja el bloque interior (tabiques de 3,40 m y forjado a +3,40 m) y los recintos: sala, zona de máquinas, recepción, recibidor, administración, masaje, VH, VM, ACS y sala de bombas.
   - Ventanas: V1 1,50×1,00 con alféizar a 3,50 m (2 en SSO y 3 en NNE); V2 0,80×0,50 a 1,90 m (vestuarios); V3, V4 y V5 según la tabla 25 del Dictamen.
   - Orientación: la fachada a Salazar Chapela mira al **SSO (≈ 207°)**, la de Hernán Hesse al **SE (≈ 130°)** y la trasera al **NNE**.
   - Exporta el modelo al proyecto BIMserver.center.

2. **CYPETHERM HE Plus: DB-HE 0 y HE 1 (cambio de uso)**
   - Importa el modelo y define los cerramientos:

| Elemento | Composición | U (W/m²K) |
|---|---|---|
| Fachada | Enfoscado 15 mm + bloque de hormigón celular 200 mm (λ 0,13) | 0,58 |
| Cubierta | Panel sándwich PUR/PIR 50 mm (λ 0,023) | 0,43 |
| Ventanas | Vidrio laminar 4+4, marco metálico fijo, g = 0,78 | 5,70 |
| Puertas | Chapa de acero de 3 mm | 5,80 |
| Solera | Hormigón sin aislar sobre el terreno | ≈ 0,45 |

   - Localidad: Málaga, zona **A3**. Uso: terciario, pública concurrencia, intensidad alta, 16 h.
   - Resultado esperado: las ventanas **no cumplen** el Ulim de 2,70 de la zona A. Exporta el listado de justificación y pégalo en el hueco del apartado 14 del Anejo IX.

3. **CYPETHERM HVAC (cargas térmicas)**
   - Importa el mismo modelo. Zonas y datos (tablas 69, 71 y 76 a 78 del Anejo IX):

| Recinto | S (m²) | Personas | Actividad | Ti verano / invierno | Aire exterior (l/s) |
|---|---|---|---|---|---|
| Sala de actividades | 427,01 | 86 (simult. 0,8) | Deporte (210 S / 315 L W) | 25 / 19 °C | 1.864 |
| Zona de máquinas | 57,02 | 12 (0,8) | Deporte | 25 / 19 °C | 260 |
| Recepción | 20,11 | 11 | De pie, actividad ligera | 25 / 21 °C | 96 (+61 del recibidor) |
| Administración | 13,71 | 2 | Oficina | 25 / 21 °C | 25 |
| Box de masaje | 13,62 | 2 | Trabajo ligero / reposo | 25 / 23 °C | 28 |
| Vestuario masc. / fem. | 34,07 / 35,83 | 12 | De pie | 25 / 23 °C | 100 de impulsión; extracción 237 / 249 |

   - Iluminación: 8 W/m² en la sala y la zona de máquinas, 7 W/m² en oficinas y 6 W/m² en el resto. Equipos: 8 W/m² en la sala.
   - Recuperador: 75 %. Humedad interior en verano: 55 %.
   - Listados a exportar: *Resumen de cargas por recinto*, *Hipótesis de cálculo* y *Justificación RITE*. Van a los huecos de los apartados 6.3 y 14.
   - Si los resultados difieren más de un 10–15 % de las tablas 76 a 78 del anejo, avísame y reajusto los equipos.

4. **Planos 012–014**: exporta desde el programa (o dibújalos en CAD) la planta de conductos y equipos, el esquema de principio y el recinto exterior.

## Dónde está cada cosa
- Documento con el anejo: `E01_PI_OT_C1_26 - Dictamen Tecnico V7 (con Anejo IX climatizacion).docx` (Anejo IX, págs. 75–90).
- Originales sin tocar: carpeta `_BACKUP_ORIGINALES_2026-11-26`.
