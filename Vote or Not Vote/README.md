# Documentación: Verificador de Edad para Votar

Este documento describe paso a paso el funcionamiento de un script en Python diseñado para leer el nombre y la edad de una persona, y determinar si cumple con la edad mínima para votar ($18$ años).

## Código Fuente Documentado

```python
# Leer el nombre del usuario y eliminar espacios en blanco innecesarios al inicio y al final
name = input().strip()
# Leer la edad del usuario y convertir el texto ingresado a un número entero
age = int(input())

# Verificar si la edad cumple con la mayoría de edad (18 años o más) y mostrar el resultado
if age >= 18:
    # Si la edad es mayor o igual a 18, imprimir que la persona puede votar
    print(f"{name} can vote")
elif age < 18:
    # Si la edad es menor a 18, imprimir que la persona aún no puede votar
    print(f"{name} cannot vote")
```

## Explicación Paso a Paso

### 1. Lectura y limpieza del nombre
* Se solicita al usuario una cadena de texto mediante `input()`.
* El método `.strip()` elimina automáticamente cualquier espacio o salto de línea accidental al principio o al final del nombre ingresado.
* El resultado se almacena en la variable `name`.

### 2. Lectura y conversión de la edad
* Se lee la segunda entrada con `input()`.
* Se convierte a número entero usando `int()` para poder realizar comparaciones matemáticas.
* El valor se guarda en la variable `age`.

### 3. Evaluación de la condición (`if` / `elif`)
* El programa evalúa la primera condición: `if age >= 18:`. Si es verdadera, ejecuta el mensaje indicando que la persona puede votar (`{name} can vote`).
* Si la primera condición no se cumple, evalúa la segunda: `elif age < 18:`. Si es verdadera, imprime el mensaje indicando que no puede votar (`{name} cannot vote`).

## Notas Técnicas
* **Uso de `f-strings`:** Las cadenas con el prefijo `f` (`f"{name} can vote"`) permiten insertar directamente el valor de la variable `name` dentro del texto de salida.
* **Validación de entrada:** Si el usuario ingresa un texto que no sea un número válido para la edad (por ejemplo, `"dieciocho"`), la función `int()` lanzará un error `ValueError`.