# 🚀 Guía de Instalación y Uso - Paso a Paso

## ✅ PASO 1: Verificar que el módulo esté instalado

1. En Odoo, ve a **Aplicaciones**
2. Quita el filtro "Aplicaciones" (haz clic en la X del filtro)
3. En el buscador escribe: **price_update**
4. Deberías ver: **"Actualización Masiva de Precios por Código de Proveedor"**

**Estado del módulo:**
- ❌ Si dice "Instalar" → El módulo NO está instalado, haz clic en **Instalar**
- ✅ Si dice "Actualizar" o tiene el botón de 3 puntos → El módulo SÍ está instalado

---

## ✅ PASO 2: Instalar/Actualizar el módulo

### Si NO está instalado:
1. Clic en **Instalar**
2. Espera a que termine (puede tomar 10-30 segundos)

### Si YA está instalado pero hiciste cambios:
1. Clic en el módulo
2. Clic en el botón de 3 puntos (⋮) arriba a la derecha
3. Clic en **Actualizar**
4. Espera a que termine

---

## ✅ PASO 3: Refrescar el navegador

**Presiona:**
- Windows/Linux: `Ctrl + Shift + R`
- Mac: `Cmd + Shift + R`

O cierra y abre el navegador nuevamente.

---

## ✅ PASO 4: Verificar permisos de usuario

Asegúrate de que tu usuario tenga el rol: **Gestor de Inventario**

1. Ve a **Ajustes → Usuarios y Compañías → Usuarios**
2. Abre tu usuario
3. Pestaña **Derechos de Acceso**
4. Busca **Inventario** y verifica que esté en: **Administrador** o **Gestor**

---

## ✅ PASO 5: Encontrar el acceso al módulo

Después de instalar y refrescar, tienes **3 formas** de acceder:

### 🎯 Forma 1: Menú Directo (LA MÁS FÁCIL)

```
Inventario → 🔼 Importar Precios desde Excel
```

Si ves este menú, ¡PERFECTO! Haz clic ahí.

### 🎯 Forma 2: Desde Procesos

```
Inventario → Procesos de Actualización → Botón CREAR (arriba izquierda)
```

### 🎯 Forma 3: Desde un Producto

```
Inventario → Productos → Abrir cualquier producto
→ Verás botón: 📊 Actualizar Precios Masivos (en el header)
```

---

## ✅ PASO 6: Probar el módulo

### Preparar archivo de prueba

Crea un archivo Excel con este contenido:

| supplier_code | list_price |
|---------------|------------|
| TU_CODIGO_1   | 100.00     |
| TU_CODIGO_2   | 200.00     |

⚠️ **IMPORTANTE:** Usa códigos de proveedor que **YA EXISTAN** en tus productos.

### Para encontrar un código existente:

1. Ve a **Inventario → Productos**
2. Abre cualquier producto
3. Busca el campo **"Codigo de proveedor"** (supplier_code)
4. Copia ese valor y úsalo en tu Excel

### Ejecutar importación:

1. Ve a **Inventario → 🔼 Importar Precios desde Excel**
2. Sube tu archivo Excel
3. Clic en **Procesar Archivo**
4. Verás el resultado: éxitos y errores

---

## 🔍 TROUBLESHOOTING

### ❌ No veo el menú "Importar Precios desde Excel"

**Posibles causas:**
1. El módulo no está instalado → Ve a Aplicaciones y busca "price_update"
2. No refrescaste el navegador → Presiona Ctrl+Shift+R
3. No tienes permisos → Verifica que seas Gestor de Inventario
4. Estás en modo desarrollador y hay caché → Reinicia el servidor Odoo

### ❌ Dice "La librería openpyxl no está instalada"

Ejecuta en terminal:
```bash
cd /Users/fabrizio/Documents/code/odoov18-enterprise-mundolimpio
source venv/bin/activate
pip install openpyxl
```

Luego reinicia el servidor Odoo.

### ❌ Todos los productos dan error "no encontrado"

Los códigos en el Excel deben coincidir EXACTAMENTE con los `supplier_code` de tus productos en Odoo.

Para verificar:
1. Inventario → Productos
2. Abre un producto
3. Verifica el campo "Codigo de proveedor"
4. Usa ese valor exacto en tu Excel

### ❌ El botón "Acción" no muestra nada

Este es un problema conocido. Usa el **Menú Directo** en su lugar:
```
Inventario → 🔼 Importar Precios desde Excel
```

---

## 📞 Verificación Final

Ejecuta estos pasos en orden:

✅ **1.** Módulo instalado (Aplicaciones → buscar "price_update")  
✅ **2.** Navegador refrescado (Ctrl+Shift+R)  
✅ **3.** Usuario con permisos (Gestor de Inventario)  
✅ **4.** Menú visible (Inventario → 🔼 Importar Precios desde Excel)  
✅ **5.** openpyxl instalado (`pip install openpyxl`)  

Si cumples los 5 pasos, el módulo DEBE funcionar.

---

## 🆘 Si aún no funciona

Envíame esta información:

1. **Captura de pantalla** del menú de Inventario completo
2. **Estado del módulo** en Aplicaciones (captura)
3. **Resultado** de este comando en terminal:
   ```bash
   ls -la /Users/fabrizio/Documents/code/odoov18-enterprise-mundolimpio/addons/price_update_by_supplier_code/
   ```
4. **Log del servidor** cuando intentas acceder al módulo

---

**Última actualización:** 13 enero 2026
