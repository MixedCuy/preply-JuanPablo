# Conversor de Decimal a Binario

Este proyecto contiene un script en Python diseñado para convertir números enteros decimales no negativos a su representación binaria utilizando el método clásico de divisiones sucesivas.

## Características
- Conversión manual sin utilizar funciones integradas como `bin()`.
- Manejo de entradas del usuario y validación de errores.
- Documentación clara y estructura limpia.

## Algoritmo
El método de **divisiones sucesivas por 2** funciona de la siguiente manera:
1. Divide el número decimal entre 2.
2. Guarda el residuo (0 o 1).
3. Actualiza el número con el cociente entero de la división.
4. Repite hasta que el número sea 0.
5. Invierte los residuos obtenidos para formar la representación binaria final.

## Uso
Para ejecutar el convertidor, simplemente corre el script de Python y sigue las instrucciones en pantalla:
```bash
python convertidor.py
```

## Autores
- **Desarrollado por:** Juan Pablo March
- **Fecha:** 03 de diciembre de 2026
"""