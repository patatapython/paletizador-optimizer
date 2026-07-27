<div align="center">

# Optimizador de Palets

**Automatiza la asignacion de palets y la generacion de etiquetas en logistica agroalimentaria**

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![License](https://img.shields.io/badge/licencia-MIT-22C55E?style=for-the-badge)
![Tests](https://img.shields.io/badge/tested_with-pytest-22C55E?style=for-the-badge&logo=pytest&logoColor=white)
![Platform](https://img.shields.io/badge/Windows_|_Linux_|_macOS-blue?style=for-the-badge)

[Read in English](README.md)

</div>

---

## Contexto

Cada dia, un almacen recibe una hoja de calculo con pedidos de **mas de 50 referencias de producto** repartidas en 5 plataformas de destino. Cada producto va en uno de cuatro tipos de cajas reutilizables IFCO estandarizadas, todas con dimensiones diferentes:

```
 TIPOS DE CAJA IFCO                            Cajas por base de palet
 ─────────────────────────────────────────────  ─────────────────────────
 LL 6424  │ 600×400×240 mm │ la estandar       5 en METRO, 4 en EURO
 LL 6416  │ 600×400×160 mm │ mas baja, 2/3 h   5 en METRO, 4 en EURO
 LL 4314  │ 400×300×140 mm │ base pequena      10 en METRO, 8 en EURO
 LL 4310  │ 400×300×100 mm │ la mas pequena    10 en METRO, 8 en EURO
```

Estas cajas se apilan en dos tipos de palets CHEP, cada uno con limites de capacidad diferentes:

```
 TIPOS DE PALET CHEP
 ──────────────────────────────────────────────────────────────
 METRO  │ 1200 × 1000 mm │ altura normal: 40 equiv │ max: 45
 EURO   │ 1200 ×  800 mm │ altura normal: 32 equiv │ max: 36
```

Antes de que existiera este sistema, un operario se sentaba con la hoja impresa, un boligrafo y una calculadora para resolver el puzzle: cuantos palets hacen falta, que productos van en cada uno, como mantener las alturas equilibradas y los productos juntos. Luego escribia etiquetas a mano para cada palet — nombre del producto, cantidad, peso, tipo de caja, destino. Para 5 plataformas con mas de 50 productos, esto llevaba **mas de una hora** cada dia. Era tedioso, propenso a errores, y el resultado variaba segun quien lo hiciera.

## Que hace este proyecto

El operario carga el Excel del pedido en la aplicacion, pulsa procesar, y el sistema se encarga del resto. Lee las 5 plataformas automaticamente, calcula el numero optimo de palets para cada una, asigna cada producto siguiendo todas las reglas internas de negocio, y genera etiquetas PDF en A4 listas para imprimir — una por producto por palet, con todos los datos rellenados. Tres clicks, menos de tres minutos. Listo.

## Impacto

| | Antes (manual) | Despues (automatizado) |
|---|---|---|
| **Tiempo** | 60+ minutos al dia | ~3 minutos (3 clicks) |
| **Errores** | Frecuentes (calculo mental, copiar-pegar) | Cero (algoritmo determinista) |
| **Etiquetas** | A mano o ninguna | PDF profesional, auto-generadas |
| **Consistencia** | Varia segun el operario | Mismo resultado siempre |
| **Escalabilidad** | 1 plataforma a la vez | 5 plataformas en un batch |

Eso supone una **reduccion del 95% del tiempo**. En un ano de 250 dias laborables, son unas **240 horas de trabajo ahorradas** — y menos errores en cada envio.

---

## Como funciona el algoritmo

El motor principal (`asignador_v2.py`) no se limita a meter cajas en palets. Implementa el mismo proceso de decision que seguiria un operario experimentado de forma intuitiva, pero codificado en **6 pasadas explicitas** que se ejecutan en orden estricto de prioridad.

**Pasada 1 — Sagrados perfectos.** El sistema busca productos con suficientes cajas para llenar un palet METRO entero (unas 40 unidades equivalentes). Cuando los encuentra, crea un palet homogeneo con solo ese producto y lo bloquea — ninguna pasada posterior puede tocarlo. Son los palets "sagrados". Por ejemplo, si hay 54 cajas de un producto, el sistema asigna las 54 a un palet METRO a 40.6 equivalentes, ligeramente por encima del objetivo pero manteniendo el producto junto.

**Pasada 2 — Sagrados pragmaticos.** Misma idea, pero para productos que no llegan exactamente a 40 pero se quedan cerca (rango 38-40) y no quedan mas cajas en el pedido. Mejor bloquearlos como homogeneos que mezclarlos despues.

**Pasada 3 — Evitar particiones ridiculas.** Si a un producto le quedan menos de 5 cajas, el sistema las fusiona en un palet mixto existente en lugar de crear una micro-particion absurda que ningun humano haria.

**Pasada 4 — Preferencias.** Aqui es donde entran los palets EURO. EURO se trata como auxiliar — se usa especificamente para cajas pequenas (LL 4314, LL 4310) y productos de microondas, que son mas faciles de manejar en el palet estrecho. Un sistema de scoring unificado guia las decisiones de colocacion.

**Pasada 5 — Asignacion forzada.** Todo lo que queda se asigna, garantizado. El sistema encuentra el mejor palet disponible para cada lote restante, incluso si eso significa superar los limites de altura normal (modo remontado). El cien por cien de las cajas tienen que quedar asignadas — sin excepciones.

**Pasada 6 — Balanceo.** Si la desviacion estandar de las alturas de los palets supera 3.0, el sistema redistribuye productos pequenos y movibles entre palets para equilibrar las cosas. Los palets sagrados nunca se tocan.

El resultado: todas las cajas asignadas, alturas equilibradas, reglas de negocio respetadas, todo en menos de un segundo.

---

## Pipeline de generacion de etiquetas

Una vez asignados los productos a los palets, el sistema genera etiquetas fisicas que el personal de almacen pega en cada palet para identificarlo. Cada etiqueta es un PDF A4 apaisado que contiene el nombre del producto, variedad, cantidad, peso neto, tipo de caja, tipo de palet (METRO/EURO), plataforma de destino y dia de entrega.

Las etiquetas se construyen a partir de **plantillas HTML con variables Jinja2** (`{{ variedad }}`, `{{ bultos }}`, `{{ peso_neto }}`...). Para cada producto en cada palet, el motor renderiza la plantilla con los datos reales y la convierte a PDF usando WeasyPrint. Una plataforma con 14 productos genera un unico PDF de 14 paginas, listo para enviar directamente a la impresora.

Las propias plantillas se pueden personalizar con un **editor visual WYSIWYG integrado** — una herramienta de arrastrar y soltar donde los usuarios pueden recolocar campos, redimensionar elementos con 8 puntos de agarre, subir logos, ajustar fuentes y marcar campos como variables Jinja2 dinamicas, todo sin tocar HTML. El editor exporta plantillas limpias y listas para produccion que se conectan directamente al pipeline de generacion.

---

## Capturas de pantalla

### Resultados batch — desglose detallado por palet

Tras cargar el Excel de pedidos y ejecutar el optimizador, la interfaz muestra los resultados por plataforma en pestañas. Cada palet indica su tipo (METRO/EURO), si es homogéneo o mixto, los productos asignados, tipos de caja, alturas equivalentes y desviación respecto al objetivo. El operario puede navegar por todos los palets y cambiar entre las 5 plataformas al instante.

<div align="center">
<img src="img/cp1.png" alt="Resultados de asignación de palets" width="850">
</div>

### Informe PDF — resumen de composición de palets

El sistema exporta un informe PDF imprimible que el operario de almacén usa como referencia mientras monta los palets. Lista cada palet con su contenido: producto, cantidad, tipo de caja, altura equivalente y total acumulado. Esto sustituye las notas manuscritas que se hacían antes.

<div align="center">
<img src="img/cp2.png" alt="Informe PDF de paletización" width="550">
</div>

### Etiquetas generadas — listas para imprimir

Para cada producto en cada palet, el sistema genera una etiqueta A4 con toda la información que necesita el cliente: día de entrega, tipo de palet, número de bultos, peso neto, nombre del producto, variedad, plataforma de destino y los logos de ambas empresas. Se imprimen y se pegan físicamente en los palets antes del envío.

<div align="center">
<img src="img/cp3.png" alt="Etiquetas generadas para palets" width="550">
</div>

---

## Funcionalidades

El sistema tiene tres interfaces. La **interfaz grafica** (CustomTkinter) es la herramienta principal: gestiona la carga de CSV, creacion de pedidos, procesamiento batch de Excel con previsualizaciones expandibles por plataforma, vistas de resultados por pestanas (resumen ejecutivo, desglose detallado, metricas y KPIs), exportacion de informes PDF y generacion de etiquetas con seguimiento de progreso. La **CLI** soporta la misma funcionalidad principal a traves de argparse — ficheros individuales, modo batch, exportacion PDF, flags verbose/quiet — util para scripting o comprobaciones rapidas. Y el **editor visual de plantillas** proporciona un entorno de diseno independiente para los layouts de etiquetas.

---

## Inicio rapido

```bash
git clone https://github.com/patatapython/paletizador-optimizer.git
cd paletizador-optimizer

python -m venv venv
source venv/bin/activate      # Linux/macOS
# venv\Scripts\activate       # Windows

pip install -r requirements.txt
```

```bash
# Interfaz grafica
python gui/main_window.py

# CLI
python main.py ejemplos_csv/ejemplo_demo.csv
python main.py ejemplos_csv/ejemplo_demo.csv --pdf informe.pdf
python main.py *.csv --batch --quiet
```

<details>
<summary><b>Nota sobre WeasyPrint (Linux)</b></summary>

La generacion de etiquetas necesita librerias GTK3:
```bash
# Debian/Ubuntu
sudo apt install libpango-1.0-0 libharfbuzz0b libpangoft2-1.0-0
# Manjaro/Arch
sudo pacman -S pango harfbuzz
```
</details>

---

## Stack tecnologico

| Capa | Tecnologia |
|------|-----------|
| Lenguaje | Python 3.10+ |
| Interfaz grafica | CustomTkinter |
| Datos | Pandas, openpyxl, xlrd |
| Informes PDF | ReportLab |
| Etiquetas PDF | WeasyPrint, Jinja2 |
| Imagenes | Pillow |
| Tests | pytest — 81 pasando, 5 omitidos (los de integración necesitan pedidos reales de cliente, no publicados) |

---

<details>
<summary><h2>Estructura del proyecto</h2></summary>

```
paletizador-optimizer/
│
├── asignador_v2.py          # Motor principal — 6 pasadas por prioridad
├── calculador.py            # Deteccion de modo y scoring
├── balanceador.py           # Balanceo de alturas (pasada 6)
├── loader.py                # Carga y validacion de CSV
├── models.py                # Modelos de datos (Palet, Producto...)
├── config.py                # Parametros configurables
├── limits.py                # Constantes de altura y umbrales
├── output.py                # Generacion de informes por consola
├── main.py                  # Punto de entrada CLI (argparse)
├── excel_parser.py          # Lector de Excel en batch
├── pedido_editor.py         # Widget editor de pedidos
│
├── gui/                     # Aplicacion grafica (patron MVC)
│   ├── main_window.py       #   Coordinador principal
│   ├── sidebar.py           #   Panel de acciones
│   ├── controllers/         #   Logica de negocio
│   ├── views/               #   Resumen, detalle, metricas
│   ├── components/          #   Componentes reutilizables
│   ├── dialogs/             #   Dialogos modales
│   └── styles/              #   Paleta de colores
│
├── etiquetas/               # Sistema de generacion de etiquetas
│   ├── generador.py         #   Motor Jinja2 + WeasyPrint + hilos
│   ├── config.py            #   Pesos por producto, plataformas, dias
│   └── templates/           #   Plantillas HTML A4 apaisado
│
├── exporters/               # Exportador de informes PDF
├── tests/                   # Suite de tests (pytest)
├── ejemplos_csv/            # Ficheros CSV de ejemplo
└── Proyecto etiquetado/     # Editor visual WYSIWYG de plantillas
```

</details>

<details>
<summary><h2>Formato CSV</h2></summary>

```csv
Producto,Cantidad,Tipo de Caja
PATATA COCER 3KG,54,LL 64x24
CEBOLLA MALLA 1KG,24,LL 64x16
PIMIENTO VERDE,6,LL 43x14
PALETS CHEP METRO,5,
PALETS CHEP EURO,2,
```

Tipos de caja soportados: `LL 64x24` (1.0x), `LL 64x16` (1.33x), `LL 43x14` (3.0x), `LL 43x10` (4.0x). Las filas especiales declaran el numero de palets y los totales opcionales.

</details>

<details>
<summary><h2>Configuracion</h2></summary>

Parametros clave en `config.py`:

```python
TOLERANCIA_DESVIACION = 3.0        # Desviacion aceptable entre palets
UMBRAL_HOMOGENEO_EQUIV = 35.0      # Minimo equiv para intentar palet homogeneo
UMBRAL_DESVIACION_BALANCEO = 3.0   # Umbral para activar el balanceo
UMBRAL_PARTICION_RIDICULA = 5      # Minimo de cajas para no partir producto
PENALIZACION_ALTURA_MAXIMA = 10.0  # Penalizacion en scoring si se excede altura normal
```

</details>

<details>
<summary><h2>Tests</h2></summary>

```bash
pip install pytest pytest-cov

pytest tests/
pytest tests/ --cov=. --cov-report=term-missing
```

Cubre: modelos, calculador, asignador (las 6 pasadas), integracion y generacion de etiquetas.

</details>

---

<div align="center">

[Licencia MIT](LICENSE)

</div>
