# language: es
@CU-02
Característica: Buscar artículos
  Como usuario anónimo
  Quiero buscar artículos mediante palabras clave o coincidencias parciales
  Para encontrar contenido específico

  Antecedentes:
    Dado que existen los artículos "mapudungun", "mapun" y "mapuche"

  @positivo
  Escenario: Búsqueda con coincidencias parciales
    Cuando el usuario busca "mapu"
    Entonces el sistema presenta un listado con "mapudungun", "mapun" y "mapuche"

  @negativo
  Escenario: Búsqueda sin coincidencias
    Cuando el usuario busca "zzz"
    Entonces el sistema informa "No hubo coincidencias para 'zzz'"

  @frontera
  Esquema del escenario: Patrón en el límite de la coincidencia
    Cuando el usuario busca "<patrón>"
    Entonces el listado contiene <cantidad> artículos

    Ejemplos:
      | patrón   | cantidad |
      | mapuche  | 1        |
      | mapuchee | 0        |

  @frontera
  Escenario: Búsqueda sin tildes ni diéresis
    Dado que existe el artículo "rüpü"
    Cuando el usuario busca "rupu"
    Entonces el listado contiene el artículo "rüpü"
