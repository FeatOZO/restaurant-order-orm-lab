class DomainError(Exception):
    """Ошибка заказа с машинным кодом и сообщением для пользователя."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class NotFound(DomainError):
    pass


class InvalidOrder(DomainError):
    pass


class OrderConflict(DomainError):
    pass
