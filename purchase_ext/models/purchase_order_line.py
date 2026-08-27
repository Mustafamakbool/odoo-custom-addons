# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from dateutil.relativedelta import relativedelta


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    one_time_service = fields.Boolean(string="One Time Service")
    start_date = fields.Date(string="Start Date", help="Service start date")
    end_date = fields.Date(string="End Date", help="Service end date")
    discount_amount = fields.Monetary(string='Discount Amount', currency_field='currency_id', default=0.0,
                                      help="Discount applied as a fixed amount on this line.")
    amount_without_discount = fields.Monetary(string='Original Subtotal', compute='_compute_original_subtotal',
                                              currency_field='currency_id', store=True)

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.one_time_service or not record.start_date or not record.end_date:
                continue
            if record.start_date > record.end_date:
                raise UserError("Start Date cannot be after End Date")

    def write(self, vals):
        res =  super(PurchaseOrderLine, self).write(vals)
        for rec in self:
            if rec.order_id.state == 'draft':
                if not rec.one_time_service:
                    if not rec.start_date and not rec.end_date:
                        raise UserError("In Lines Start Date and End Date must be Provided")
        return res

    @api.model_create_multi
    def create(self, vals):
        res = super(PurchaseOrderLine, self).create(vals)
        for rec in res:
            if not rec.one_time_service:
                rec.write({'start_date': fields.Date.today(), 'end_date': fields.Date.today() + relativedelta(day=31)})
                if not rec.start_date and not rec.end_date:
                    raise UserError("Start Date and End Date must be Provided in line items")
        return res

    @api.onchange('one_time_service')
    def _onchange_one_time_service(self):
        for rec in self:
            if rec.one_time_service:
                rec.start_date = False
                rec.end_date = False
    

    @api.depends('product_qty', 'price_unit')
    def _compute_original_subtotal(self):
        """
        Calculates the subtotal before any discount is applied.
        """
        for line in self:
            line.amount_without_discount = line.product_qty * line.price_unit

    @api.depends('product_qty', 'price_unit', 'taxes_id', 'discount_amount')
    def _compute_amount(self):
        """
        Compute the amounts of the PO line, including the new fixed discount.
        """
        for line in self:
            price_subtotal_before_discount = line.product_qty * line.price_unit
            discounted_unit_price = line.price_unit
            price_subtotal = price_subtotal_before_discount - line.discount_amount
            if price_subtotal < 0:
                raise UserError("The total price of the line item cannot be negative after discount.")
            if line.product_qty:
                discounted_unit_price = price_subtotal / line.product_qty
            taxes = line.taxes_id.compute_all(
                discounted_unit_price,
                line.order_id.currency_id,
                line.product_qty,
                product=line.product_id,
                partner=line.order_id.partner_id,
            )
            line.update({
                'price_tax': sum(t['amount'] for t in taxes.get('taxes', [])),
                'price_total': taxes['total_included'],
                'price_subtotal': taxes['total_excluded'],
            })

    @api.onchange('discount')
    def _onchange_discount_to_amount(self):
        for line in self:
            if line.discount and line.price_unit and line.product_qty:
                line.discount_amount = (line.discount / 100) * line.price_unit * line.product_qty
            elif not line.discount:
                line.discount_amount = 0.0