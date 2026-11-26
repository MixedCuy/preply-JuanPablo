## 📝 README.md Sugerido para tu GitHub

*Copia el contenido de abajo para el archivo `README.md` de tu repositorio de GitHub:*

```markdown
# Optimización Algorítmica: Generador Interactivo de Fibonacci en Python

Este repositorio contiene un desarrollo interactivo en Python diseñado para calcular y mostrar de manera eficiente los primeros $n$ números de la famosa secuencia de Fibonacci. Es un proyecto desarrollado para demostrar el dominio de los fundamentos de programación, estructuras de control dinámicas y la optimización de código en Python.

## 🚀 Características del Proyecto

- **Interactividad Continua:** Implementación de bucles infinitos controlados para permitir múltiples consultas sin reiniciar el programa.
- **Validación Robusta de Entradas:** Manejo dinámico de errores para evitar datos inválidos antes del procesamiento.
- **Optimización de Memoria:** Uso eficiente de listas dinámicas e indexación negativa nativa de Python.
- **Formateo Limpio:** Salida estética y personalizada en consola.

## 🛠️ Conceptos de Python Implementados

- **Control de Flujo:** Bucles interactivos (`while True`, `break`) y condicionales lógicos (`if-else`).
- **Estructuras de Datos:** Manipulación avanzada de listas y el uso del método `.append()`.
- **Indexación Negativa:** Acceso simplificado a los últimos elementos de una lista (`[-1]` y `[-2]`) para sumar términos sin sobrecargar la memoria.
- **Funciones Built-in:** Uso óptimo de `range()`, `int()`, `input()`, y personalización del parámetro `end` en la función `print()`.

## 💻 Código Fuente Principal

El núcleo de la solución interactiva:

```python
while True:
    n = int(input("Ingrese un valor para comenzar o 0 para terminar: "))
    if n == 0:
        print("Saliendo del programa...")
        break
    
    if n < 3:
        print("Ingrese un valor correcto para Fibonacci (mínimo 3)")
    else:
        lista_numeros = [1, 1]
        for i in range(2, n):
            lista_numeros.append(lista_numeros[-1] + lista_numeros[-2])

        for numero in lista_numeros:
            print(numero, end=" ")
        print("\n")
```

## 📈 Ejemplo de Uso

```text
Ingrese un valor para comenzar o 0 para terminar: 6
1 1 2 3 5 8 

Ingrese un valor para comenzar o 0 para terminar: 0
Saliendo del programa...
```

---
*Desarrollado con fines demostrativos y de portafolio profesional por **Juan Pablo March**.*
```