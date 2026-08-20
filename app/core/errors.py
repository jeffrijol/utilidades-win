from pathlib import Path


class AppError(Exception):
    pass


class InvalidRangeError(AppError):
    def __init__(self, token: str, position: int, detail: str | None = None) -> None:
        self.token = token
        self.position = position
        self.detail = detail
        if detail:
            super().__init__(f"Token '{token}' en la posición {position}: {detail}.")
        else:
            super().__init__(
                f"El token '{token}' en la posición {position} no es válido. "
                "Formato esperado: '1-3' o '4'."
            )


class EmptyRangeInputError(AppError):
    def __init__(self) -> None:
        super().__init__("No se especificó ningún rango.")


class PageOutOfRangeError(AppError):
    def __init__(self, page_range: object, total_pages: int) -> None:
        self.page_range = page_range
        self.total_pages = total_pages
        super().__init__(f"El PDF tiene {total_pages} páginas y el rango {page_range} lo excede.")


class PdfOpenError(AppError):
    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(f"No se pudo leer el archivo PDF: {path}. "
                         "Puede estar corrupto o no ser un PDF válido.")


class InvalidPathError(AppError):
    def __init__(self, path: Path, reason: str) -> None:
        self.path = path
        super().__init__(f"Ruta inválida ({reason}): {path}")


class WritePermissionError(AppError):
    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(f"No se puede escribir en la carpeta: {path}. "
                         "Comprueba los permisos.")


class OperationCancelled(AppError):
    def __init__(self, generated: list[Path]) -> None:
        self.generated = generated
        super().__init__("Proceso cancelado por el usuario")