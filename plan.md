# PLAN — Utilidades Windows (MVP: Módulo PDF → Dividir PDF)

Aplicación de escritorio para Windows en **Python + PyQt6**, con arquitectura limpia por capas
(Presentación / Aplicación / Infraestructura) y diseño modular para añadir futuros módulos
(Antivirus, Gestión de Archivos, etc.).

Fecha: 2026-08-19 · Estado: **IMPLEMENTADO y VERIFICADO (MVP v1)** ·
Empaquetado .exe pendiente (sección 11).

---

## 1. Justificación del stack

### 1.1 ¿Por qué PyQt6?

| Opción | Veredicto | Motivo |
|---|---|---|
| **PyQt6** | **ELEGIDA** | Widgets nativos con tema Fusion + QSS = look Windows 11 fácil, sin HTML/CSS. `QThread` + señales integrado (requisito de concurrencia). Documentación masiva, maduro, wheels binarios para Windows. |
| PySide6 | Alternativa válida | Mismo Qt, licencia LGPL; PyQt6 gana por familiaridad y la API es casi idéntica (migración trivial si se requiere LGPL). |
| Tkinter | Descartada | Sin look moderno, threading manual, difícil de escalar a módulos tipo Antivirus. |
| wxPython | Descartada | API anticuada, menos "polish" visual. |
| Electron / Tauri | Descartada | Overkill para utilidades de escritorio ligeras; rompe el stack Python. |

### 1.2 ¿PyMuPDF (fitz) o PyPDF2 / pypdf? → **PyMuPDF (fitz)**

| Criterio | PyMuPDF (fitz) | PyPDF2 / pypdf |
|---|---|---|
| Rendimiento | Motor C (MuPDF, Artifex). División de PDFs grandes en milisegundos. | Python puro. 10–50x más lento; lento en documentos de cientos de páginas. |
| Facilidad de uso | `doc.extract_page(n)` → 3 líneas para "separar todo". API moderna y estable. | API verbosa (`PdfWriter`, manejo manual de páginas), más propensa a errores. |
| Robustez | Tolera PDFs mal generados por otras herramientas. | Fallos conocidos con PDFs no estándar. |
| Coste | Wheel de Windows ya incluye MuPDF (~50 MB). Irrelevante en desktop. | Sin binarios extra. |

**Decisión: PyMuPDF.** Rendimiento superior, API más simple y manejo robusto de PDFs reales.

> Nota de implementación (v1): en PyMuPDF ≥ 1.28 el import canónico es `import pymupdf`
> (`fitz` quedó deprecado). El código implementado usa `pymupdf`.

**Stock técnico confirmado:**
- Python 3.10+.
- Dependencias de runtime (`requirements.txt`): `PyQt6`, `PyMuPDF`, `qtawesome` (iconos FontAwesome para las tarjetas).
- Dependencias de desarrollo (`requirements-dev.txt`): `pyinstaller` (empaquetado .exe). Ver sección 11.

---

## 2. Arquitectura por capas

Las comunicaciones son **estrictamente descendentes**: Presentación conoce a Aplicación;
Aplicación conoce a Infraestructura. Nunca al revés, y la UI jamás toca archivos directamente.

```
┌─────────────────────────────────────────────────────────┐
│  PRESENTACIÓN (Qt: ventanas, vistas, worker QThread)    │
│  - Captura eventos de usuario, valida inputs, dibuja    │
│    progreso. Conecta señales ↔ servicios.               │
│  - Dashboard generado dinámicamente desde el            │
│    ModuleRegistry (ver 2.1): sin imports directos.      │
└──────────────────────────┬──────────────────────────────┘
                           │ llama casos de uso (DTOs de dominio)
┌──────────────────────────▼──────────────────────────────┐
│  APLICACIÓN (servicios / casos de uso)                  │
│  - PDFSplitService: orquesta la división.               │
│  - RangeParser: "1-3, 4" → List[PageRange].             │
│  - Reglas de negocio + excepciones de dominio.          │
│    Cero importaciones Qt → 100% testeable.              │
└──────────────────────────┬──────────────────────────────┘
                           │ delega en contratos/adaptadores
┌──────────────────────────▼──────────────────────────────┐
│  INFRAESTRUCTURA (adaptadores)                          │
│  - PyMuPDFSplitter: implementa "guardar páginas x-y".   │
│  - PathValidator: existencia, permisos, extensión.      │
│    PyMuPDF es "plug & play": futuros splitter(X) solo   │
│    implementan el mismo contrato.                       │
└─────────────────────────────────────────────────────────┘
```

**Reglas de dependencia:**
- Presentación → Aplicación → Infraestructura (descendente, nunca ascendente).
- La UI no conoce PyMuPDF ni rutas del sistema: solo DTOs de dominio (`SplitJob`, `SplitResult`) y la interfaz del servicio.
- El **worker QThread** vive en Presentación (puente Qt), pero el trabajo real se delega en
  `PDFSplitService` (puro, sin Qt). Así el servicio es testeable sin instanciar Qt y el hilo
  solo traduce progreso → señales.

### 2.1 Contrato de registro de módulos (Modularidad real)

Definido en `app/shared/navigation.py`:

**`ModulePlugin` (clase base abstracta, ABC)** — contrato que cumple todo módulo futuro:

| Atributo | Tipo | Ejemplo (módulo PDF) | Descripción |
|---|---|---|---|
| `id` | `str` | `"pdf"` | Identificador único del módulo |
| `name` | `str` | `"PDF"` | Nombre visible en la tarjeta del Dashboard |
| `icon` | `str` | `"fa.file_pdf_o"` | Clave de icono qtawesome, colección "fa" (FontAwesome) |
| `view_class` | factory (`() -> QWidget`) | `PdfModuleView()` | Factory que devuelve la vista raíz del módulo (permite inyectar dependencias como el servicio sin romper el registro) |
| `is_enabled` | `bool` | `True` | Si `False`, la tarjeta se pinta deshabilitada + tooltip "Próximamente" |

**`ModuleRegistry`** — registro centralizado de módulos:
- Métodos: `register(plugin) -> None`, `plugins() -> list[ModulePlugin]`.
- Almacena instancias de `ModulePlugin`; el Dashboard itera sobre él.
- **Se instancia y puebla en `app/main.py`** (composición raíz / inyección de dependencias):
  `PDFModulePlugin()` se registra allí; al añadir un módulo nuevo solo se añade una línea de
  registro en `main.py`, **sin tocar** Dashboard ni navegación.
- El Dashboard **jamás importa clases concretas de módulos**: construye las tarjetas
  iterando `registry.plugins()` (name, icon, is_enabled → estilo de tarjeta) y navega al
  `QStackedWidget` instanciando `view_class` cuando se pulsa una tarjeta activa.

Comunicación entre capas del contrato:

```
main.py (composición raíz)
   │ crea e inyecta
   ▼
ModuleRegistry ──► Dashboard (itera plugins() → tarjetas)
   ▲                    │ clic en tarjeta activa
   │ register(plugin)   ▼
PDFModulePlugin    instancia view_class → navega en QStackedWidget
```

---

## 3. Flujo de navegación

Un `QStackedWidget` como contenedor raíz con 3 páginas; navegación por índice + botón "Atrás".
Cada módulo futuro añade una página más sin tocar las existentes.

```
┌─────────────┐  clic tarjeta PDF   ┌──────────────────┐  clic "Dividir"   ┌──────────────────┐
│ DASHBOARD   │ ──────────────────► │ MODULE PDF       │ ────────────────► │ DIVIDIR PDF      │
│ [Antivirus] │                      │ [Duplicar]       │                   │ origen + destino │
│ [Gestión]   │ ◄────────────────── │ [Dividir] ◄activa│ ◄──────────────── │ + rangos + ejec. │
│ [PDF]◄activa│       "Atrás"       │ [Imprimir]       │      "Atrás"     │ + Cancelar       │
└─────────────┘                      │ [Fusionar]       │                   └──────────────────┘
                                     └──────────────────┘
```

**Pantalla 1 — Dashboard:**
- Menú moderno estilo Windows 11 basado en tarjetas/botones grandes con borde redondeado y hover.
- **Las tarjetas se generan iterando el `ModuleRegistry`**: Antivirus, Gestión de Archivos, PDF.
- Tarjetas inactivas: `is_enabled=False` → `enabled=False` + tooltip "Próximamente" (visual
  deshabilitada, semitransparente y con icono atenuado).

**Pantalla 2 — Módulo PDF:**
- Opciones: "Duplicar", "Dividir", "Imprimir", "Fusionar".
- Solo "Dividir" activa; el resto deshabilitadas con tooltip.
- Botón "Atrás" para volver al Dashboard.

**Pantalla 3 — Dividir PDF:**
- Botón "Seleccionar archivo PDF" (QFileDialog.getOpenFileName, filtro `*.pdf`).
- Etiqueta con la ruta del archivo seleccionado y el total de páginas detectadas.
- Selector de método de división (Radio Buttons):
  - A) "Separar todas las páginas" → 1 PDF por página.
  - B) "Rangos personalizados" → campo de texto (ej. `1-3, 4, 5`).
- Botón "Elegir carpeta de destino" (QFileDialog.getExistingDirectory), por defecto la carpeta del origen.
- Botones de acción: **"Ejecutar División"** y **"Cancelar"** (ver secciones 4.1 y 6).
- Barra de progreso + mensaje de éxito/error (etiqueta o MessageBox).

### 3.1 Estilo visual Windows 11 (especificación concreta)

**Paleta HEX exacta (QSS + paleta Fusion oscura):**

| Elemento | HEX |
|---|---|
| Fondo principal de la ventana | `#1C1C1C` |
| Tarjetas / paneles | `#2C2C2C` |
| Bordes de tarjetas y controles | `#404040` |
| Texto principal | `#FFFFFF` |
| Texto secundario (etiquetas, hints) | `#A0A0A0` |
| Acento complementario (botón Ejecutar, selección, progreso) | `#0078D4` (acento Windows 11) |

**Elevación de tarjetas del Dashboard:** cada tarjeta lleva `QGraphicsDropShadowEffect`
aplicado por código:
- `blurRadius`: 15–20 px
- `offset`: (0, 4) px (sombra inferior)
- Color: `QColor(0, 0, 0, 120)` (negro 47% alfa)
- En hover: la tarjeta cambia el color de borde vía QSS (acento `#0078D4`).

**Iconos:** las tarjetas muestran **iconos SVG de qtawesome** (colección "fa", FontAwesome)
en lugar de texto plano decorativo, mapeados a cada módulo vía el campo `icon` del `ModulePlugin`:

| Módulo | Icono qtawesome (colección "fa6s" — FontAwesome 6 Solid) |
|---|---|
| Antivirus | `fa6s.shield` |
| Gestión de Archivos | `fa6s.folder-open` |
| PDF | `fa6s.file-pdf` |

> Nota de implementación (v1): qtawesome 1.4.x ya no incluye la colección "fa" (FontAwesome 4);
> se migró a **"fa6s"** (FontAwesome 6 Solid), misma familia, nombres sin sufijo `-o`/`_o`.

- Tarjetas deshabilitadas: icono con alfa reducido (QSS/código) para transmitir estado.
- Tipografía: Segoe UI (fuente del sistema Windows), escala 10–11 pt.
- `theme.qss` se carga **siempre vía `resource_path()`** (sección 11) para que funcione tanto
  en desarrollo como empaquetado en .exe.

---

## 4. Comunicación UI ↔ lógica de negocio (hilos y señales)

Requisito obligatorio: la división se ejecuta en **hilo secundario (QThread)** para no congelar
la interfaz.

```
┌ UI (hilo principal) ──────────────┐    ┌ QThread (hilo secundario) ─────────────┐
│ pdf_split_view                    │    │ SplitWorker(QObject)                  │
│  │ clic "Ejecutar"                │    │  │ llama PDFSplitService.split(...)   │
│  │ deshabilita "Ejecutar",        │    │  │ (servicio puro, notifica progreso  │
│  │ habilita "Cancelar"            │    │  │  por callback → re-emitida como    │
│  │ worker.start()                 │    │  │  señal Qt)                         │
│  └─◄─ conecta señales ────────────┼────┼──┤                                    │
│ progress_changed(int %) ─► barra  │    │  │ comprueba _is_cancelled en cada    │
│ finished(list[str]) ─► éxito +    │    │  │ iteración (ver 4.1)                │
│ failed(msg) ─► MessageBox         │    │  └─► success_files / error_message    │
│  │ clic "Cancelar"                │    └────────────────────────────────────────┘
│  │ worker.cancel() (bandera)      │
└───────────────────────────────────┘
```

**Patrón y reglas:**
- **Worker `QObject` + `moveToThread()`** (no subclases de `QThread`). Señales:
  - `progress_changed(int)` — porcentaje (páginas procesadas / total × 100).
  - `finished(list[str])` — rutas de los archivos generados.
  - `failed(str)` — mensaje de error en español.
- Conexiones automáticas `QueuedConnection` al cruzar hilos → el worker **nunca** toca widgets
  directamente (prohibición absoluta).
- La UI deshabilita "Ejecutar División" durante el proceso y la rehabilita al terminar
  (finished o failed). El botón **"Cancelar"** sigue el flujo inverso (sección 4.1).
- Alternativa considerada: `QThreadPool`/`QRunnable` — descartada en MVP por simplicidad de
  depuración; el patrón Worker es el estándar documentado por Qt.
- El servicio de aplicación emite progreso vía **callback síncrono** (`progress_cb`) y el worker
  lo re-emite como señal Qt: el servicio queda desacoplado de Qt y es testeable en unittest.

### 4.1 Botón "Cancelar" y lógica de interrupción

**UI (split_view):**
- Botón "Cancelar" presente en la pantalla de Dividir, **deshabilitado por defecto**.
- Al pulsar "Ejecutar División": "Ejecutar" → deshabilitado, "Cancelar" → habilitado.
- Al recibir `finished` o `failed`: ambos botones vuelven a su estado inicial.

**Worker (`SplitWorker`):**
- Bandera de interrupción: `self._is_cancelled: bool` (atributo simple del worker; la escritura
  desde el hilo principal es atómica en CPython. Alternativa robusta si se necesita: `threading.Event`).
- Método público `cancel()` → pone `self._is_cancelled = True` (lo invoca la UI desde el hilo principal).
- Comprobación en **cada iteración del bucle de páginas/rangos**: si `self._is_cancelled` es
  `True`, el bucle se detiene inmediatamente.
- **Limpieza de archivos parciales**: el worker mantiene la lista `self._generated_files` con cada
  PDF de salida creado; al cancelar, recorre la lista y elimina cada archivo con `os.remove()`
  (envolviendo en try/except para tolerar fallos de borrado).
- Emite `failed("Proceso cancelado por el usuario")` y termina el hilo de forma limpia.
  La UI muestra el aviso (estilo warning) y rehabilita los controles.

> Nota de implementación (v1): la limpieza de parciales se ejecuta dentro del **splitter**
> (infraestructura), que es quien crea los archivos y mantiene la lista de generados; el worker
> solo verifica la bandera `_is_cancelled` y emite la señal. Efecto idéntico al plan: la carpeta
> destino queda sin restos y la UI muestra "Proceso cancelado por el usuario".

---

## 5. Lógica de negocio: algoritmo de parsing de rangos

**Entrada**: `"1-3, 4, 5"` → **Salida**: `[PageRange(1,3), PageRange(4,4), PageRange(5,5)]` → 3 archivos.
**Entrada**: `"1-3, 4"` → 2 archivos (el primero con páginas 1,2,3; el segundo con la página 4).

### 5.1 Algoritmo (RangeParser — módulo puro, sin dependencias)

1. **Normalizar**: quitar espacios; dividir por comas; ignorar tokens vacíos (p.ej. `"1, , 2"`).
2. **Tokenizar**: cada token es `N` (página única → rango `(N, N)`) o `N-M` (rango).
3. **Validar sintaxis** (antes de tocar el PDF): solo dígitos y un único guion; si falla →
   `InvalidRangeError` indicando el **token culpable** y su posición ("token '2-3-4' en posición 2").
4. **Validar semántica**: `N ≥ 1`, `N ≤ M` (`5-3` → error claro), y `M ≤ total_páginas`
   (comprobación en el servicio, al tener el PDF abierto).
5. **Devolver** `List[PageRange]` tipada; el servicio la consume página a página.

### 5.2 Casos de ejemplo

| Entrada usuario | Resultado | Archivos generados |
|---|---|---|
| `1-3, 4` | [(1,3),(4,4)] | 2 |
| `1, 2, 3` | [(1,1),(2,2),(3,3)] | 3 |
| (modo A) "Separar todas" | [(1,1),...,(N,N)] | N |
| `4-2` | error (N > M) | 0 |
| `a-3` o `2-3-4` | error de sintaxis | 0 |

**Nota de diseño**: no se deduplican rangos solapados ni se reorganizan; se respeta el orden del
usuario (predecible y simple). Los archivos se generan en orden de aparición.

### 5.3 Proceso de división (PDFSplitService)

1. Recibe `SplitJob`: ruta origen, carpeta destino, lista de `PageRange`, modo.
2. Abre el PDF con el adaptador de infraestructura → obtiene total de páginas (valida rangos contra él).
3. Por cada rango: crea PDF de salida con las páginas del rango y lo guarda.
4. Emite progreso por página procesada (callback).
5. Devuelve `SplitResult` con las rutas generadas.

---

## 6. Carpeta de destino, nomenclatura y colisiones de archivos

- Por defecto: `os.path.dirname(origen)`; el usuario puede cambiarla con un segundo
  `QFileDialog.getExistingDirectory`.
- Se valida escritura con `os.access(dest, W_OK)` antes de comenzar.
- **Nombrado**: `nombre_archivo_p1_p3.pdf`, `nombre_archivo_p4.pdf`.

### 6.1 Padding dinámico en la nomenclatura (corrección de orden)

El padding de ceros **no es fijo ni "100+"**: debe derivarse del **total de páginas del PDF
original**, según la fórmula:

```
padding = len(str(total_paginas_del_pdf))
nombre  = f"{nombre_base}_p{str(pagina).zfill(padding)}.pdf"
```

| Total de páginas del PDF | Padding | Ejemplo de salida |
|---|---|---|
| 50 | 2 dígitos | `informe_p01.pdf`, `informe_p03.pdf` |
| 150 | 3 dígitos | `informe_p001.pdf`, `informe_p003.pdf` |
| 9 | 1 dígito | `informe_p1.pdf`, `informe_p3.pdf` |
| Rango "1-3" de un PDF de 150 págs. | 3 dígitos | `informe_p001_p003.pdf` |

Esto garantiza **orden lexicográfico correcto** en el explorador de Windows: con un PDF de
80 páginas, `_p10` nunca aparece antes que `_p2` (ambos quedan `_p02` y `_p10`).

**Colisiones (decisión validada: AUTO-NUMERAR)**: si el destino ya existe, se genera
`nombre_archivo_p1_p3(2).pdf` sin preguntar (patrón habitual en herramientas tipo PDFsam).
El sufijo anti-colisión `(2)` se aplica sobre el nombre final ya completado con padding.

---

## 7. Manejo de excepciones (tabla de contratos)

| Situación | Detección | Respuesta del sistema |
|---|---|---|
| Letras / rango malformado | RangeParser (Application) | `InvalidRangeError` → texto rojo bajo el campo, sin abrir hilo |
| Archivo corrupto / no es PDF | PyMuPDF al abrir | `PdfOpenError` → señal `failed()` → MessageBox amigable |
| Ruta origen inexistente | Validación en UI al seleccionar | Mensaje inmediato antes de ejecutar |
| Sin permisos de escritura en destino | `os.access` pre-check | Error antes de iniciar el hilo |
| Error durante el procesamiento (I/O) | Worker captura `Exception` | Señal `failed(str)` → la UI muestra error; **los archivos ya generados se conservan** (solo la cancelación por usuario los elimina) |
| Rango fuera del total de páginas | Servicio con PDF abierto | Error claro: "el PDF tiene 5 páginas, rango 1-8 inválido" |
| **Cancelación por el usuario** | Bandera `_is_cancelled` verificada en cada iteración del bucle | Detiene el bucle, **elimina los archivos parciales con `os.remove`** y emite `failed("Proceso cancelado por el usuario")` |

**Reglas:**
- El worker envuelve toda la ejecución en try/except y **siempre** emite `failed` o `finished`
  (nunca termina en silencio), incluyendo el flujo de cancelación.
- La UI nunca muestra trazas crudas: catálogo de errores en español.
- Errores definidos en `app/core/errors.py` (clases de dominio, sin Qt):
  `InvalidRangeError`, `PdfOpenError`, `InvalidPathError`, `WritePermissionError`.

---

## 8. Estructura de archivos final (VALIDADA: módulos autocontenidos)

```
utilidades-windows/
├── plan.md                          # este documento
├── run.py                           # entry point
├── requirements.txt                 # runtime: PyQt6, PyMuPDF, qtawesome
├── requirements-dev.txt             # desarrollo: pyinstaller (empaquetado, sección 11)
├── README.md
├── tests/                           # tests unitarios (parser, servicio) sin Qt
│   ├── test_range_parser.py
│   └── test_split_service.py
└── app/
    ├── __init__.py
    ├── main.py                      # composición raíz: QApplication + MainWindow +
    │                                #   ModuleRegistry (instancia + inyección de módulos) +
    │                                #   wiring de dependencias (splitter → servicio → worker)
    ├── core/                        # dominio compartido
    │   ├── errors.py                # InvalidRangeError, PdfOpenError, ...
    │   └── models.py                # PageRange, SplitJob, SplitResult
    ├── shared/                      # común entre módulos
    │   ├── navigation.py            # ModulePlugin (ABC con: id, name, icon, view_class,
    │   │                            #   is_enabled) + clase ModuleRegistry (register/plugins)
    │   ├── paths.py                 # resource_path() para desarrollo y exe empaquetado
    │   │                            #   (sys._MEIPASS, sección 11)
    │   ├── theme.py                 # aplicación del tema (QSS + paleta Fusion oscura +
    │   │                            #   QGraphicsDropShadowEffect en tarjetas)
    │   └── theme.qss                # hoja de estilos con paleta HEX (sección 3.1)
    └── modules/
        └── pdf/
            ├── __init__.py
            ├── plugin.py            # PDFModulePlugin (implementa ModulePlugin:
            │                        #   id="pdf", name="PDF", icon="fa.file_pdf_o",
            │                        #   view_class=PdfModuleView, is_enabled=True)
            ├── presentation/
            │   ├── module_view.py       # pantalla PDF (Duplicar/Dividir/Imprimir/Fusionar)
            │   ├── split_view.py        # pantalla Dividir PDF (+ botón Cancelar)
            │   └── split_worker.py      # Worker QThread (_is_cancelled, limpieza
            │                            #   parciales, señales progress/finished/failed)
            ├── application/
            │   ├── range_parser.py      # parsing "1-3, 4" (puro, sin Qt)
            │   └── pdf_split_service.py # caso de uso: orquesta parser + splitter
            └── infrastructure/
                ├── pdf_splitter.py      # adaptador PyMuPDF (implementa contrato ISplitter)
                └── path_validator.py    # rutas/permisos/extensión
        ├── antivirus/                # futuro: Plugin + misma plantilla de 3 subcapas
        └── file_manager/             # futuro: idem
```

**Contrato clave `ISplitter`** (interfaz, sin implementación):
`split(source: Path, ranges: list[PageRange], dest: Path, progress_cb) -> list[Path]`.
`PDFSplitService` depende de esa interfaz → cambiar la librería PDF o añadir un módulo no toca
ni la UI ni los servicios.

**Inyección de dependencias**: en `app/main.py` se construyen las instancias reales
(PyMuPDFSplitter → PDFSplitService → SplitWorker → SplitView), se crea el `ModuleRegistry`
y se registra `PDFModulePlugin`; todo se pasa por constructor.

---

## 9. Decisiones validadas por el usuario

1. **Stack**: Python + PyQt6 + PyMuPDF (fitz) + qtawesome (iconos).
2. **Estructura**: módulos autocontenidos (`app/modules/pdf/{presentation,application,infrastructure}`).
3. **Colisiones de nombre**: auto-numerar `(2)` sin preguntar.
4. **Tema**: QSS + Fusion **oscuro**, estilo Windows 11.
5. **Concurrencia**: patrón Worker QObject + `moveToThread()` (no subclase de QThread).
6. **Parsing**: respetar orden del usuario, sin deduplicar rangos; errores con token culpable.
7. **Modularidad real**: contrato `ModulePlugin` (id, name, icon, view_class, is_enabled) en
   `navigation.py` + `ModuleRegistry` instanciado e inyectado en `main.py`; el Dashboard itera
   el registro sin imports directos de módulos.
8. **Estilo concreto**: paleta HEX (`#1C1C1C` / `#2C2C2C` / `#404040` / `#FFFFFF` / `#A0A0A0`),
   `QGraphicsDropShadowEffect` (blur 15–20, offset (0,4), negro 47% alfa), iconos qtawesome "fa"
   (`fa.shield`, `fa.folder_open_o`, `fa.file_pdf_o`).
9. **Padding dinámico**: `str(página).zfill(len(str(total_páginas_del_pdf)))` en la nomenclatura.
10. **Cancelación**: botón "Cancelar" solo habilitado durante el proceso; bandera `_is_cancelled`
    verificada por iteración; borrado de parciales con `os.remove`; `failed("Proceso cancelado
    por el usuario")`.
11. **Empaquetado**: PyInstaller (`--onedir` recomendado) + `resource_path()` con
    `sys._MEIPASS`; `pyinstaller` en `requirements-dev.txt` (sección 11).

---

## 10. Orden de implementación propuesto (pendiente de aprobación)

1. Scaffolding: estructura de carpetas, `requirements.txt`, `requirements-dev.txt`,
   `run.py`, `app/main.py` mínimo + `app/shared/paths.py` (`resource_path`).
2. `core/models.py` + `core/errors.py`.
3. `application/range_parser.py` + tests (`test_range_parser.py`).
4. `infrastructure/path_validator.py` + `infrastructure/pdf_splitter.py` (adaptador PyMuPDF,
   incluye nomenclatura con padding dinámico de la sección 6.1).
5. `application/pdf_split_service.py` + tests (`test_split_service.py`).
6. `shared/navigation.py` (ModulePlugin + ModuleRegistry), `modules/pdf/plugin.py`,
   Dashboard dinámico sobre el registro + `theme.qss` + `theme.py` (paleta, sombras, iconos qtawesome).
7. `presentation/split_view.py` (con botón Cancelar), `module_view.py`.
8. `presentation/split_worker.py` (QThread + señales + `_is_cancelled` + limpieza de parciales).
9. Integración completa y prueba manual (PDF de ejemplo con varias páginas, prueba de
   cancelación a mitad de proceso).
10. Verificación en desarrollo (ejecutar la app) **y empaquetado** (sección 11).

**NO SE IMPLEMENTARÁ NADA hasta que el usuario lo autorice explícitamente.**

---

## 11. Empaquetado para Windows (generación de .exe)

Objetivo: generar un ejecutable distribuible para usuarios finales (sin Python instalado).

### 11.1 Herramienta y modo

- Herramienta: **PyInstaller** (añadido a `requirements-dev.txt`).
- Modo recomendado: **`--onedir`** — arranque más rápido (sin extracción a carpeta temporal),
  mejor para librerías nativas como PyMuPDF y más sencillo de depurar. Como alternativa
  para distribución de un único archivo: `--onefile` (más lento al arrancar, extrae a %TEMP%).
- Compilación **solo desde Windows**, con la misma arquitectura de la máquina destino (64 bits).

### 11.2 Gestión de recursos empaquetados (theme.qss, iconos)

- Los recursos externos (`app/shared/theme.qss`, futuros .svg propios) deben incluirse en el
  bundle mediante `--add-data`. **Ojo**: en Windows el separador es `;`:
  `--add-data "app/shared/theme.qss;app/shared"`.
- **Resolución de rutas en tiempo de ejecución** (`app/shared/paths.py`): al estar empaquetado,
  los recursos se extraen a un directorio temporal señalado por `sys._MEIPASS`; en desarrollo no
  existe. `resource_path(relativa)` devuelve:
  - si `getattr(sys, "_MEIPASS", None)` existe → `Path(sys._MEIPASS) / relativa`
  - si no → ruta relativa al proyecto (modo desarrollo)
- Toda carga de recursos (theme, iconos locales futuros) pasa por `resource_path()`; esto evita
  el clásico `FileNotFoundError` al cargar el .qss desde un .exe.
- Los iconos de qtawesome se **embeben en el binario** por PyInstaller (no son recursos externos
  JSON/PNG adicionales); solo hay que verificar que el hook de qtawesome se ejecute
  (normalmente automático).

### 11.3 Comando de build propuesto

```
pyinstaller --noconfirm --clean --windowed --onedir --name UtilidadesWindows ^
  --add-data "app/shared/theme.qss;app/shared" run.py
```

- `--windowed` (sin consola), `--noconfirm`/`--clean` (sin preguntas y sin caché).
- Icono del .exe (opcional): `--icon app/icon.ico`.
- PyMuPDF: sus hooks suelen venir incluidos en PyInstaller; si el .exe fallara al procesar PDFs,
  respaldo: `--collect-all pymupdf`.

### 11.4 Resultado y validación

- Salida: `dist/UtilidadesWindows/UtilidadesWindows.exe` (+ DLLs y dependencias en la carpeta).
- Validación final: ejecutar el .exe en una **máquina Windows limpia (sin Python instalado)**:
  1. La ventana arranca con el tema oscuro (prueba de que `resource_path()` resolvió `theme.qss`).
  2. La división de un PDF real funciona (genera los archivos en la carpeta destino).
  3. La cancelación a mitad de proceso deja la carpeta destino sin archivos parciales.
- Versionado/actualizaciones (fuera de alcance del MVP): firma de código, instalador
  (Inno Setup), auto-update.

---

## 12. Estado de implementación (MVP v1)

**Fecha**: 2026-08-19 · Implementado y verificado por el usuario (prueba funcional manual OK).

**Añadido a la estructura del plan (no estaba explícito):**
- `app/presentation/main_window.py` — QMainWindow con el QStackedWidget raíz y la navegación
  Dashboard ↔ módulo ↔ pantalla del módulo (back_requested / open_split).
- `app/presentation/dashboard_view.py` — tarjetas generadas iterando el `ModuleRegistry`
  (icono fa6s, sombra, estado habilitado/deshabilitado).

**Desviaciones menores registradas (mismo comportamiento que el plan):**
1. Iconos: colección `fa6s` (FontAwesome 6 Solid) en lugar de `fa` (ver §3.1).
2. Cancelación: limpieza de parciales en el splitter, no en el worker (ver §4.1).
3. `view_class` como factory en `ModulePlugin` para inyectar dependencias (ver §2.1).
4. Import `pymupdf` en vez de `fitz` (PyMuPDF ≥ 1.28).

**Verificación automatizada:**
- `pytest`: 24/24 en verde (parser de rangos, padding dinámico, colisiones, cancelación sin
  restos, rangos fuera de límite, PDF corrupto, rutas inválidas).
- Smoke test offscreen: dashboard → módulo PDF → Dividir → vuelta al dashboard.
- Arranque real en Windows (tema oscuro + navegación) sin errores.
- E2E con hilo real: PDF de 8 páginas dividido → 8 archivos generados en la carpeta destino.

**Pendiente (sección 11):** empaquetado con PyInstaller (`--onedir`) y validación del .exe en
una máquina Windows limpia.