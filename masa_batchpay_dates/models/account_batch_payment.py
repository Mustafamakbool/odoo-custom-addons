from odoo import models, fields

MASA_COMPANY_ID = 2


class AccountBatchPayment(models.Model):
    _inherit = 'account.batch.payment'

    bulk_transfer_date = fields.Date(string='Bulk Transfer Date')
    bulk_received_date = fields.Date(string='Bulk Received Date')
    is_masa_company = fields.Boolean(compute='_compute_is_masa_company')

    def _compute_is_masa_company(self):
        for rec in self:
            rec.is_masa_company = rec.journal_id.company_id.id == MASA_COMPANY_ID

    def write(self, vals):
        result = super().write(vals)
        propagated_fields = {'bulk_transfer_date', 'bulk_received_date', 'transactionid'}
        changed = propagated_fields & set(vals)
        if changed:
            propagate_vals = {k: vals[k] for k in changed}
            payments = self.mapped('payment_ids').filtered(
                lambda p: p.company_id.id == MASA_COMPANY_ID
            )
            if payments:
                payments.write(propagate_vals)
        return result
