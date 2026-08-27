from odoo import api, _, fields, models
from odoo.osv import expression
from odoo.exceptions import UserError


class ResCompany(models.Model):
    _inherit = "res.company"

    accrual_purchase = fields.Boolean('Accrual Purchase Entry')


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    accrual_purchase = fields.Boolean('Accrual Purchase Entry', readonly=False, related="company_id.accrual_purchase")

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    accrual_account_id = fields.Many2one('account.account', 'Accrual Expense Account')

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    accrued = fields.Boolean('Accrued?')

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    accrual_move_id = fields.Many2one('account.move', 'Accrual Entry')
    reversal_accrual_move_id = fields.Many2one('account.move', 'Reversal Accrual Entry')

    def button_cancel(self):
        res = super(PurchaseOrder, self).button_cancel()
        if self.company_id.accrual_purchase and self.accrual_move_id:
            self._create_reverse_accrual_entry()
        # if self.company_id.accrual_purchase:
        #     self.accrual_move_id.button_draft()
        #     self.accrual_move_id.unlink()
        return res

    def button_confirm(self):
        res = super(PurchaseOrder, self).button_confirm()
        if self.company_id.accrual_purchase:
            self.action_create_accrual_entry()
        return res

    def _create_reverse_accrual_entry(self):
        """Create a reversal entry for the accrual move"""
        for rec in self:
            if not rec.accrual_move_id:
                continue

            move_reversal = self.env['account.move.reversal'].create({
                'date': fields.Date.today(),
                'move_ids': [(4, rec.accrual_move_id.id)],
                'reason': _('Reversal of accrual entry for cancelled PO %s') % rec.name,
                'journal_id': rec.accrual_move_id.journal_id.id,
            })

            # Create the reversal move
            reversal_move = move_reversal.reverse_moves()
            reversal_move = self.env['account.move'].browse(reversal_move['res_id'])

            # Link the reversal move to the PO
            rec.write({
                'reversal_accrual_move_id': reversal_move.id,
                'accrual_move_id': False  # Unlink the original accrual move
            })

            # Post the reversal entry
            if reversal_move.state != 'posted':
                reversal_move._post()

            # Reset accrued flag on lines
            rec.order_line.write({'accrued': False})

    def action_create_accrual_entry(self):
        for rec in self:
            if rec.order_line:
                journal_id = self.env['account.journal'].search([('type', '=', 'general')], limit=1)
                move_dict = {
                    'ref': 'Accrual Entry for PO ' + str(rec.name),
                    'journal_id': journal_id.id,
                    'date': rec.date_approve,
                    'move_type': 'entry',
                }
                line_ids = []
                for line in rec.order_line:
                    product = line.product_id
                    amount = line.price_subtotal
                    if product.property_account_expense_id:
                        debit_account = product.property_account_expense_id
                    else:
                        raise UserError(
                            _("Please Make Sure all the products are linked with expense Acc.")
                        )
                    if product.accrual_account_id:
                        credit_account = product.accrual_account_id
                    else:
                        raise UserError(
                            _("Please Make Sure all the products are linked with Accrual expense Acc.")
                        )
                    debit_line = (0, 0, {
                        'name': 'Accrual ' + str(product.name) + ':PO ' + str(rec.name),
                        'partner_id': rec.partner_id.id,
                        'account_id': debit_account.id,
                        'journal_id': journal_id.id,
                        'date': rec.date_approve,
                        'debit': amount > 0.0 and amount or 0.0,
                        'credit': amount < 0.0 and -amount or 0.0,
                        'analytic_distribution': line.analytic_distribution,
                        'tax_line_id': 0.0,
                    })
                    line_ids.append(debit_line)
                    credit_line = (0, 0, {
                        'name': 'Accrual ' + str(product.name) + ':PO ' + str(rec.name),
                        'partner_id': rec.partner_id.id,
                        'account_id': credit_account.id,
                        'journal_id': journal_id.id,
                        'date': rec.date_approve,
                        'debit': amount < 0.0 and -amount or 0.0,
                        'credit': amount > 0.0 and amount or 0.0,
                        'analytic_distribution': False,
                        'tax_line_id': 0.0,
                    })
                    line_ids.append(credit_line)
                    line.write({'accrued': True})
                move_dict['line_ids'] = line_ids
                move = self.env['account.move'].create(move_dict)
                rec.write({'accrual_move_id': move.id})
                move._post()


class AccountMove(models.Model):
    _inherit = 'account.move'

    reversal_accrued_move_id = fields.Many2one('account.move', 'Reverse Accrued Entry', copy=False)

    def action_post(self):
        res = super(AccountMove, self).action_post()
        if self.company_id.accrual_purchase:
            if self.move_type == 'in_invoice':
                self.action_create_reverse_accrual_entry()
            if self.move_type == 'in_refund':
                self.action_create_reverse_accrual_refund_entry()
        return res

    def _reverse_moves(self, default_values_list=None, cancel=False):
        # method extends to create reversal of accrual entry when a credit note is created for a bill.
        new_moves = super(AccountMove, self)._reverse_moves(default_values_list=default_values_list, cancel=cancel)
        for original_move, new_move in zip(self, new_moves):
            if original_move.company_id.accrual_purchase and new_move.move_type == 'in_refund' and new_move.state == 'posted':
                new_move.action_create_reverse_accrual_refund_entry()
        return new_moves

    def button_draft(self):
        res = super(AccountMove, self).button_draft()
        if self.reversal_accrued_move_id:
            self.reversal_accrued_move_id.button_draft()
            self.reversal_accrued_move_id.unlink()
        return res

    def action_create_reverse_accrual_entry(self):
        for rec in self:
            if rec.invoice_line_ids:
                journal_id = self.env['account.journal'].search([('type', '=', 'general')], limit=1)
                move_dict = {
                    'ref': 'Reversal of: Accrual Entry ' + str(rec.name),
                    'journal_id': journal_id.id,
                    'move_type': 'entry',
                    'date': rec.invoice_date,
                }
                line_ids = []
                product_name = ''
                po_name = ''
                for line in rec.invoice_line_ids:
                    if line.purchase_line_id.accrued:
                        product = line.product_id
                        product_name = product.name
                        po_name = line.purchase_line_id.order_id.name
                        amount = line.price_subtotal
                        if product.property_account_expense_id:
                            credit_account = product.property_account_expense_id
                        else:
                            raise UserError(
                                _("Please Make Sure all the products are linked with expense Acc.")
                            )
                        if product.accrual_account_id:
                            debit_account = product.accrual_account_id
                        else:
                            raise UserError(
                                _("Please Make Sure all the products are linked with Accrual expense Acc.")
                            )
                        debit_line = (0, 0, {
                            'name': 'Reversal of: Accrual Entry ' + str(product.name) + ' :PO ' + str(line.purchase_line_id.order_id.name),
                            'partner_id': rec.partner_id.id,
                            'account_id': debit_account.id,
                            'journal_id': journal_id.id,
                            'date': rec.invoice_date,
                            'debit': amount > 0.0 and amount or 0.0,
                            'credit': amount < 0.0 and -amount or 0.0,
                            'analytic_distribution': False,
                            'tax_line_id': 0.0,
                        })
                        line_ids.append(debit_line)
                        credit_line = (0, 0, {
                            'name': 'Reversal of: Accrual Entry ' + str(product.name) + ' :PO ' + str(line.purchase_line_id.order_id.name),
                            'partner_id': rec.partner_id.id,
                            'account_id': credit_account.id,
                            'journal_id': journal_id.id,
                            'date': rec.invoice_date,
                            'debit': amount < 0.0 and -amount or 0.0,
                            'credit': amount > 0.0 and amount or 0.0,
                            'analytic_distribution': line.analytic_distribution,
                            'tax_line_id': 0.0,
                        })
                        line_ids.append(credit_line)
                move_dict['line_ids'] = line_ids
                if len(line_ids) > 0:
                    move = self.env['account.move'].create(move_dict)
                    move.write({'ref': 'Reversal of: Accrual Entry ' + str(product_name) + ' :PO ' + str(po_name),})
                    rec.write({'reversal_accrued_move_id': move.id})
                    move._post()

    def action_create_reverse_accrual_refund_entry(self):
        for rec in self:
            if rec.invoice_line_ids:
                journal_id = self.env['account.journal'].search([('type', '=', 'general')], limit=1)
                move_dict = {
                    'ref': 'Reversal of: Accrual Entry (Refund) ' + str(rec.name),
                    'journal_id': journal_id.id,
                    'move_type': 'entry',
                    'date': rec.invoice_date,
                }
                line_ids = []
                product_name = ''
                po_name = ''
                for line in rec.invoice_line_ids:
                    if line.purchase_line_id.accrued:
                        product = line.product_id
                        product_name = product.name
                        po_name = line.purchase_line_id.order_id.name
                        amount = line.price_subtotal
                        if product.property_account_expense_id:
                            debit_account = product.property_account_expense_id
                        else:
                            raise UserError(
                                _("Please Make Sure all the products are linked with expense Acc.")
                            )
                        if product.accrual_account_id:
                            credit_account = product.accrual_account_id
                        else:
                            raise UserError(
                                _("Please Make Sure all the products are linked with Accrual expense Acc.")
                            )
                        debit_line = (0, 0, {
                            'name': 'Reversal of: Accrual Entry ' + str(product.name) + ' :PO ' + str(line.purchase_line_id.order_id.name),
                            'partner_id': rec.partner_id.id,
                            'account_id': debit_account.id,
                            'journal_id': journal_id.id,
                            'date': rec.invoice_date,
                            'debit': amount > 0.0 and amount or 0.0,
                            'credit': amount < 0.0 and -amount or 0.0,
                            'analytic_distribution': line.analytic_distribution,
                            'tax_line_id': 0.0,
                        })
                        line_ids.append(debit_line)
                        credit_line = (0, 0, {
                            'name': 'Reversal of: Accrual Entry ' + str(product.name) + ' :PO ' + str(line.purchase_line_id.order_id.name),
                            'partner_id': rec.partner_id.id,
                            'account_id': credit_account.id,
                            'journal_id': journal_id.id,
                            'date': rec.invoice_date,
                            'debit': amount < 0.0 and -amount or 0.0,
                            'credit': amount > 0.0 and amount or 0.0,
                            'analytic_distribution': False,
                            'tax_line_id': 0.0,
                        })
                        line_ids.append(credit_line)
                move_dict['line_ids'] = line_ids
                if len(line_ids) > 0:
                    move = self.env['account.move'].create(move_dict)
                    move.write({'ref': 'Reversal of: Accrual Entry ' + str(product_name) + ' :PO ' + str(
                        po_name), })
                    rec.write({'reversal_accrued_move_id': move.id})
                    move._post()