# -*- coding: utf-8 -*-
from odoo import api, fields, models


class PriceUpdateLog(models.Model):
    """
    Modelo para registrar cada operación de actualización de precios.
    Permite trazabilidad completa de qué se actualizó, cuándo y con qué resultado.
    """
    _name = 'price.update.log'
    _description = 'Log de Actualización de Precios'
    _order = 'create_date desc, id desc'
    _rec_name = 'supplier_code'

    # Relación con el wizard que generó este log
    wizard_id = fields.Many2one(
        'price.update.wizard',
        string='Proceso de Actualización',
        required=True,
        ondelete='cascade',
        index=True,
        help='Wizard que generó este registro de log'
    )
    
    # Identificación del producto
    supplier_code = fields.Char(
        string='Código de Proveedor',
        required=True,
        index=True,
        help='Código del proveedor del producto (supplier_code)'
    )
    
    product_id = fields.Many2one(
        'product.template',
        string='Producto',
        ondelete='set null',
        help='Producto encontrado y actualizado (si existe)'
    )
    
    # Precios
    old_price = fields.Float(
        string='Precio Anterior',
        digits='Product Price',
        help='Precio de lista antes de la actualización'
    )
    
    new_price = fields.Float(
        string='Precio Nuevo',
        digits='Product Price',
        required=True,
        help='Precio de lista que se intentó establecer'
    )
    
    # Estado de la operación
    status = fields.Selection([
        ('success', 'Éxito'),
        ('error', 'Error'),
    ], string='Estado', required=True, default='error', index=True)
    
    error_message = fields.Text(
        string='Mensaje de Error',
        help='Descripción del error si la operación falló'
    )
    
    # Información adicional
    row_number = fields.Integer(
        string='Fila Excel',
        help='Número de fila en el archivo Excel (para referencia)'
    )
    
    # Computed fields para mejor UX
    price_change = fields.Float(
        string='Cambio de Precio',
        compute='_compute_price_change',
        store=True,
        digits='Product Price',
        help='Diferencia entre precio nuevo y anterior'
    )
    
    price_change_percent = fields.Float(
        string='% Cambio',
        compute='_compute_price_change',
        store=True,
        digits=(12, 2),
        help='Porcentaje de cambio de precio'
    )
    
    # Campo de moneda para widgets monetarios
    currency_id = fields.Many2one(
        'res.currency',
        string='Moneda',
        related='product_id.currency_id',
        readonly=True,
        help='Moneda del producto'
    )
    
    @api.depends('old_price', 'new_price')
    def _compute_price_change(self):
        """Calcula el cambio absoluto y porcentual del precio"""
        for record in self:
            record.price_change = record.new_price - record.old_price
            if record.old_price:
                record.price_change_percent = (
                    (record.new_price - record.old_price) / record.old_price * 100
                )
            else:
                record.price_change_percent = 0.0
    
    def name_get(self):
        """Mejora la visualización del registro"""
        result = []
        for record in self:
            name = f"{record.supplier_code} - {dict(record._fields['status'].selection).get(record.status)}"
            result.append((record.id, name))
        return result
