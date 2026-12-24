from src.exceptions import AlreadyExistsError, BusinessRuleError, ConflictError


class CategorySlugExistsError(AlreadyExistsError):
    code = "category_slug_exists"
    message = "Категория с таким slug уже существует"


class SystemCategoryError(BusinessRuleError):
    code = "system_category"
    message = "Код системной категории используется при проверке совместимости"


class CategoryInUseError(ConflictError):
    code = "category_in_use"
    message = "В категории есть комплектующие — удалите или перенесите их"


class ComponentSkuExistsError(AlreadyExistsError):
    code = "component_sku_exists"
    message = "Комплектующая с таким артикулом уже существует"


class ComponentInUseError(ConflictError):
    code = "component_in_use"
    message = "Комплектующая входит в сборки — вместо удаления скройте её (is_active=false)"


class NegativeStockError(BusinessRuleError):
    code = "negative_stock"
    message = "Остаток на складе не может стать отрицательным"
