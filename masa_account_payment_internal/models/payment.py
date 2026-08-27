from odoo import models, fields, _
from odoo.exceptions import UserError, ValidationError, AccessError, RedirectWarning


# paired_internal_transfer_payment_id
class Payment(models.Model):
    _inherit = "account.payment"

    def action_draft(self):
        res = super().action_draft()
        for record in self:
            if record.is_internal_transfer:
                if record.paired_internal_transfer_payment_id.state != "draft":
                    record.paired_internal_transfer_payment_id.action_draft()
        return res

    def action_cancel(self):
        res = super().action_cancel()
        for record in self:
            if record.is_internal_transfer:
                if record.paired_internal_transfer_payment_id.state != "cancel":
                    record.paired_internal_transfer_payment_id.action_cancel()
        return res

    def action_post(self):
        res = super().action_post()
        for record in self:
            if record.is_internal_transfer:
                if record.paired_internal_transfer_payment_id.state != "posted":
                    record.paired_internal_transfer_payment_id.action_post()
        return res

    def write(self, vals):
        if self.env.context.get('skip_paired_sync'):
            return super().write(vals)

        res = super().write(vals)
        if 'amount' in vals:
            for rec in self:
                if rec.paired_internal_transfer_payment_id and \
                        rec.paired_internal_transfer_payment_id.amount != vals['amount']:
                    rec.paired_internal_transfer_payment_id.with_context(
                        skip_paired_sync=True
                    ).write({'amount': vals['amount']})
        return res

    def unlink(self):
        for request in self:
            if self.env.context.get('skip_paired_delete_sync'):
                return super().unlink()
            if request.paired_internal_transfer_payment_id:
                request.with_context(
                        skip_paired_delete_sync=True
                    ).paired_internal_transfer_payment_id.unlink()
        return super().unlink()