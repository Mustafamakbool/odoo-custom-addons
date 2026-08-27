from odoo import models, fields

MASA_COMPANY_ID = 2


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    bulk_transfer_date = fields.Date(string='Bulk Transfer Date', copy=False, readonly=True)
    bulk_received_date = fields.Date(string='Bulk Received Date', copy=False, readonly=True)
    transactionid = fields.Char(string='Transaction ID.', copy=False, readonly=True)
    is_masa_company = fields.Boolean(compute='_compute_is_masa_company')

    def _compute_is_masa_company(self):
        for rec in self:
            rec.is_masa_company = rec.company_id.id == MASA_COMPANY_ID

    def write(self, vals):
        result = super().write(vals)
        if 'batch_payment_id' in vals and not vals['batch_payment_id']:
            target = self.filtered(lambda p: p.company_id.id == MASA_COMPANY_ID)
            if target:
                target.write({
                    'bulk_transfer_date': False,
                    'bulk_received_date': False,
                    'transactionid': False,
                })
        return result
