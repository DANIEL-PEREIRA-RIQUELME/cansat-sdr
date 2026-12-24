<div align="justify">

# Tiras de pines y jumpers (2,54 mm)

Conectores de paso 2,54 mm (0,1"): las tiras macho tienen agujas y las hembra, alvéolos que las reciben. Las macho se parten por la muesca entre pines; las hembra se cortan perdiendo un contacto, de modo que un conector de 6 consume 7 posiciones. Un *jumper* es un puente que une dos pines macho contiguos y cambia una conexión sin soldar.

| Tira macho | Tira hembra | Jumper |
|:-:|:-:|:-:|
| ![tira macho](imagen_datasheet_tira_macho.png) | ![tira hembra](imagen_datasheet_tira_hembra.png) | ![jumper](imagen_datasheet_jumper.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Paso | 2,54 mm |
| Altura de la tira hembra | ≈ 8,5 mm |
| Jumper | 2 vías, 2,54 mm |

## Uso en el kit

Las tiras hembra forman el zócalo del Pro Mini (`SH1`: 12 + 12 + 6 + 2 contactos) y los conectores de la placa redonda (`P1`, `J_BMP280`, `MPU_6050`, `SD_ADAPTER1`); las tiras macho se sueldan al Pro Mini, al GY-BMP280 y al GY-521, y forman la entrada de batería `J1`. La placa redonda necesita en total unos 58 contactos hembra. Una tira hembra de 6 sin soldar, intercalada en `P1`, eleva el FT232RL por encima del zócalo. Los jumpers corresponden a la huella `D7`/`D6` de la placa cuadrada, que la estación no usa. Detalle del patillaje y las interconexiones en la [guía](../../guia/guia_3D.pdf) (Apéndice A).

## Documentación

| Archivo | Contenido |
|---|---|
| [Tira_pines_macho_2.54_ref.pdf](Tira_pines_macho_2.54_ref.pdf) | tira macho 2,54 mm (Rapid 02-7670, equivalente de referencia) |
| [Tira_pines_hembra_2.54_ref.pdf](Tira_pines_hembra_2.54_ref.pdf) | tira hembra 2,54 mm (Rapid 02-6972, equivalente de referencia) |
| [Jumper_2.54_ref.pdf](Jumper_2.54_ref.pdf) | jumper 2 vías (Multicomp Pro SPC20479, equivalente de referencia) |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | origen de cada documento |

</div>
