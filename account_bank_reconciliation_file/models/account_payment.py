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

    def reconcile_clearing_account_and_create_je(self, amount):
        ## 1. Reconcile payment clearing account JE
        if self.move_id.counterpart_moves:
            clearing_lines = self.move_id.counterpart_moves[0].line_ids.filtered(
                lambda x: x.account_id.create_intercompany_transaction and not x.reconciled)
            payment_lines = self.move_id.line_ids.filtered(
                lambda x: x.account_id.create_intercompany_transaction and not x.reconciled)

            (clearing_lines + payment_lines).reconcile()
            _logger.info("payment and clearing lines reconciled %s ")

        # 2. Create JE in other company
        other_company = self.env['res.company'].sudo().search(
            [('partner_id', 'parent_of', self.company_id.intercompany_partner_id.id)], limit=1)
        other_journal = other_company.intercompany_journal_id
        move_vals = {
            'move_type': 'entry',
            'ref': 'Intercompany Transaction for: ' + str(self.name),
            'date': self.date,
            'journal_id': other_journal.id,
            'company_id': other_company.id,
            'currency_id': self.currency_id.id,
        }
        invoice_line_vals = []
        move_line_vals = self._prepare_move_line_default_vals_custom(amount, other_company)
        for line_vals in move_line_vals:
            invoice_line_vals.append((0, 0, line_vals))

        move_vals['line_ids'] = invoice_line_vals
        move = self.env['account.move'].with_user(other_company.intercompany_user_id.id).create(move_vals)
        _logger.info("payment je created in other company %s ", move.id)
        message_content = _('This entry has been created from other company transaction reconciliation: %s', self.name)
        move._message_log(body=message_content)
        move.action_post()


    def _prepare_move_line_default_vals_custom(self, journal_amount, other_company):
        self.ensure_one()
        Account = self.env['account.account']
        payment_journal = self.journal_id
        bank_account = payment_journal.default_account_id
        counterpart_line_vals = {}
        other_bank_account = Account.sudo().search(
            [('code', '=', bank_account.code), ('company_id', '=', other_company.id)], limit=1)

        if not other_bank_account:
            return
        clearing_line_vals = {}
        for line in self.move_id.line_ids.filtered(lambda x:x.account_id.create_intercompany_transaction):
            # clearing_account_main = line.account_id
            clearing_account = Account.sudo().search(
                [('code', '=', line.account_id.code), ('company_id', '=', other_company.id)], limit=1)

            clearing_line_vals = {
                'name': 'Intercompany Transaction for: '+str(self.name),
            }
            if line.sudo().analytic_distribution:
                other_company_aa_distribution = {}
                aa_ids = []
                for aa_id, distribution in line.analytic_distribution.items():
                    aa_ids.append(int(aa_id))
                AnalyticAccount = self.env['account.analytic.account']
                for aa in AnalyticAccount.sudo().browse(aa_ids).filtered(lambda x: x.code):
                    code = aa.code
                    if code == '01': code = '06'
                    analytic_account = AnalyticAccount.sudo().search(
                        [('code', '=', code), ('company_id', '=', other_company.id)], limit=1)
                    if analytic_account:
                        other_company_aa_distribution[analytic_account.id] = 100
                clearing_line_vals['analytic_distribution'] = other_company_aa_distribution


            create_credit_entry = False
            if line.debit > 0:
                create_credit_entry = True

            if create_credit_entry:
                clearing_line_vals['account_id'] = clearing_account.id
                clearing_line_vals['credit'] = journal_amount
                clearing_line_vals['debit'] = 0
            else:
                clearing_line_vals['account_id'] = clearing_account.id
                clearing_line_vals['credit'] = 0
                clearing_line_vals['debit'] = journal_amount

            # second line
            counterpart_line_vals = {
                'name': 'Intercompany Transaction for: '+str(self.name),
                'analytic_distribution': other_company_aa_distribution,
            }
            if create_credit_entry:
                counterpart_line_vals['account_id'] = other_bank_account.id
                counterpart_line_vals['credit'] = 0
                counterpart_line_vals['debit'] = journal_amount
            else:
                counterpart_line_vals['account_id'] = other_bank_account.id
                counterpart_line_vals['credit'] = journal_amount
                counterpart_line_vals['debit'] = 0

        return [clearing_line_vals, counterpart_line_vals]
