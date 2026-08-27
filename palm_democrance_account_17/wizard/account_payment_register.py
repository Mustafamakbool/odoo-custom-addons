# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    channel_doc_id = fields.Char(string="Core Reference Number", store=True, readonly=False,
                compute='_compute_channel_doc_id', help="Document number of core system, from Bill/Invoice")

    @api.depends('can_edit_wizard')
    def _compute_channel_doc_id(self):
        for wizard in self:
            batches = wizard._get_batches()
            channel_doc_id = ''
            if batches and batches[0]['lines']:
                if batches[0]['lines'].mapped('move_id'):
                    channel_doc_id = batches[0]['lines'].mapped('move_id')[0].channel_doc_id or ''

            wizard.channel_doc_id = channel_doc_id

    @api.model
    def _get_line_batch_key(self, line):
        vals = super()._get_line_batch_key(line)
        vals['channel_doc_id'] = line.move_id.channel_doc_id or ''
        return vals


    def _get_batches(self):
        batch_vals = super()._get_batches()
        for val in batch_vals:
            lines = val.get('lines', False)
            if lines and val.get('payment_values', {}):
                # val['payment_values']['channel_doc_id'] = lines[0].mapped('move_id').channel_doc_id
                if lines[0].mapped('move_id'):
                    val['payment_values']['channel_doc_id'] = lines[0].mapped('move_id')[0].channel_doc_id
        return batch_vals

    def _create_payment_vals_from_wizard(self, batch_result):
        payment_vals = super()._create_payment_vals_from_wizard(batch_result)
        payment_vals['channel_doc_id'] = self.channel_doc_id
        return payment_vals

    def _create_payment_vals_from_batch(self, batch_result):
        payment_vals = super()._create_payment_vals_from_batch(batch_result)
        payment_values = batch_result['payment_values']
        payment_vals['channel_doc_id'] = payment_values.get('channel_doc_id', '')
        return payment_vals


    @api.model
    def _get_batch_available_journals(self, batch_result):
        """ Helper to compute the available journals based on the batch.

        :param batch_result:    A batch returned by '_get_batches'.
        :return:                A recordset of account.journal.
        """
        payment_type = batch_result['payment_values']['payment_type']
        company = batch_result['lines'].company_id
        moves = self.env['account.move.line'].sudo().browse(self._context.get('active_ids', False)).mapped('move_id')
        journals = self.env['account.journal'].search([
            *self.env['account.journal']._check_company_domain(company),
            ('type', 'in', ('bank', 'cash')),
        ])
        if len(moves.mapped('transaction_type_id.id')) == 1:
            allowed_payment_journal_ids = moves.transaction_type_id.mapped('allowed_payment_journal_ids')
            if allowed_payment_journal_ids:
                journals = self.env['account.journal'].search([
                    *self.env['account.journal']._check_company_domain(company),
                    ('type', 'in', ('bank', 'cash')),
                    ('id', 'in', moves.transaction_type_id.allowed_payment_journal_ids.ids)
                ])
        # else:
        #     journals = self.env['account.journal'].search([
        #         *self.env['account.journal']._check_company_domain(company),
        #         ('type', 'in', ('bank', 'cash')),
        #     ])
        if payment_type == 'inbound':
            return journals.filtered('inbound_payment_method_line_ids')
        else:
            return journals.filtered('outbound_payment_method_line_ids')

    def action_create_payments(self):
        moves = self.env['account.move'].browse(self._context.get('active_id', False))
        for wizard in self:
            if moves.move_type == 'in_invoice' and not wizard.group_payment:
                if wizard.amount > moves.amount_residual:
                    raise UserError(_("Amount is greater than bill due amount."))
        return super(AccountPaymentRegister, self).action_create_payments()
