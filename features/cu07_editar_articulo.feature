# language: es
@CU-07
Característica: Editar artículo
  Como editor
  Quiero editar un artículo
  Para corregirlo o complementarlo

  Antecedentes:
    Dado que el editor "kimelfe@gmail.com" tiene una sesión activa
    Y que existe el artículo "mapu"

  @positivo
  Escenario: Edición exitosa de un artículo
    Cuando el editor modifica el contenido de "mapu" y confirma
    Entonces el sistema guarda los cambios
    Y el sitio público presenta el contenido actualizado de "mapu"

  @negativo
  Escenario: Edición de un artículo eliminado por otro editor
    Dado que otro editor eliminó el artículo "mapu" durante la edición
    Cuando el editor confirma los cambios
    Entonces el sistema informa que el artículo fue eliminado
    Y no guarda los cambios

  @frontera
  Escenario: Edición concurrente del mismo artículo
    Dado que otro editor guardó cambios en "mapu" durante la edición
    Cuando el editor confirma sus cambios
    Entonces el sistema presenta los cambios más recientes antes de guardar
    Y no sobrescribe los cambios del otro editor sin confirmación
