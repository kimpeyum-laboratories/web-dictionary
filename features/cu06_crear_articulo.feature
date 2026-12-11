# language: es
@CU-06
Característica: Crear artículo
  Como editor
  Quiero crear un artículo
  Para construir la base de conocimiento

  Antecedentes:
    Dado que el editor "kimelfe@gmail.com" tiene una sesión activa

  @positivo
  Escenario: Creación de un artículo con datos válidos
    Cuando el editor selecciona crear artículo
    Entonces el sistema presenta el formulario de edición del artículo
    Cuando el editor completa la URL "mapu", el tipo y el contenido, y confirma
    Entonces el sistema registra el artículo "mapu" con un identificador único

  @negativo
  Escenario: Creación con datos incompletos
    Cuando el editor confirma la creación sin indicar la URL
    Entonces el sistema informa los campos con error
    Y no registra el artículo

  @negativo
  Escenario: Creación con la sesión expirada
    Dado que la sesión del editor expiró
    Cuando el editor confirma la creación del artículo "mapu"
    Entonces el sistema no registra el artículo
    Y solicita iniciar sesión nuevamente

  @frontera
  Escenario: Contenido con caracteres propios del mapudungun
    Cuando el editor crea el artículo "rüpü" con el contenido "ñuke, trarilongko"
    Entonces el artículo "rüpü" conserva exactamente el contenido "ñuke, trarilongko"
