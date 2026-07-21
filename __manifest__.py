# -*- coding: utf-8 -*-
{
    'name': 'Actualización Masiva de Precios por Código de Proveedor',
    'version': '18.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'Actualiza precios masivos usando supplier_code sin IDs externos',
    'description': """
        Actualización Masiva de Precios
        ================================
        
        Permite actualizar precios de productos de forma masiva mediante 
        archivo Excel, usando el campo supplier_code como identificador único.
        
        Características principales:
        ---------------------------
        * Matching exclusivo por supplier_code (sin IDs externos)
        * Actualización transaccional por fila (no aborta todo el proceso)
        * Log detallado de cada operación (éxitos y errores)
        * NO crea productos nuevos
        * Manejo robusto de errores
        * Pensado para entornos productivos con miles de productos
        
        Uso:
        ----
        1. Ir a Inventario → Productos
        2. Hacer clic en "Actualizar Precios Masivos"
        3. Subir archivo Excel con columnas: supplier_code | list_price
        4. Revisar log de resultados
    """,
    'author': 'Fabrizio',
    'website': 'https://www.mundolimpio.com',
    'license': 'LGPL-3',
    'depends': [
        'product',
        'stock',
        'purchase',
    ],
    'external_dependencies': {
        'python': ['openpyxl'],
    },
    'data': [
        'security/ir.model.access.csv',
        'views/price_update_log_views.xml',
        'wizards/price_update_wizard_views.xml',
        'views/product_template_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
