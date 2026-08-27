# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError



class ApprovalProductLine(models.Model):
    _inherit = 'approval.product.line'

    quantity = fields.Float("Quantity", default=1.0, digits='Product Unit of Measure')
    total_to_pay = fields.Float(compute='_compute_amount_to_pay', inverse="_inverse_compute_amount_to_pay",
                                   string='Amount to Pay')

    @api.depends('quantity', 'amount')
    def _compute_amount_to_pay(self):
        for rec in self:
            if rec.quantity:
                rec.total_to_pay = rec.quantity * rec.amount

    @api.depends('total_to_pay')
    def _inverse_compute_amount_to_pay(self):
        for rec in self:
            if rec.amount > 0:
                if rec.purchase_line_id and rec.total_to_pay > rec.purchase_line_id.price_subtotal:
                    raise ValidationError(_("You can't add more than the Purchase Order Amount"))
                rec.quantity = rec.total_to_pay / rec.amount