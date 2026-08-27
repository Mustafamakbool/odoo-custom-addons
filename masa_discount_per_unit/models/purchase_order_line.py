# -*- coding: utf-8 -*-

from odoo import api, fields, models


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    discount_per_unit = fields.Float(
        string="Discount Per Unit"
    )

    total_discount = fields.Float(
        string='Total Discount',
        compute='_compute_total_discount',
        store=True,
        readonly=True,
    )
    discount = fields.Float(
        string="Discount (%)",
        compute='_compute_discount',
        digits=(16, 10),
        store=True, readonly=False)
    @api.depends('discount_per_unit', 'product_qty')
    def _compute_total_discount(self):
        for line in self:
            line.total_discount = line.product_qty * line.discount_per_unit

    @api.depends('discount_per_unit', 'price_unit')
    def _compute_discount(self):
        for line in self:
            if line.discount_per_unit and line.price_unit:
                line.discount = (line.discount_per_unit / line.price_unit) * 100
            elif not line.discount_per_unit:
                line.discount = 0.0
    @api.onchange('discount')
    def _compute_discount_per_unit(self):
        for line in self:
            if line.discount > 0 and line.price_unit:
                line.discount_per_unit = (line.discount / 100) * line.price_unit
            else:
                line.discount_per_unit = 0.0

    @api.depends(
        'product_qty',
        'price_unit',
        'taxes_id',
        'discount',
        'discount_per_unit',
        'total_discount'
    )
    def _compute_amount(self):
        for line in self:
            effective_price = line.price_unit - line.discount_per_unit
            
            price_subtotal_before_tax = effective_price * line.product_qty
            
            taxes = line.taxes_id.compute_all(
                effective_price,
                currency=line.order_id.currency_id,
                quantity=line.product_qty,
                product=line.product_id,
                partner=line.order_id.partner_id,
            )
            
            line.update({
                'price_tax': taxes['total_included'] - taxes['total_excluded'],
                'price_total': taxes['total_included'],
                'price_subtotal': taxes['total_excluded'],
            })