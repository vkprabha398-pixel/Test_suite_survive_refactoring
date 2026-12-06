class OrderDomainError(Exception):
    """Base exception for order domain errors."""
    pass

class ResourceNotFoundError(OrderDomainError):
    pass

class InsufficientStockError(OrderDomainError):
    pass

class InvalidPromoCodeError(OrderDomainError):
    pass

class InvalidOrderStatusTransitionError(OrderDomainError):
    pass

class ValidationRuleError(OrderDomainError):
    pass
