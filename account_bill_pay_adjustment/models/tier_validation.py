# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from functools import reduce


class TierValidation(models.AbstractModel):
    _inherit = "tier.validation"

    def request_validation(self):
        for rec in self:
            if rec._name == 'account.move' and rec.move_type == 'in_invoice':
                if any(not move_line.purchase_line_id for move_line in rec.invoice_line_ids):
                    return super(TierValidation, self).request_validation()
                for inv_line in rec.invoice_line_ids:
                    if inv_line.purchase_line_id.currency_id.is_current_company_currency:
                        purchase_amount = inv_line.purchase_line_id.price_total
                    else:
                        currency_rate = self.env['res.currency']._get_conversion_rate(
                            from_currency=inv_line.purchase_line_id.currency_id,
                            to_currency=rec.company_id.currency_id,
                            company=rec.company_id,
                            date=rec.date or fields.Date.context_today(self),
                        )
                        purchase_amount = inv_line.purchase_line_id.price_total * currency_rate
                    bill_amount = 0
                    for line in inv_line.purchase_line_id.invoice_lines.filtered(lambda r: r.move_id.state not in ['cancel'] and r.move_type == 'in_invoice' and r.move_id.payment_state != 'reversed' and not r.move_id.reversal_move_id):
                        if line.currency_id.is_current_company_currency:
                            bill_amount += line.price_total
                        else:
                            currency_rate = self.env['res.currency']._get_conversion_rate(
                                from_currency=rec.currency_id,
                                to_currency=rec.company_id.currency_id,
                                company=rec.company_id,
                                date=rec.date or fields.Date.context_today(self),
                            )
                            bill_amount += (line.price_total * currency_rate)
                    if int(bill_amount) > int(purchase_amount):
                        msg = "Total Billed Amount {:,.2f} exceeds from the Purchase Order amount {:,.2f}.".format(bill_amount, purchase_amount)
                        raise ValidationError(_(msg))
            else:
                continue
        return super(TierValidation, self).request_validation()