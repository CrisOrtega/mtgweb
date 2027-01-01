# MTG Set Explorer & Deck Checker 🪄

Una aplicación web potente y ligera construida con **Streamlit** para explorar expansiones de Magic: The Gathering y validar la legalidad de mazos bajo reglas personalizadas (Peasant, Pauper, Block Constructed, etc.).

## 🚀 Características Principales

- **Navegador de Cartas Multilingüe**: Filtra cartas por nombre, texto de oracle, tipo, color, rareza y valor de maná. Soporta búsqueda en múltiples idiomas (Español, Inglés, Francés, Alemán, Italiano, Japonés, Chino, Ruso y Portugués).
- **Validador de Legalidad de Mazos**: Pega tu lista de mazo y verifica instantáneamente si cumple con las restricciones de formatos específicos.
- **Selector de Formatos Global**: Configuraciones predefinidas para formatos como *Peasant Ravnica*, *Fallen Empires Only*, *Homelands* y más.
- **Caché Inteligente de Imágenes**: Descarga automática de artes de cartas desde la API de Scryfall con almacenamiento local para una carga instantánea en usos posteriores.
- **Diseño Responsivo**: Interfaz optimizada para escritorio con soporte para paginación y visualización detallada.

---

## 📁 Estructura del Proyecto

```text
mtg/
├── app.py                # Interfaz de usuario (Streamlit) y manejo de estado.
├── backend.py            # Lógica de negocio, filtrado, descargas y validación.
├── requirements.txt      # Dependencias del proyecto.
├── formats.py            # Configuración de formatos y reglas de legalidad.
├── mtg_sets_json/        # Directorio de datos (archivos .json de MTGJSON).
├── card_images/          # Caché local de imágenes (auto-generado).
├── resources/            # Activos visuales (logos e iconos).
└── src/config/formats.py # Definición detallada de los formatos soportados.
```

- **`app.py`**: Gestiona la visualización, las pestañas, los filtros de la barra lateral y la sincronización de estado global entre componentes.
- **`backend.py`**: Contiene el motor de filtrado, el sistema de caché de Scryfall y el parser de mazos.

---

## 💾 Requisitos de Datos (`mtg_sets_json/`)

La aplicación utiliza datos de **MTGJSON (v5)**. Para que la aplicación funcione, debes colocar los archivos JSON de las expansiones que desees explorar en la carpeta `./mtg_sets_json/`.

1. Ve a [MTGJSON.com](https://mtgjson.com/downloads/all-sets/).
2. Descarga los archivos individuales de las expansiones (ej. `RAV.json`, `RTR.json`, `WAR.json`).
3. Colócalos en `c:\Python\mtg\mtg_sets_json\`.

La aplicación detectará automáticamente los nuevos archivos al iniciar.

---

## 🛠️ Instalación y Configuración

1. **Clonar o abrir el directorio del proyecto**:
   ```powershell
   cd c:\Python\mtg
   ```

2. **Crear y activar un entorno virtual**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\activate
   ```

3. **Instalar dependencias**:
   ```powershell
   pip install -r requirements.txt
   ```

4. **Ejecutar la aplicación**:
   ```powershell
   streamlit run app.py
   ```

---

## 📖 Guía de Uso

### Tab 1: Explorador de Cartas (Card Navigator)
- **Búsqueda Global**: El cuadro de búsqueda principal busca en el nombre y texto de oracle en todos los idiomas soportados.
- **Filtros Avanzados**:
  - **Color**: Elige colores específicos y alterna entre coincidencia "Exacta" o "Contiene".
  - **Tipo de Carta**: Filtro multilingüe (ej. buscar "Criatura" o "Creature" funciona por igual).
  - **Rareza**: Filtra por Común, Infrecuente, Rara o Mítica.
- **Paginación**: Navega a través de los resultados (20 cartas por página) para mantener un rendimiento fluido.

### Tab 2: Validador de Mazos (Deck Checker)
- **Formato del Mazo**: Pega tu lista en formato estándar (ej. `4 Azorius Charm`). Soporta encabezados como `// Sideboard` para separar el mazo principal del banquillo.
- **Reglas de Validación**:
  - Configura los sets legales y las rarezas permitidas.
  - Establece límites máximos de copias (por defecto 4, ignorando tierras básicas).
  - Opción para limitar el número total de cartas infrecuentes (útil para formatos tipo Peasant).

---

## 🖼️ Integración con API de Scryfall

La aplicación cumple con las directrices de Scryfall para desarrolladores:
- **Caché Local**: Las imágenes se descargan una sola vez y se guardan en `card_images/`.
- **User-Agent**: Se utiliza un identificador personalizado (`MTGSetExplorer/1.0`).
- **Rate Limiting**: Se incluye un retardo de `0.1s` entre peticiones para respetar los límites de la API.

---

## 🔧 Referencia Técnica (Funciones Core)

### `backend.py`
- `load_all_sets()`: Carga y procesa todos los archivos JSON, indexando nombres y textos en múltiples idiomas.
- `filter_cards(...)`: Motor de búsqueda optimizado que aplica filtros lógicos a la base de datos en memoria.
- `get_card_image(scryfall_id)`: Gestiona la lógica de "Disk-First" para mostrar imágenes.
- `check_deck_legality(...)`: Analiza texto plano y genera un reporte detallado de legalidad, identificando cartas no permitidas o excesos de copias.
