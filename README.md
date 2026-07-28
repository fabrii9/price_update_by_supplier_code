# Actualización Masiva de Precios por Código de Proveedor

## 📋 Descripción

Módulo para Odoo 18 que permite actualizar precios de productos de forma masiva usando archivos Excel, **sin usar IDs externos** y **sin el importador nativo de Odoo**.

El módulo identifica productos exclusivamente por el campo `supplier_code` y actualiza el campo `list_price`.

## 🎯 Objetivo

Resolver el problema del importador nativo de Odoo que:
- Intenta crear productos nuevos cuando no encuentra IDs externos
- Exige el campo `name` obligatoriamente
- No permite actualizar solo precios de forma segura

## ✨ Características Principales

### 🔍 Matching Inteligente
- Busca productos **exclusivamente por `supplier_code`**
- NO crea productos nuevos bajo ninguna circunstancia
- Detecta y reporta códigos duplicados en la base de datos
- **Valida el proveedor**: con un proveedor seteado, solo actualiza productos
  que lo tengan en la solapa Compras; el resto se reporta como error y no se modifica

### 📊 Procesamiento Robusto
- **Transaccional por fila**: Un error no aborta todo el proceso
- Usa savepoints para aislar cada operación
- Validaciones exhaustivas:
  - Archivo Excel válido
  - Estructura correcta (2 columnas)
  - Precios válidos (no negativos, formato numérico)
  - Códigos de proveedor únicos

### 📈 Log y Trazabilidad Completa
- Registra **cada operación** en base de datos
- Información capturada:
  - Código de proveedor
  - Producto encontrado
  - Precio anterior y nuevo
  - Cambio absoluto y porcentual
  - Estado (éxito/error)
  - Mensaje de error detallado
  - Número de fila en Excel

### 📉 Reportes y Estadísticas
- Contador de éxitos y errores
- Tasa de éxito del proceso
- Vistas filtradas por estado
- Historial completo de actualizaciones

## 🛠️ Instalación

### 1. Requisitos Previos

```bash
# Instalar la librería openpyxl (para leer archivos Excel)
pip install openpyxl
```

### 2. Instalación del Módulo

1. Copiar la carpeta `price_update_by_supplier_code` en el directorio `addons`
2. Reiniciar el servidor Odoo
3. Actualizar la lista de aplicaciones
4. Buscar "Actualización Masiva de Precios" e instalar

## 📖 Uso

### 1. Preparar el Archivo Excel

Crear un archivo Excel (.xlsx) con exactamente **2 columnas**:

```
| supplier_code | list_price |
|---------------|------------|
| PROD001       | 150.50     |
| PROD002       | 89.99      |
| PROD003       | 250.00     |
```

**Importante:**
- La primera fila debe contener los encabezados
- `supplier_code`: Código único del proveedor (debe existir en Odoo)
- `list_price`: Nuevo precio de venta

### 2. Ejecutar el Proceso

**Opción A: Desde la vista de productos**

1. Ir a **Inventario → Productos → Productos**
2. Clic en **Acción → Actualizar Precios Masivos**
3. Subir el archivo Excel
4. Clic en **Procesar Archivo**

**Opción B: Desde un producto individual**

1. Abrir cualquier producto
2. Clic en el botón **Actualizar Precios Masivos**
3. Subir el archivo Excel
4. Clic en **Procesar Archivo**

### 3. Revisar Resultados

El wizard mostrará:
- **Total de filas procesadas**
- **Actualizaciones exitosas** (contador)
- **Errores** (contador)
- **Tasa de éxito** (porcentaje)

En las pestañas podrás ver:
- **Logs de Actualización**: Todas las operaciones
- **Solo Errores**: Filas que fallaron
- **Solo Éxitos**: Filas actualizadas correctamente

### 4. Consultar Historial

Ver todas las actualizaciones históricas:

1. Ir a **Inventario → Historial de Actualizaciones**
2. Filtrar por fecha, estado, etc.
3. Agrupar por proceso, fecha o estado

## 🔧 Arquitectura Técnica

### Estructura del Módulo

```
price_update_by_supplier_code/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── price_update_log.py       # Modelo de log
├── wizards/
│   ├── __init__.py
│   └── price_update_wizard.py    # Wizard de carga
├── views/
│   ├── price_update_log_views.xml
│   ├── price_update_wizard_views.xml
│   └── product_template_views.xml
├── security/
│   └── ir.model.access.csv
└── README.md
```

### Modelos

#### `price.update.wizard` (Model)
- Maneja la carga del archivo Excel
- Procesa cada fila individualmente
- Gestiona transacciones con savepoints
- Genera estadísticas del proceso
- **Persistente**: Se guarda historial de todos los procesos

#### `price.update.log` (Model)
- Persiste cada operación
- Almacena resultado (éxito/error)
- Permite auditoría completa
- Campos calculados para análisis

### Decisiones de Diseño

#### 1. **Savepoints por Fila**
```python
with self.env.cr.savepoint():
    # Actualizar producto
    # Si falla, solo se revierte esta operación
```
✅ **Ventaja**: Errores individuales no bloquean todo el proceso

#### 2. **Validaciones en Cascada**
```python
# 1. Validar archivo y librería
# 2. Validar estructura Excel
# 3. Por cada fila:
#    a. Validar supplier_code
#    b. Validar precio
#    c. Buscar producto
#    d. Detectar duplicados
#    e. Actualizar
```
✅ **Ventaja**: Mensajes de error específicos y útiles

#### 3. **Log Persistente vs Temporal**
Se eligió un modelo persistente (`Model`) en lugar de logs en memoria o archivos.

✅ **Ventajas**:
- Auditoría completa
- Consultas históricas
- Análisis de cambios
- Trazabilidad regulatoria

#### 4. **Sin IDs Externos**
El módulo usa búsqueda directa por `supplier_code`:
```python
products = self.env['product.template'].search([
    ('supplier_code', '=', supplier_code)
])
```
✅ **Ventaja**: 
- No depende de IDs externos
- Proceso más simple
- Menos propenso a errores

## 🚀 Optimización para Producción

### Para archivos con miles de filas:

#### Optimización 1: Caché de Productos
```python
# Precarga de productos en memoria
products_cache = {p.supplier_code: p for p in self.env['product.template'].search([])}
```

#### Optimización 2: Batch Updates
```python
# Actualizar en lotes con SQL directo
self.env.cr.execute("""
    UPDATE product_template 
    SET list_price = %s 
    WHERE supplier_code = %s
""", values_list)
```

#### Optimización 3: Procesamiento Asíncrono
```python
# Usar queue_job para procesos largos
@job
def process_price_update(self, file_data):
    # Procesar en background
```

## 🔒 Seguridad

### Permisos por Rol

| Rol | price.update.log | price.update.wizard |
|-----|------------------|---------------------|
| **Usuario de Inventario** | Lectura | Lectura |
| **Gestor de Inventario** | Completo | Completo |

Los usuarios normales pueden ver logs pero solo los gestores pueden actualizar precios.

## ⚠️ Consideraciones Importantes

### ✅ El Módulo:
- Actualiza solo productos existentes
- Valida precios y códigos
- Registra todos los intentos
- Es transaccional por fila
- Maneja errores gracefully

### ❌ El Módulo NO:
- Crea productos nuevos
- Modifica otros campos del producto
- Actualiza variantes individuales
- Trabaja con IDs externos
- Usa el importador nativo

## 🐛 Manejo de Errores

### Errores Comunes y Soluciones

#### Error: "La librería openpyxl no está instalada"
```bash
pip install openpyxl
```

#### Error: "Producto no encontrado con este código de proveedor"
- Verificar que el `supplier_code` exista en Odoo
- Revisar mayúsculas/minúsculas
- Eliminar espacios en blanco

#### Error: "Código de proveedor duplicado"
- Significa que múltiples productos tienen el mismo `supplier_code`
- Debe corregirse en la base de datos antes de actualizar

#### Error: "El producto no pertenece al proveedor"
- El código matcheó un producto que NO tiene el proveedor seteado en la solapa Compras
- El precio NO se modificó
- Verificar que el código corresponda a ese proveedor o cargar el proveedor en el producto

#### Error: "Precio inválido"
- Verificar que sea un número
- No usar separadores de miles
- Usar punto (.) como separador decimal

## 📊 Casos de Uso

### Caso 1: Actualización de Lista de Precios
```
Escenario: El proveedor envía nueva lista con 500 productos
Solución: Cargar Excel con supplier_code y nuevos precios
Resultado: Actualización masiva en segundos con log completo
```

### Caso 2: Ajuste de Precios por Inflación
```
Escenario: Incrementar precios 15% en 1000 productos
Solución: Exportar precios actuales, calcular nuevos en Excel, importar
Resultado: Precios actualizados con trazabilidad del cambio porcentual
```

### Caso 3: Corrección de Errores
```
Escenario: Se detectaron 50 precios incorrectos
Solución: Preparar Excel solo con esos 50 productos
Resultado: Corrección rápida sin afectar otros productos
```

## 🔄 Workflow Completo

```
1. Usuario prepara Excel
   ↓
2. Carga archivo en wizard
   ↓
3. Sistema valida estructura
   ↓
4. Por cada fila:
   - Busca producto
   - Valida datos
   - Actualiza precio
   - Registra en log
   ↓
5. Muestra resumen
   ↓
6. Usuario revisa logs
   ↓
7. Historial queda guardado
```

## 📝 Licencia

LGPL-3

## 👨‍💻 Autor

Fabrizio - Mundo Limpio

## 🤝 Soporte

Para reportar bugs o solicitar features, contactar al equipo de desarrollo.

---

**Versión**: 18.0.1.0.0  
**Compatible con**: Odoo 18.0  
**Última actualización**: Enero 2026
