# Copyright <2024> Palmate Technologies>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)

from odoo import _, api, models, fields
from odoo.exceptions import UserError, ValidationError


class AccountPayment(models.Model):
    _inherit = "account.payment"

    beneficiary_name = fields.Char(string='Beneficiary Name', compute='_compute_beneficiary_name', store=True)
    channel_doc_id = fields.Char(string="Core Reference Number", help="Document number of core system", readonly=True,
                                 index=True)


    def action_draft(self):
        for payment in self:
            if (payment.reconciled_bill_ids and payment.reconciled_bill_ids.filtered(lambda x: x.channel_doc_id and x.api_response_code)) or (payment.reconciled_invoice_ids and payment.reconciled_invoice_ids.filtered(lambda x: x.channel_doc_id and x.api_response_code)):
                raise ValidationError(_('You can not Reset to Draft, as it has been pushed to Core system.'))
        return super(AccountPayment, self).action_draft()


    @api.depends('partner_id', 'reconciled_bill_ids', 'reconciled_invoice_ids')
    def _compute_beneficiary_name(self):
        for payment in self:
            beneficiary_name = payment.partner_id and payment.partner_id.name or ''
            bank_ids = False
            if payment.partner_id and payment.partner_id.bank_ids:
                bank_ids = payment.partner_id.bank_ids

            ## pull bank info from Bill/Invoice transaction
            partner_bank_id = False
            if payment.reconciled_bill_ids:
                partner_bank_id = payment.reconciled_bill_ids[0].partner_bank_id
            if payment.reconciled_invoice_ids:
                partner_bank_id = payment.reconciled_invoice_ids[0].partner_bank_id
            if partner_bank_id:
                bank_ids = partner_bank_id
            if bank_ids:
                beneficiary_name = bank_ids[0].acc_holder_name or beneficiary_name.name

            payment.beneficiary_name = beneficiary_name
