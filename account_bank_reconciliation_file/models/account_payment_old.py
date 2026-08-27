# Copyright <2024> Palmate Technologies>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)

from odoo import fields, _, api, models
from odoo.exceptions import UserError, ValidationError
import logging
_logger = logging.getLogger(__name__)


class AccountPayment(models.Model):
    _inherit = "account.payment"

    uti_number = fields.Char(string="UTI Number", readonly=True, index=True)
    child_uti_number = fields.Char(string="Child UTI Number", readonly=True, index=True)

    _sql_constraints = [
        ('child_uti_number_unique', 'unique(child_uti_number)', 'Another entry with the same child UTI Number already exists'),
    ]

    # def validate_batch(self):
    #     """ Verifies the content of a batch and proceeds to its sending if possible.
    #     If not, opens a wizard listing the errors and/or warnings encountered.
    #     """
    #     self.ensure_one()
    #     if not self.payment_ids:
    #         raise UserError(_("Cannot validate an empty batch. Please add some payments to it first."))
    #
    #     errors = not self.export_file and self.check_payments_for_errors() or []  # We don't re-check for errors if we are regenerating the file (we know there aren't any)
    #     warnings = self.check_payments_for_warnings()
    #     if errors or warnings:
    #         return {
    #             'type': 'ir.actions.act_window',
    #             'view_mode': 'form',
    #             'res_model': 'account.batch.error.wizard',
    #             'target': 'new',
    #             'res_id': self.env['account.batch.error.wizard'].create_from_errors_list(self, errors, warnings).id,
    #         }
    #
    #     return self._send_after_validation()

    def create_payment_je_and_reconcile(self, amount):
        move_vals = {
            'move_type': 'entry',
            'invoice_date': self.date,
            'date': self.date,
            'journal_id': self.journal_id.id,
            'company_id': self.company_id.id,
            'currency_id': self.currency_id.id,
            'skip_validation': True,
        }
        invoice_line_vals = []
        move_line_vals = self._prepare_move_line_default_vals_custom(amount)
        for line_vals in move_line_vals:
            invoice_line_vals.append((0, 0, line_vals))

        move_vals['line_ids'] = invoice_line_vals
        move = self.env['account.move'].create(move_vals)
        _logger.info("payment je created %s ", move.id)
        move.action_post()


        # valid_account_types = self._get_valid_payment_account_types()   #['asset_receivable', 'liability_payable']
        # valid_liquidity_accounts = self._get_valid_liquidity_accounts()
        # payment_lines = self.line_ids.filtered(lambda x: x.account_id in valid_liquidity_accounts)
        # je_lines = move.line_ids.filtered(lambda x: x.account_id.account_type in valid_account_types)

        payment_lines = self.line_ids.filtered(lambda x: not x.reconciled and x.account_type=='asset_current')
        je_lines = move.line_ids.filtered(lambda x: not x.reconciled and x.account_type=='asset_current')

        (payment_lines + je_lines).reconcile()
        _logger.info("payment reconciled %s ",self.name)

    def _prepare_move_line_default_vals_custom(self, journal_amount):
        """ Prepare the dictionary to create the default account.move.lines for the current account.bank.statement.line
        record.
        :return: A list of python dictionary to be passed to the account.move.line's 'create' method.
        """
        self.ensure_one()

        counterpart_account_id = self.journal_id.suspense_account_id.id

        if not counterpart_account_id:
            raise UserError(_(
                "Please set a suspense account set on the %s journal.",
                self.journal_id.display_name,
            ))

        company_currency = self.journal_id.company_id.sudo().currency_id
        journal_currency = self.journal_id.currency_id or company_currency
        # foreign_currency = self.foreign_currency_id or journal_currency or company_currency
        foreign_currency = journal_currency or company_currency

        # journal_amount = amount
        if foreign_currency == journal_currency:
            transaction_amount = journal_amount
        else:
            transaction_amount = self.amount_currency
        if journal_currency == company_currency:
            company_amount = journal_amount
        elif foreign_currency == company_currency:
            company_amount = transaction_amount
        else:
            company_amount = journal_currency._convert(journal_amount, company_currency, self.journal_id.company_id, self.date)

        outstanding_accounts = self.journal_id._get_journal_outbound_outstanding_payment_accounts()
        # clearing account
        outstanding_line_vals = {
            'name': self.ref,
            'partner_id': self.partner_id.id,
            'account_id': outstanding_accounts.ids[0],
            'currency_id': journal_currency.id,
            'amount_currency': journal_amount,
            'debit': company_amount > 0 and company_amount or 0.0,
            'credit': company_amount < 0 and -company_amount or 0.0,
        }

        # Create the counterpart line values.
        counterpart_line_vals = {
            'name': self.ref,
            'account_id': self.journal_id.default_account_id.id,
            'partner_id': self.partner_id.id,
            'currency_id': foreign_currency.id,
            'amount_currency': -transaction_amount,
            'debit': -company_amount if company_amount < 0.0 else 0.0,
            'credit': company_amount if company_amount > 0.0 else 0.0,
        }
        return [outstanding_line_vals, counterpart_line_vals]
