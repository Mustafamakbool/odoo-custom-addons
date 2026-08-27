from odoo import models


class AccountPaymentVoidInternalTransfer(models.Model):
    """Extends the void action to propagate to the paired internal transfer
    payment, following the same linking pattern already used by
    masa_account_payment_internal for action_draft / action_cancel / action_post.
    """
    _inherit = 'account.payment'

    def action_void_payment(self):
        res = super().action_void_payment()
        for record in self:
            paired = record.paired_internal_transfer_payment_id
            if record.is_internal_transfer and paired and not paired.is_reversed:
                paired.action_void_payment()
        return res
