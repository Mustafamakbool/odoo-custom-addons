# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from functools import reduce


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    total_to_pay = fields.Monetary(compute='_compute_amount_to_pay',inverse="_inverse_compute_amount_to_pay", string='Amount to Pay')


    @api.depends('quantity', 'price_unit')
    def _compute_amount_to_pay(self):
        for rec in self:
            if rec.quantity:
                rec.total_to_pay = rec.quantity * rec.price_unit

    @api.depends('total_to_pay')
    def _inverse_compute_amount_to_pay(self):
        for rec in self:
            if rec.price_unit > 0:
                if rec.purchase_line_id:
                    # if  rec.total_to_pay > rec.amount_currency:
                    #     raise ValidationError(_("You can't add more than the Purchase Order Amount"))
                    if rec.purchase_line_id.currency_id.id == rec.move_id.currency_id.id:
                        if rec.purchase_line_id.price_unit == rec.price_unit:
                            rec.quantity = rec.total_to_pay / rec.price_unit
                    else:
                        if rec.purchase_line_id.price_unit != rec.price_unit:
                            rec.quantity = rec.total_to_pay / rec.price_unit
                else:
                    rec.quantity = rec.total_to_pay/rec.price_unit

    @api.model_create_multi
    def create(self, vals_list):
        for rec in vals_list:
            if 'price_unit' not in rec and 'purchase_line_id' in rec and rec.get('name', False) and 'INV' not in rec['name']:
                price_unit = self.env['purchase.order.line'].browse(rec['purchase_line_id']).price_unit
                rec['price_unit'] = price_unit
        res = super(AccountMoveLine, self).create(vals_list)
        return res
