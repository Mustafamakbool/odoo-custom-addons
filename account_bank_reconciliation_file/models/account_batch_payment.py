# Copyright <2024> Palmate Technologies>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)

from odoo import fields, _, api, models
from odoo.exceptions import UserError, ValidationError
import logging
_logger = logging.getLogger(__name__)


class AccountBatchPayment(models.Model):
    _inherit = "account.batch.payment"

    is_file_imported = fields.Boolean(string="File Imported", default=False)
    reconciled_payment_ids = fields.One2many('account.payment', compute='_compute_reconciled_payment_ids',
                                             string="Reconciled Payments",
                                             help="Payments in this batch that have been reconciled")

    @api.depends('payment_ids.is_matched')
    def _compute_reconciled_payment_ids(self):
        for batch in self:
            batch.reconciled_payment_ids = batch.payment_ids.filtered(lambda p: p.is_matched and p.is_move_sent and p.is_reconciled)

    def reconcile_batch_payments(self):
        statement_lines = self.env['account.bank.statement.line'].sudo().search(
            [('batch_payment_id', '=', self.id), ('is_reconciled', '=', False)], limit=60)
        count = 0
        for line in statement_lines:
            line.reconcile_statement_line()
            count += 1
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'message': _(f"{count} lines are reconciled"),
                'sticky': False,
            },
        }

    def action_fix_matched_payments(self):
        """ Undo the bank matching of already-matched payments and re-link them
        to their original bills, so the batch can be validated again.

        Mirrors the manual fix: reset to draft (which breaks both the bank
        statement reconciliation and the bill link), post again, then reconcile
        the payment back with the bills it was linked to.
        """
        rec_types = ('asset_receivable', 'liability_payable')
        done, skipped, failed = [], [], []

        for batch in self:
            for pay in batch.payment_ids:
                if not pay.is_matched:
                    skipped.append(pay.name or str(pay.id))
                    continue

                # Capture the linked bills BEFORE anything is unreconciled.
                bills = pay.reconciled_bill_ids | pay.reconciled_invoice_ids

                try:
                    with self.env.cr.savepoint():
                        pay.action_draft()
                        pay.action_post()

                        if bills:
                            pay_lines = pay.move_id.line_ids.filtered(
                                lambda l: l.account_id.account_type in rec_types and not l.reconciled
                            )
                            bill_lines = bills.line_ids.filtered(
                                lambda l: l.account_id.account_type in rec_types
                                and not l.reconciled
                                and l.account_id in pay_lines.account_id
                            )
                            if pay_lines and bill_lines:
                                (pay_lines + bill_lines).reconcile()
                except Exception as e:
                    _logger.exception("Failed to fix matched payment %s", pay.id)
                    failed.append("%s: %s" % (pay.name or pay.id, e))
                else:
                    done.append(pay.name or str(pay.id))

        message = _("%s payment(s) fixed.") % len(done)
        if skipped:
            message += _(" %s skipped (not matched).") % len(skipped)
        if failed:
            message += _(" %(count)s failed: %(details)s") % {
                'count': len(failed),
                'details': " ; ".join(failed[:3]),
            }

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'danger' if failed else 'success',
                'title': _("Fix Matched Payments"),
                'message': message,
                'sticky': True,
            },
        }

    def button_import_bank_file(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'import.bank.file',
            'target': 'new',
            'name': 'Import Reconciliation File',
        }
