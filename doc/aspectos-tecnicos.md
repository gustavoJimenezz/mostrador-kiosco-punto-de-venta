Arquitectura y Estructura de Directorios

Topología de despliegue (v2.0 — Web)
El POS es una aplicación web que corre en un servidor central. Cada caja (PC del kiosco) es un navegador que se conecta a ese servidor; no se instala nada en las cajas.

  [Caja 1: navegador] ─┐
  [Caja 2: navegador] ─┼──► FastAPI (uvicorn, N workers) ──► MariaDB (única base de datos)
  [Admin: navegador]  ─┘

- Única base de datos: MariaDB. No hay base local en las cajas, ni SQLite, ni sincronización de fin de día: todas las cajas leen y escriben sobre la misma base en tiempo real.
- La URL de conexión se define obligatoriamente en la variable de entorno DATABASE_URL (formato mysql+pymysql://user:pass@host:3306/kiosco_pos). Si falta o no apunta a MariaDB, la aplicación no arranca.
- Dependencia de red: sin conexión al servidor la caja no puede operar. Mitigación recomendada: conexión de respaldo en el local (router con failover 4G). Un modo de contingencia offline (PWA) queda fuera del alcance actual.
- Atomicidad: la venta (descuento de stock + registro de venta + movimiento de caja) se resuelve en una única transacción InnoDB en el servidor.
- Desarrollo local: MariaDB vía docker-compose.yml.
Utilizaremos Arquitectura Hexagonal (Ports & Adapters). El objetivo es que el "Cerebro" (Domain) esté protegido de los cambios externos (si mañana querés cambiar MariaDB por PostgreSQL o PySide6 por una Web App).

Estructura de Carpetas (Project Layout)

kiosco_pos/
├── src/
│   ├── domain/                # El "Core" (Puro Python, sin dependencias)
│   │   ├── models/            # Product, Sale, Price (Value Object)
│   │   ├── services/          # PriceCalculator, StockManager
│   │   └── ports/             # Interfaces (RepositoryBase, PrinterBase)
│   ├── application/           # Casos de Uso (Orquestación)
│   │   ├── use_cases/         # ProcessSale, UpdateBulkPrices
│   ├── infrastructure/        # Adaptadores (Dependencias externas)
│   │   ├── persistence/       # SQLAlchemy Core + MariaDB (mapeo imperativo)
│   │   ├── web/               # FastAPI: app, dependencias, routers (/api)
│   │   ├── importers/         # Importación masiva de listas de proveedores
├── frontend/                  # SPA React (Vite) servida por FastAPI
├── web_main.py                # Punto de entrada (uvicorn)
├── tests/                     # Unitarios (repos en memoria) + integración contra MariaDB
├── alembic/                   # Migraciones de DB
└── requirements.txt


¿Qué es la Arquitectura Hexagonal (Ports & Adapters)?
El concepto central es la Independencia. Imaginá que tu lógica de negocio (cómo calculás el precio de un alfajor con 15% de inflación) es un motor. La Arquitectura Hexagonal dice que ese motor debe funcionar igual si lo conectás a una carcasa de Windows (PySide6), a una página web (FastAPI) o si lo probás solo en un banco de pruebas (Unit Tests).

Los 3 Componentes Clave:

El Core (Dominio): Está en el centro. Aquí viven las reglas del kiosco. No sabe qué es una base de datos ni qué es una ventana. Es Python puro.

Los Puertos (Ports): Son "enchufes" o interfaces. El Core dice: "Yo necesito guardar una venta, no me importa cómo". Define una interfaz SaveSale().

Los Adaptadores (Adapters): Son los cables que conectan el mundo real a los puertos.

Adaptador de Entrada: FastAPI recibe los requests del frontend React y "empuja" datos al Core.

Adaptador de Salida: SQLAlchemy recibe la orden de guardar y la escribe en MariaDB.

Diseño de Base de Datos (Esquema Senior)
Para un sistema POS que debe manejar historial de precios y stock crítico, estas son las columnas esenciales para cada tabla en MariaDB:

1. Tabla: products (El catálogo)
Columna,Tipo,Descripción
id,UUID / INT,Clave primaria.
barcode,VARCHAR(50),Indexado. El código EAN-13 del producto.
name,VARCHAR(250),FullText Index. Nombre para búsqueda rápida.
category_id,INT,FK a categorías.
current_cost,"DECIMAL(12,2)",Último costo de compra del proveedor.
margin_percent,"DECIMAL(5,2)",Porcentaje de ganancia (ej: 35.00).
current_price,"DECIMAL(12,2)",Precio de venta actual (calculado).
min_stock,INT,Alerta de stock crítico.

2. Tabla: price_history (El radar de inflación)
Columna,Tipo,Descripción
id,INT,PK.
product_id,INT,FK a products.
old_cost,"DECIMAL(12,2)",Costo anterior.
new_cost,"DECIMAL(12,2)",Costo nuevo tras el aumento.
updated_at,DATETIME,Fecha y hora exacta del cambio.

3. Tabla: sales (Cabecera de Venta)
Columna,Tipo,Descripción
id,UUID,PK.
timestamp,DATETIME,Momento de la venta.
total_amount,"DECIMAL(12,2)",Suma total cobrada.
payment_method,ENUM,"Efectivo, Débito, Transferencia."
cash_close_id,INT,FK al Arqueo de Caja diario.

4. Tabla: sale_items (Detalle de Venta)
Columna,Tipo,Descripción
id,INT,PK.
sale_id,UUID,FK a sales.
product_id,INT,FK a products.
quantity,INT,Cantidad vendida.
price_at_sale,"DECIMAL(12,2)",Crítico: El precio al que se vendió en ESE momento.

Gemini ha dicho
¡Excelente! Como Arquitecto, me encanta que quieras profundizar en el "Por qué" antes del "Cómo". Entender la Arquitectura Hexagonal es lo que diferencia a un programador de un Ingeniero de Software que construye sistemas que duran 10 años.

⬢ ¿Qué es la Arquitectura Hexagonal (Ports & Adapters)?
El concepto central es la Independencia. Imaginá que tu lógica de negocio (cómo calculás el precio de un alfajor con 15% de inflación) es un motor. La Arquitectura Hexagonal dice que ese motor debe funcionar igual si lo conectás a una carcasa de Windows (PySide6), a una página web (FastAPI) o si lo probás solo en un banco de pruebas (Unit Tests).

Los 3 Componentes Clave:
El Core (Dominio): Está en el centro. Aquí viven las reglas del kiosco. No sabe qué es una base de datos ni qué es una ventana. Es Python puro.

Los Puertos (Ports): Son "enchufes" o interfaces. El Core dice: "Yo necesito guardar una venta, no me importa cómo". Define una interfaz SaveSale().

Los Adaptadores (Adapters): Son los cables que conectan el mundo real a los puertos.

Adaptador de Entrada: PySide6 captura el teclado y "empuja" datos al Core.

Adaptador de Salida: SQLAlchemy recibe la orden de guardar y la escribe en MariaDB.

¿Por qué te sirve para el Kiosco? Porque si mañana MariaDB se vuelve lenta con 50,000 productos, solo cambiás el Adaptador de Persistencia (por ejemplo a PostgreSQL) y no tocás ni una sola línea de código de tu lógica de ventas.

🗄️ Diseño de Base de Datos (Esquema Senior)
Para un sistema POS que debe manejar historial de precios y stock crítico, estas son las columnas esenciales para cada tabla en MariaDB:

1. Tabla: products (El catálogo)
Columna	Tipo	Descripción
id	UUID / INT	Clave primaria.
barcode	VARCHAR(50)	Indexado. El código EAN-13 del producto.
name	VARCHAR(250)	FullText Index. Nombre para búsqueda rápida.
category_id	INT	FK a categorías.
current_cost	DECIMAL(12,2)	Último costo de compra del proveedor.
margin_percent	DECIMAL(5,2)	Porcentaje de ganancia (ej: 35.00).
current_price	DECIMAL(12,2)	Precio de venta actual (calculado).
min_stock	INT	Alerta de stock crítico.

2. Tabla: price_history (El radar de inflación)
Columna	Tipo	Descripción
id	INT	PK.
product_id	INT	FK a products.
old_cost	DECIMAL(12,2)	Costo anterior.
new_cost	DECIMAL(12,2)	Costo nuevo tras el aumento.
updated_at	DATETIME	Fecha y hora exacta del cambio.

3. Tabla: sales (Cabecera de Venta)
Columna	Tipo	Descripción
id	UUID	PK.
timestamp	DATETIME	Momento de la venta.
total_amount	DECIMAL(12,2)	Suma total cobrada.
payment_method	ENUM	Efectivo, Débito, Transferencia.
cash_close_id	INT	FK al Arqueo de Caja diario.

4. Tabla: sale_items (Detalle de Venta)
Columna	Tipo	Descripción
id	INT	PK.
sale_id	UUID	FK a sales.
product_id	INT	FK a products.
quantity	INT	Cantidad vendida.
price_at_sale	DECIMAL(12,2)	Crítico: El precio al que se vendió en ESE momento.

5. Tabla: stock_movements (Auditoría de Stock)
Columna,Tipo,Descripción
id,INT,PK.
product_id,INT,FK a products.
quantity,INT,"Cantidad (positiva para compra, negativa para venta)."
reason,VARCHAR(50),"""VENTA"", ""COMPRA"", ""ROTURA"", ""AJUSTE""."



Stack Tecnológico Completo:

Lenguaje y Base de Desarrollo
Python 3.12+:
Pydantic v2: Lo usaremos en la capa de Aplicación para validar que los datos que entran (desde la UI o un Excel) sean correctos antes de que lleguen al Core. Es extremadamente rápido (escrito en Rust).

Interfaz de Usuario (The Desktop Adapter)
PySide6 (Qt for Python): Es la versión oficial de Qt. A diferencia de Tkinter (muy simple) o CustomTkinter, PySide6 permite crear interfaces de grado industrial que se sienten nativas en Windows 11. Soporta QSS (estilos tipo CSS) para que el POS sea visualmente moderno.

Qt Designer: Permite prototipar las ventanas de forma visual, separando el diseño del comportamiento lógico.

Persistencia y Datos (The Infrastructure)
MariaDB (Community Server): Es la única base de datos del sistema y corre en el servidor central junto a (o cerca de) la API. A diferencia de SQLite, es un servidor real: soporta escrituras concurrentes de varias cajas con bloqueo por fila (InnoDB), múltiples workers de uvicorn, índice FullText para la búsqueda por nombre (meta < 50 ms con 5.000 productos), backups con mariadb-dump y réplicas. SQLite fue descartado: limita a una escritura a la vez y a un solo worker, no tiene FullText y obligaba a mantener dos dialectos y una sincronización de fin de día.

SQLAlchemy 2.0 (ORM): Usaremos el Mapeo Imperativo. Esto nos permite desacoplar las tablas de la base de datos de nuestras clases de Python. Si mañana decidís subir la base de datos a la nube (AWS/Azure), solo cambiás la cadena de conexión.

Alembic: Es el sistema de "Control de Versiones" para la base de datos. Si agregás una columna "Descuento" a los productos, Alembic actualiza la base de datos del servidor sin borrar sus datos. Las migraciones se escriben solo para MariaDB y se aplican como paso de despliegue (poetry run alembic upgrade head), una sola vez y antes de levantar el servidor. La aplicación no migra al arrancar: verifica que el esquema esté en la última revisión y, si no, se detiene.

Procesamiento y Performance
Polars: Reemplaza a Pandas. Para un kiosco que recibe una lista de precios de 10,000 productos de un proveedor, Polars procesa ese archivo usando todos los núcleos del procesador. Lo que en Excel tarda un minuto, en Polars tarda milisegundos.

Distribución y Despliegue
v2.0 (vigente): la aplicación se despliega en un servidor (FastAPI + uvicorn con POS_WORKERS workers, MariaDB y el bundle de frontend/dist). Las cajas solo necesitan un navegador. Nuitka e Inno Setup quedan deprecados; se conservan abajo como referencia de la v1 desktop.

[Deprecado — v1 desktop] Nuitka: No es un simple "empaquetador" como PyInstaller. Nuitka compila el código Python a C++. Esto da dos beneficios:

Velocidad: El código corre más rápido.

Seguridad: Hace que sea muy difícil para un tercero "robar" tu código fuente o crackear el sistema.

[Deprecado — v1 desktop] Inno Setup: Es la herramienta estándar para crear instaladores .exe profesionales en Windows. Permite instalar MariaDB como un servicio automáticamente durante la instalación del POS.
