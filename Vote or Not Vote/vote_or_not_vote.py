# Leer el nombre del usuario desde la entrada y eliminar espacios en blanco al inicio y al final
name = input().strip()

# Leer la edad del usuario desde la entrada y convertirla a un número entero
age = int(input())

# Evaluar si la edad cumple con el requisito mínimo para votar (18 años o más)
if age >= 18:
    # Mostrar mensaje indicando que la persona sí puede votar
    print(f"{name} can vote")
# Evaluar el caso contrario: si la edad es estrictamente menor a 18 años
elif age < 18:
    # Mostrar mensaje indicando que la persona aún no puede votar
    print(f"{name} cannot vote")