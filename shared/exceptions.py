"""Excepciones de dominio compartidas entre servicios y repositorios."""


class DomainError(Exception):
    """Excepción base de reglas de negocio del sistema."""


class ArticleNotFoundError(DomainError):
    """Se lanza cuando el artículo solicitado no existe."""


class ConcurrentModificationError(DomainError):
    """Se lanza cuando otro editor modificó el artículo previamente."""

    def __init__(self, message: str, latest_article=None):
        super().__init__(message)
        self.latest_article = latest_article


class ValidationError(DomainError):
    """Se lanza cuando los datos de entrada no cumplen las validaciones."""

    def __init__(self, message: str, field_errors=None):
        super().__init__(message)
        self.field_errors = field_errors or {}


class AuthenticationError(DomainError):
    """Se lanza cuando las credenciales proporcionadas son inválidas."""


class AccountLockedError(DomainError):
    """Se lanza cuando una cuenta o IP supera intentos fallidos."""


class PasswordChangeRequiredError(DomainError):
    """Se lanza cuando el usuario conserva la contraseña por defecto."""

    def __init__(self, message: str, user=None):
        super().__init__(message)
        self.user = user


class AuthorizationError(DomainError):
    """Se lanza cuando el rol del usuario no tiene permisos suficientes."""


class PublicationError(DomainError):
    """Se lanza cuando falla la generación de la página publicada."""
