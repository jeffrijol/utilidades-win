# Utilidades Windows

Suite de utilidades de escritorio para **Windows** construida con **Python + PyQt6**, con una
arquitectura limpia por capas (Presentación / Aplicación / Infraestructura) y diseño modular
para añadir nuevas herramientas.

**MVP actual:** módulo **PDF → Dividir** (separar todas las páginas o rangos personalizados).

## Requisitos

- Windows 10/11
- Python 3.10 o superior

## Instalación y ejecución

```powershell
python -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\python run.py
```

## Tests

```powershell
venv\Scripts\python -m pytest tests -q
```

## Empaquetado (.exe)

```powershell
venv\Scripts\pip install -r requirements-dev.txt
venv\Scripts\pyinstaller --noconfirm --clean --windowed --onedir --name UtilidadesWindows ^
  --add-data "app/shared/theme.qss;app/shared" run.py
```

## Módulos

| Módulo | Estado |
|---|---|
| PDF (Dividir) | Activo |
| Antivirus | Próximamente |
| Gestión de archivos | Próximamente |