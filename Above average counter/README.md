# Documentación: Contador de Números por Encima del Promedio

Este documento describe paso a paso el funcionamiento de un script en Python diseñado para recibir una lista de números enteros, calcular su promedio y contar cuántos de ellos son estrictamente mayores a dicho promedio.

---

## Código Fuente Documentado

```python
# Leer la cantidad total de números que se van a ingresar (ejemplo: n = 5)
n = int(input())
# Inicializar una lista vacía donde se almacenarán los números ingresados
numbers = []

# Repetir el bloque interno 'n' veces para recolectar cada número
for i in range(n):
    # Leer un número entero desde la entrada y agregarlo al final de la lista (ej. [] -> [10] -> [10, 20] -> ...)
    numbers.append(int(input()))
 
# Calcular el promedio y contar cuántos elementos superan ese valor
# Ejemplo de referencia de lista: numbers = [10, 20, 30, 40, 50]

# Obtener la cantidad total de elementos almacenados en la lista
cantidad_n = len(numbers)
# Inicializar el acumulador en 0 para sumar todos los números
suma_total = 0

# Recorrer cada número de la lista para acumular la suma total
for n in numbers:
    suma_total = suma_total + n

# Calcular el promedio dividiendo la suma total entre la cantidad de elementos
promedio = suma_total / cantidad_n

# Inicializar el contador en 0 para registrar los números mayores al promedio
contador = 0

# Evaluar cada número de la lista frente al promedio calculado
for n in numbers:
    # Verificar si el número actual es estrictamente mayor que el promedio
    if n > promedio:
        # Incrementar el contador en 1 si se cumple la condición
        contador = contador + 1

# Mostrar en pantalla el resultado final con la cantidad de números por encima del promedio
print(f"Above average: {contador}")
```

---

## Explicación Paso a Paso

### 1. Lectura de la cantidad de datos
* Se solicita al usuario un número entero mediante `input()` y se convierte con `int()`.
* Este valor se guarda en la variable `n`, la cual indica cuántos números se ingresarán a continuación (por ejemplo, `5`).

### 2. Inicialización y llenado de la lista
* Se crea una lista vacía llamada `numbers = []`.
* Mediante un bucle `for i in range(n):`, el programa repite el proceso exactamente `n` veces.
* En cada iteración, lee un nuevo número entero y lo añade al final de la lista usando `.append()`.

### 3. Obtención del total y suma de elementos
* `cantidad_n = len(numbers)` obtiene la cantidad exacta de elementos almacenados en la lista.
* Se inicializa un acumulador `suma_total = 0`.
* Con el bucle `for n in numbers:`, se recorre cada elemento y se va sumando al acumulador (`suma_total = suma_total + n`).

### 4. Cálculo del promedio
* Se divide la suma acumulada entre la cantidad total de elementos:
  $$\text{promedio} = \frac{\text{suma\_total}}{\text{cantidad\_n}}$$
* El resultado se almacena en la variable `promedio`.

### 5. Conteo de valores por encima del promedio
* Se inicializa `contador = 0`.
* Se vuelve a recorrer la lista con `for n in numbers:`.
* En cada paso, se evalúa la condición `if n > promedio:`.
* Si el número actual es estrictamente mayor que el promedio, se suma `1` a `contador`.

### 6. Salida del resultado
* Finalmente, se imprime el mensaje formateado usando una *f-string*: `Above average: {contador}`.

---

## Notas Técnicas

* **Reutilización de la variable `n`:** Al principio, `n` almacena la cantidad de entradas. Más adelante, en los bucles `for n in numbers:`, Python reutiliza el nombre `n` para referirse a cada elemento individual de la lista.
* **Caso borde (`n = 0`):** Si el usuario ingresa `0` como cantidad de números, `cantidad_n` será `0` y la operación de división lanzará un error `ZeroDivisionError`.
