# Lab 04 · Tabla de área contra CW y corner

Llena cada renglón con lo que imprime `make synth CW=<n> CORNER=<corner>` (parte 3).

- **Celdas**: el número del renglón `cells` del reporte.
- **FF**: la suma de todas las celdas que empiezan con `df` (`dfrtp`, `dfstp`...).
- **Área (µm²)**: el número de `Chip area for module`, con 2 decimales o más.

No cambies las dos primeras columnas: `make tabla` (y `make entrega`) vuelve a sintetizar
cada renglón con **tu** RTL y compara.

| Corner | CW | Celdas | FF | Área (µm²) |
| --- | --- | --- | --- | --- |
| tt | 8 | 44 | 11 | 467.9488 |
| tt | 16 | 78 | 19 | 809.5264 |
| tt | 32 | 142 | 35 | 1493.9328 |
| ss | 8 | 44 | 11 | 467.9488 |
| ff | 8 | 44 | 11 | 467.9488 |

## Qué observas

<!-- 2 o 3 renglones en tus palabras: ¿cuánto crece el área por cada bit de CW?
     ¿qué celdas crecen? ¿qué pasó con el corner? -->

Cada bit de CW agrega unos 43 µm²: un dfrtp más (25 µm²) y la lógica del +1 y de la
comparación con el límite. Los FF pasan de 11 a 19 y a 35: los 3 del estado no cambian y el
resto son los bits de cnt. Con ss y ff el área sale igual: las celdas miden lo mismo en los
tres corners; lo que cambia es qué tan rápido son.
