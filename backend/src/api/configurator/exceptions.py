from src.exceptions import BusinessRuleError, NotFoundError


class ConfigurationNotFoundError(NotFoundError):
    code = "configuration_not_found"
    message = "Конфигурация не найдена"


class InvalidConfigurationError(BusinessRuleError):
    code = "invalid_configuration"
    message = "Конфигурация неполная или содержит несовместимые комплектующие"
