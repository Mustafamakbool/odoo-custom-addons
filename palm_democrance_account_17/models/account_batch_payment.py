# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class AccountBatchPayment(models.Model):
    _inherit = "account.batch.payment"

    bank_ref_no = fields.Char(string="Bank Reference No.")
    transactionid = fields.Char(string="Transaction ID.")

    @api.depends('name', 'bank_ref_no')
    def _compute_display_name(self):
        result = super(AccountBatchPayment,self)._compute_display_name()
        for rec in self:
            rec.display_name = False if not rec.name else (
                '{}{}'.format(
                    rec.name, rec.bank_ref_no and '-%s ' % rec.bank_ref_no or ''
                ))
        return result


    def validate_batch(self):
        """
            Check if Transaction Id is entered or not
        """
        self.ensure_one()
        if not self.transactionid:
            raise UserError(_("Please enter Transaction ID before Processing the Batch."))
        return super().validate_batch()
