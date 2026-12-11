# language: es
@CU-01
Característica: Consultar un artículo
  Como usuario anónimo
  Quiero consultar un artículo específico del índice
  Para conocer su contenido

  Antecedentes:
    Dado que el sitio público se encuentra disponible

  @positivo
  Escenario: Consulta de un artículo existente
    Dado que existe el artículo con URL "mapu"
    Cuando el usuario solicita el artículo "mapu"
    Entonces el sistema presenta el contenido del artículo "mapu"
    Y presenta los recursos multimedia asociados al artículo

  @negativo
  Escenario: Consulta de un artículo inexistente
    Dado que no existe un artículo con URL "xyz"
    Cuando el usuario solicita el artículo "xyz"
    Entonces el sistema informa "El artículo no existe"

  @positivo
  Escenario: Consulta de una URL compartida por varios artículos
    Dado que existen dos artículos distintos con URL "mapu"
    Cuando el usuario solicita la URL "mapu"
    Entonces el sistema presenta el listado de los artículos asociados a "mapu"
    Y al seleccionar uno de ellos presenta su contenido

  @frontera
  Escenario: Consulta de un artículo con caracteres propios del mapudungun
    Dado que existe el artículo con URL "rüpü"
    Cuando el usuario solicita el artículo "rüpü"
    Entonces el sistema presenta el artículo "rüpü" sin alterar sus caracteres
