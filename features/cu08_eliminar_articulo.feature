# language: es
@CU-08
Característica: Eliminar artículo
  Como editor
  Quiero eliminar definitivamente un artículo existente
  Para depurar la base de conocimiento

  Antecedentes:
    Dado que el editor "kimelfe@gmail.com" tiene una sesión activa
    Y que existe el artículo "mapu"

  @positivo
  Escenario: Eliminación confirmada de un artículo existente
    Cuando el editor selecciona eliminar el artículo "mapu" y confirma
    Entonces el artículo "mapu" se borra definitivamente
    Y deja de estar disponible en el sitio público

  @negativo
  Escenario: Intento de eliminación sin confirmación
    Cuando el editor solicita eliminar el artículo "mapu" sin confirmar
    Entonces el sistema rechaza la eliminación sin confirmación
    Y el artículo "mapu" sigue disponible en el sitio público

  @negativo
  Escenario: Eliminación de un artículo ya eliminado por otro editor
    Dado que otro editor ya eliminó el artículo "mapu"
    Cuando el editor selecciona eliminar el artículo "mapu" y confirma
    Entonces el sistema informa "El artículo ya fue eliminado"
