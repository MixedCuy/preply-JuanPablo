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

# Calcular el promedio dividiendo la suma total entre la cantidad de elementos (ejemplo ilustrativo: 140 / 5 -> 28)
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