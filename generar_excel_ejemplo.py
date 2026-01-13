# -*- coding: utf-8 -*-
"""
Script de ejemplo para generar un archivo Excel de prueba
para el módulo de actualización masiva de precios.

Este script puede usarse para probar el módulo o como referencia
para generar archivos Excel programáticamente.
"""

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
except ImportError:
    print("ERROR: openpyxl no está instalado.")
    print("Instale con: pip install openpyxl")
    exit(1)

# Crear nuevo workbook
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Actualización de Precios"

# Estilo para encabezados
header_font = Font(bold=True, color="FFFFFF")
header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
header_alignment = Alignment(horizontal="center", vertical="center")

# Escribir encabezados
ws['A1'] = 'supplier_code'
ws['B1'] = 'list_price'

# Aplicar estilos a encabezados
for cell in ['A1', 'B1']:
    ws[cell].font = header_font
    ws[cell].fill = header_fill
    ws[cell].alignment = header_alignment

# Ajustar ancho de columnas
ws.column_dimensions['A'].width = 20
ws.column_dimensions['B'].width = 15

# Datos de ejemplo
datos_ejemplo = [
    ('PROD001', 150.50),
    ('PROD002', 89.99),
    ('PROD003', 250.00),
    ('PROD004', 45.75),
    ('PROD005', 320.00),
    ('PROV-123', 99.99),
    ('PROV-456', 175.50),
    ('ABC-001', 55.00),
    ('ABC-002', 67.50),
    ('XYZ-789', 1250.00),
]

# Escribir datos
for idx, (codigo, precio) in enumerate(datos_ejemplo, start=2):
    ws[f'A{idx}'] = codigo
    ws[f'B{idx}'] = precio
    # Formato de número para precios
    ws[f'B{idx}'].number_format = '#,##0.00'

# Agregar instrucciones en otra hoja
ws_instrucciones = wb.create_sheet("Instrucciones")
ws_instrucciones.column_dimensions['A'].width = 80

instrucciones = [
    "INSTRUCCIONES DE USO",
    "",
    "1. Complete la hoja 'Actualización de Precios' con sus datos",
    "",
    "2. Columnas requeridas:",
    "   - supplier_code: Código único del proveedor (debe existir en Odoo)",
    "   - list_price: Nuevo precio de venta del producto",
    "",
    "3. Formato de datos:",
    "   - supplier_code: Texto (ej: PROD001, ABC-123)",
    "   - list_price: Número decimal (ej: 150.50, 89.99)",
    "",
    "4. Notas importantes:",
    "   - La primera fila DEBE contener los encabezados",
    "   - El supplier_code debe existir en Odoo",
    "   - El módulo NO creará productos nuevos",
    "   - Si hay errores, el proceso continuará con las otras filas",
    "",
    "5. Pasos en Odoo:",
    "   - Ir a Inventario → Productos",
    "   - Clic en 'Acción → Actualizar Precios Masivos'",
    "   - Subir este archivo",
    "   - Revisar el log de resultados",
    "",
    "6. Resultado:",
    "   - El sistema mostrará cuántos precios se actualizaron",
    "   - Se registrará un log detallado de cada operación",
    "   - Puede consultar el historial en: Inventario → Historial de Actualizaciones",
]

for idx, linea in enumerate(instrucciones, start=1):
    celda = ws_instrucciones[f'A{idx}']
    celda.value = linea
    if idx == 1:  # Título
        celda.font = Font(bold=True, size=14)
    elif linea.startswith(('1.', '2.', '3.', '4.', '5.', '6.')):  # Puntos principales
        celda.font = Font(bold=True, size=11)

# Guardar archivo
filename = 'ejemplo_actualizacion_precios.xlsx'
wb.save(filename)

print(f"✅ Archivo '{filename}' creado exitosamente!")
print(f"\nContenido:")
print(f"  - Hoja 'Actualización de Precios': {len(datos_ejemplo)} productos de ejemplo")
print(f"  - Hoja 'Instrucciones': Guía de uso completa")
print(f"\nEste archivo está listo para usar en Odoo 18")
