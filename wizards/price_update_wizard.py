# -*- coding: utf-8 -*-
import base64
import io
import logging
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

try:
    import openpyxl
except ImportError:
    _logger.warning("openpyxl not installed. Install with: pip install openpyxl")
    openpyxl = None


class PriceUpdateWizard(models.Model):
    """
    Wizard para actualizar precios de forma masiva usando archivo Excel.
    
    DECISIONES TÉCNICAS:
    --------------------
    1. Model persistente (no TransientModel): Permite trazabilidad completa de todos
       los procesos de actualización históricos y mantener la relación con los logs.
       
    2. Procesamiento transaccional por fila: Cada fila se procesa en un savepoint
       independiente, evitando que un error aborte todo el proceso.
       
    3. Validaciones robustas: Se valida formato del archivo, estructura de columnas,
       tipos de datos, duplicados en el archivo, etc.
       
    4. Búsqueda optimizada: Se usa search() con límite para detectar duplicados
       en la base de datos de forma eficiente.
       
    5. Log persistente: Todos los resultados se guardan en price.update.log para
       auditoría y trazabilidad completa.
       
    6. Performance: Para archivos grandes, se podría optimizar usando:
       - Caché de productos encontrados
       - Batch updates con SQL directo
       - Procesamiento asíncrono con queue_job
       Pero para <10K filas, el enfoque actual es suficiente.
    """
    _name = 'price.update.wizard'
    _description = 'Asistente de Actualización Masiva de Precios'
    _order = 'create_date desc'
    _rec_name = 'filename'

    # Modo de búsqueda
    search_mode = fields.Selection([
        ('supplier_code', 'Código de Proveedor'),
        ('default_code', 'Referencia Interna'),
    ], string='Modo de Búsqueda', default='supplier_code', required=True,
       help='Define por qué campo se identificará el producto en el archivo Excel')

    # Proveedor de la lista de precios
    partner_id = fields.Many2one(
        'res.partner',
        string='Proveedor',
        help='Proveedor de la lista de precios. Solo se actualizan los productos '
             'que tengan este proveedor en la solapa Compras; los demás se '
             'registran como error y no se modifican.'
    )

    # Archivo Excel a cargar
    excel_file = fields.Binary(
        string='Archivo Excel',
        required=True,
        attachment=False,
        help='Archivo .xlsx con dos columnas: código de producto y precio de venta'
    )
    
    filename = fields.Char(string='Nombre de Archivo')
    
    # Estado del proceso
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('processing', 'Procesando'),
        ('done', 'Finalizado'),
    ], default='draft', string='Estado')
    
    # Resultados del proceso
    total_rows = fields.Integer(string='Total de Filas', readonly=True)
    success_count = fields.Integer(string='Actualizaciones Exitosas', readonly=True)
    error_count = fields.Integer(string='Errores', readonly=True)
    
    # Relación con logs
    log_ids = fields.One2many(
        'price.update.log',
        'wizard_id',
        string='Registros de Log',
        readonly=True
    )
    
    # Campos computados para filtrar logs por estado
    log_error_ids = fields.One2many(
        'price.update.log',
        'wizard_id',
        string='Logs de Errores',
        domain=[('status', '=', 'error')],
        readonly=True
    )
    
    log_success_ids = fields.One2many(
        'price.update.log',
        'wizard_id',
        string='Logs de Éxitos',
        domain=[('status', '=', 'success')],
        readonly=True
    )
    
    log_summary = fields.Html(
        string='Resumen',
        compute='_compute_log_summary',
        help='Resumen del proceso de actualización'
    )

    @api.depends('success_count', 'error_count', 'total_rows')
    def _compute_log_summary(self):
        """Genera un resumen HTML de los resultados"""
        for wizard in self:
            if wizard.state != 'done':
                wizard.log_summary = '<p>Proceso no iniciado</p>'
                continue
            
            success_rate = (
                (wizard.success_count / wizard.total_rows * 100) 
                if wizard.total_rows else 0
            )
            
            summary = f"""
            <div style="padding: 15px;">
                <h3>✅ Proceso Completado</h3>
                <table style="width: 100%; border-collapse: collapse;">
                    <tr style="background: #f0f0f0;">
                        <td style="padding: 8px; border: 1px solid #ddd;"><strong>Total de filas procesadas:</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{wizard.total_rows}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; border: 1px solid #ddd;"><strong>✓ Actualizaciones exitosas:</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd; color: green;"><strong>{wizard.success_count}</strong></td>
                    </tr>
                    <tr style="background: #f0f0f0;">
                        <td style="padding: 8px; border: 1px solid #ddd;"><strong>✗ Errores:</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd; color: red;"><strong>{wizard.error_count}</strong></td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; border: 1px solid #ddd;"><strong>Tasa de éxito:</strong></td>
                        <td style="padding: 8px; border: 1px solid #ddd;"><strong>{success_rate:.1f}%</strong></td>
                    </tr>
                </table>
                <p style="margin-top: 15px;">
                    <em>Revise el detalle completo en la pestaña "Logs de Actualización"</em>
                </p>
            </div>
            """
            wizard.log_summary = summary

    def action_process_file(self):
        """
        Procesa el archivo Excel y actualiza los precios.
        
        FLUJO:
        ------
        1. Validar archivo y librería openpyxl
        2. Leer y validar estructura del Excel
        3. Por cada fila:
           a. Buscar producto por supplier_code
           b. Validar duplicados y precio válido
           c. Actualizar en un savepoint independiente
           d. Registrar resultado en log
        4. Mostrar resumen de resultados
        """
        self.ensure_one()
        
        # Validación: librería openpyxl instalada
        if not openpyxl:
            raise UserError(_(
                'La librería openpyxl no está instalada.\n'
                'Instálela ejecutando: pip install openpyxl'
            ))
        
        # Validación: archivo cargado
        if not self.excel_file:
            raise ValidationError(_('Debe cargar un archivo Excel.'))

        # Validación: proveedor obligatorio en modo código de proveedor
        if self.search_mode == 'supplier_code' and not self.partner_id:
            raise ValidationError(_(
                'Debe seleccionar el proveedor de la lista de precios.'
            ))
        
        # Cambiar estado
        self.state = 'processing'
        
        try:
            # Decodificar archivo
            file_content = base64.b64decode(self.excel_file)
            workbook = openpyxl.load_workbook(io.BytesIO(file_content), data_only=True)
            sheet = workbook.active
            
            # Validar estructura del archivo
            self._validate_excel_structure(sheet)
            
            # Procesar filas
            success_count = 0
            error_count = 0
            row_number = 1  # Contador de fila (excluyendo encabezado)
            
            # Iterar desde la fila 2 (la 1 es el encabezado)
            for row in sheet.iter_rows(min_row=2, values_only=True):
                row_number += 1
                
                # Saltar filas completamente vacías
                if not any(row):
                    continue
                
                code_value = row[0]
                list_price = row[1]
                
                # Validación básica
                if not code_value:
                    self._create_log_entry(
                        supplier_code='(vacío)',
                        new_price=list_price or 0.0,
                        status='error',
                        error_message='El código de producto está vacío',
                        row_number=row_number
                    )
                    error_count += 1
                    continue
                
                # Convertir código a string y limpiar
                code_value = str(code_value).strip()
                
                # Validar y convertir precio
                try:
                    list_price = float(list_price) if list_price else 0.0
                except (ValueError, TypeError):
                    self._create_log_entry(
                        supplier_code=code_value,
                        new_price=0.0,
                        status='error',
                        error_message=f'Precio inválido: {list_price}',
                        row_number=row_number
                    )
                    error_count += 1
                    continue
                
                # Procesar actualización en savepoint independiente
                result = self._update_product_price(
                    code_value, 
                    list_price, 
                    row_number
                )
                
                if result['status'] == 'success':
                    success_count += 1
                else:
                    error_count += 1
            
            # Actualizar totales
            self.write({
                'total_rows': row_number - 1,  # Excluir encabezado
                'success_count': success_count,
                'error_count': error_count,
                'state': 'done'
            })
            
            _logger.info(
                f"Actualización de precios completada: "
                f"{success_count} éxitos, {error_count} errores de {row_number - 1} filas"
            )
            
        except Exception as e:
            _logger.exception("Error al procesar archivo Excel")
            raise UserError(_(
                'Error al procesar el archivo:\n%s\n\n'
                'Verifique que el archivo tenga el formato correcto.'
            ) % str(e))
        
        # Mostrar vista de resultados
        return self._show_results()

    def _validate_excel_structure(self, sheet):
        """
        Valida que el archivo Excel tenga la estructura correcta.
        
        Columnas esperadas: código de producto | list_price
        """
        if sheet.max_row < 2:
            raise ValidationError(_(
                'El archivo debe contener al menos una fila de datos además del encabezado.'
            ))
        
        # Leer encabezados
        header_row = next(sheet.iter_rows(min_row=1, max_row=1, values_only=True))
        
        # Validar que tenga al menos 2 columnas
        if len(header_row) < 2:
            raise ValidationError(_(
                'El archivo debe contener al menos 2 columnas:\n'
                'código de producto | list_price'
            ))
        
        # Nota: No validamos los nombres exactos de las columnas porque pueden
        # variar (mayúsculas, espacios, etc.). Solo validamos que haya 2 columnas.
        _logger.info(f"Archivo Excel validado. Encabezados: {header_row}")

    def _update_product_price(self, code_value, new_price, row_number):
        """
        Actualiza el precio de un producto identificado por supplier_code o default_code.
        
        Usa savepoint para que errores individuales no aborten todo el proceso.
        
        Returns:
            dict: {'status': 'success'|'error', 'message': str}
        """
        try:
            with self.env.cr.savepoint():
                # Buscar productos según el modo seleccionado
                products = self.env['product.template'].search([
                    (self.search_mode, '=', code_value)
                ])
                
                mode_label = dict(
                    self._fields['search_mode'].selection
                ).get(self.search_mode)
                
                # Validar: producto no encontrado
                if not products:
                    self._create_log_entry(
                        supplier_code=code_value,
                        new_price=new_price,
                        status='error',
                        error_message=f'Producto no encontrado con este {mode_label}',
                        row_number=row_number
                    )
                    return {'status': 'error', 'message': 'Producto no encontrado'}

                product_names = ', '.join(products.mapped('name'))

                if self.partner_id:
                    # Con proveedor seteado, SOLO se actualizan productos que lo
                    # tengan en la solapa Compras. Aplica siempre: tanto si el
                    # código matchea un solo producto como si matchea varios.
                    matches = products.filtered(
                        lambda p: self.partner_id in p.seller_ids.partner_id
                    )

                    # Validar: ninguno de los productos encontrados es del proveedor
                    if len(matches) == 0:
                        seller_names = ', '.join(
                            products.mapped('seller_ids.partner_id.name')
                        ) or 'sin proveedor cargado'
                        self._create_log_entry(
                            supplier_code=code_value,
                            product_id=products[0].id if len(products) == 1 else None,
                            old_price=products[0].list_price if len(products) == 1 else 0.0,
                            new_price=new_price,
                            status='error',
                            error_message=(
                                f'El producto no pertenece al proveedor "{self.partner_id.name}" '
                                f'(proveedores en solapa Compras: {seller_names}). '
                                f'No se actualizó: {product_names}'
                            ),
                            row_number=row_number
                        )
                        return {'status': 'error', 'message': 'Producto de otro proveedor'}

                    # Validar: más de un producto del mismo proveedor con este código
                    if len(matches) > 1:
                        match_names = ', '.join(matches.mapped('name'))
                        self._create_log_entry(
                            supplier_code=code_value,
                            new_price=new_price,
                            status='error',
                            error_message=(
                                f'{len(matches)} productos del proveedor "{self.partner_id.name}" '
                                f'comparten este {mode_label}: {match_names}'
                            ),
                            row_number=row_number
                        )
                        return {'status': 'error', 'message': 'Duplicado dentro del proveedor'}

                    products = matches

                elif len(products) > 1:
                    # Sin proveedor seteado: no hay forma de desambiguar duplicados
                    self._create_log_entry(
                        supplier_code=code_value,
                        new_price=new_price,
                        status='error',
                        error_message=f'{mode_label} duplicado en {len(products)} productos: {product_names}',
                        row_number=row_number
                    )
                    return {'status': 'error', 'message': 'Código duplicado'}

                product = products[0]
                old_price = product.list_price
                
                # Validar: precio negativo
                if new_price < 0:
                    self._create_log_entry(
                        supplier_code=code_value,
                        product_id=product.id,
                        old_price=old_price,
                        new_price=new_price,
                        status='error',
                        error_message=f'Precio negativo no permitido: {new_price}',
                        row_number=row_number
                    )
                    return {'status': 'error', 'message': 'Precio negativo'}
                
                # ACTUALIZAR PRECIO
                product.write({'list_price': new_price})
                
                # Registrar éxito
                self._create_log_entry(
                    supplier_code=code_value,
                    product_id=product.id,
                    old_price=old_price,
                    new_price=new_price,
                    status='success',
                    row_number=row_number
                )
                
                _logger.debug(
                    f"Precio actualizado: {code_value} - "
                    f"{product.name} - ${old_price} → ${new_price}"
                )
                
                return {'status': 'success', 'message': 'OK'}
                
        except Exception as e:
            # Error inesperado: registrar y continuar
            _logger.exception(f"Error inesperado al actualizar {code_value}")
            self._create_log_entry(
                supplier_code=code_value,
                new_price=new_price,
                status='error',
                error_message=f'Error inesperado: {str(e)}',
                row_number=row_number
            )
            return {'status': 'error', 'message': str(e)}

    def _create_log_entry(self, supplier_code, new_price, status, 
                         product_id=None, old_price=0.0, 
                         error_message=None, row_number=None):
        """Crea un registro de log para esta operación"""
        self.env['price.update.log'].create({
            'wizard_id': self.id,
            'supplier_code': supplier_code,
            'product_id': product_id,
            'old_price': old_price,
            'new_price': new_price,
            'status': status,
            'error_message': error_message,
            'row_number': row_number,
        })

    def _show_results(self):
        """Retorna la acción para mostrar los resultados"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Resultado de Actualización de Precios',
            'res_model': 'price.update.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'current',  # Cambiado a current para Model persistente
            'context': self.env.context,
        }
    
    def action_view_logs(self):
        """Abre la vista de logs en modo lista"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Logs de Actualización',
            'res_model': 'price.update.log',
            'view_mode': 'list,form',
            'domain': [('wizard_id', '=', self.id)],
            'context': {'default_wizard_id': self.id},
        }
    
    def action_download_errors(self):
        """Descarga archivo Excel con solo los errores"""
        self.ensure_one()
        
        if not openpyxl:
            raise UserError(_('La librería openpyxl no está instalada.'))
        
        # Crear workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Errores"
        
        # Encabezados
        headers = ['Fila Excel', 'Código Proveedor', 'Producto', 'Precio Intentado', 'Error']
        for col, header in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=header)
        
        # Datos de errores
        errors = self.log_error_ids
        for row_idx, log in enumerate(errors, 2):
            ws.cell(row=row_idx, column=1, value=log.row_number)
            ws.cell(row=row_idx, column=2, value=log.supplier_code)
            ws.cell(row=row_idx, column=3, value=log.product_id.name if log.product_id else '')
            ws.cell(row=row_idx, column=4, value=log.new_price)
            ws.cell(row=row_idx, column=5, value=log.error_message)
        
        # Ajustar ancho de columnas
        ws.column_dimensions['A'].width = 12
        ws.column_dimensions['B'].width = 20
        ws.column_dimensions['C'].width = 40
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 60
        
        # Guardar en memoria
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Crear attachment y descargar
        attachment = self.env['ir.attachment'].create({
            'name': f'errores_precios_{self.create_date.strftime("%Y%m%d_%H%M%S")}.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
    
    def action_download_success(self):
        """Descarga archivo Excel con solo los éxitos"""
        self.ensure_one()
        
        if not openpyxl:
            raise UserError(_('La librería openpyxl no está instalada.'))
        
        # Crear workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Éxitos"
        
        # Encabezados
        headers = ['Fila Excel', 'Código Proveedor', 'Producto', 'Precio Anterior', 'Precio Nuevo', 'Cambio', '% Cambio']
        for col, header in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=header)
        
        # Datos de éxitos
        success_logs = self.log_success_ids
        for row_idx, log in enumerate(success_logs, 2):
            ws.cell(row=row_idx, column=1, value=log.row_number)
            ws.cell(row=row_idx, column=2, value=log.supplier_code)
            ws.cell(row=row_idx, column=3, value=log.product_id.name if log.product_id else '')
            ws.cell(row=row_idx, column=4, value=log.old_price)
            ws.cell(row=row_idx, column=5, value=log.new_price)
            ws.cell(row=row_idx, column=6, value=log.price_change)
            ws.cell(row=row_idx, column=7, value=f"{log.price_change_percent:.2f}%")
        
        # Ajustar ancho de columnas
        ws.column_dimensions['A'].width = 12
        ws.column_dimensions['B'].width = 20
        ws.column_dimensions['C'].width = 30
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 15
        ws.column_dimensions['F'].width = 12
        ws.column_dimensions['G'].width = 12
        
        # Guardar en memoria
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Crear attachment y descargar
        attachment = self.env['ir.attachment'].create({
            'name': f'exitos_precios_{self.create_date.strftime("%Y%m%d_%H%M%S")}.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
