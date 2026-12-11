# language: es
@CU-05
Característica: Iniciar sesión
  Como usuario registrado
  Quiero iniciar sesión
  Para acceder a las funciones de mi rol

  Antecedentes:
    Dado que existe la cuenta de editor "kimelfe@gmail.com" con contraseña "qJk2l#fH"

  @positivo
  Escenario: Inicio de sesión con credenciales válidas
    Cuando el usuario ingresa "kimelfe@gmail.com" y la contraseña "qJk2l#fH"
    Entonces el sistema inicia la sesión
    Y presenta las funciones del rol "editor"

  @negativo
  Escenario: Inicio de sesión con contraseña incorrecta
    Cuando el usuario ingresa "kimelfe@gmail.com" y la contraseña "incorrecta"
    Entonces el sistema informa "Credenciales incorrectas"
    Y no inicia la sesión

  @positivo
  Escenario: Primer inicio de sesión con la contraseña por defecto
    Dado que la cuenta "kimelfe@gmail.com" conserva la contraseña asignada por defecto
    Cuando el usuario inicia sesión con esa contraseña
    Entonces el sistema exige definir una contraseña propia

  @frontera @pendiente
  Esquema del escenario: Bloqueo por intentos fallidos consecutivos
    Dado que el usuario acumula <intentos> intentos fallidos consecutivos
    Cuando el sistema evalúa el estado de la cuenta
    Entonces la cuenta queda "<estado>"

    Ejemplos:
      | intentos | estado                  |
      | 4        | activa                  |
      | 5        | bloqueada temporalmente |
