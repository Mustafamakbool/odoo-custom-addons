# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_is_zero


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    def _get_line_billed_amount(self):
        """Amount already billed for this specific PO line.

        Mirrors the exact same filter used in purchase_ext._compute_paid_amount,
        applied at line level instead of order level, so each line's own
        remaining amount can be closed with its own expense/accrual accounts
        and analytic distribution.
        """
        self.ensure_one()
        return abs(sum(
            self.invoice_lines.filtered(
                lambda l: l.move_id.state == 'posted'
                and l.move_id.move_type == 'in_invoice'
                and l.move_id.payment_state != 'reversed'
                and not l.move_id.reversal_move_id
            ).mapped('price_subtotal')
        ))


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    closed_amount = fields.Monetary(
        string='Closed Amount',
        copy=False,
        readonly=True,
        help="Total amount manually closed on this order via the 'Close PO' "
             "action. Subtracted from the Remaining Amount.",
    )
    is_manually_closed = fields.Boolean(
        string='Manually Closed',
        copy=False,
        default=False,
        help="Set when the 'Close PO' action has been used. Makes this order "
             "behave exactly as if it were fully invoiced.",
    )
    closure_reversal_move_id = fields.Many2one(
        'account.move',
        string='Closure Reversal Entry',
        copy=False,
        help="Accrual reversal journal entry created when this order was "
             "manually closed.",
    )

    # ------------------------------------------------------------------
    # Remaining amount / closure status
    # ------------------------------------------------------------------
    # purchase_ext's original decorator is:
    #   @api.depends('invoice_ids.amount_total', 'invoice_ids.state', 'invoice_ids.payment_state')
    # We repeat the same depends and add 'closed_amount', otherwise the field
    # would never recompute when an order gets closed.
    @api.depends('invoice_ids.amount_total', 'invoice_ids.state', 'invoice_ids.payment_state', 'closed_amount')
    def _compute_paid_amount(self):
        super()._compute_paid_amount()
        for order in self:
            order.remaining_amount = order.remaining_amount - order.closed_amount
        # closure_status depends on remaining_amount and recomputes on its own,
        # no change needed there.

    # ------------------------------------------------------------------
    # Billing status
    # ------------------------------------------------------------------
    # Core decorator is: @api.depends('state', 'order_line.qty_to_invoice')
    # We repeat it and add 'is_manually_closed'.
    @api.depends('state', 'order_line.qty_to_invoice', 'is_manually_closed')
    def _get_invoiced(self):
        super()._get_invoiced()
        for order in self:
            if order.is_manually_closed:
                order.invoice_status = 'invoiced'

    # ------------------------------------------------------------------
    # Close PO action
    # ------------------------------------------------------------------
    def action_close_po(self):
        self.ensure_one()
        
        if not self.env.user.has_group('masa_po_close.group_po_close'):
            raise UserError(_("You are not allowed to close this Purchase Order."))
        if self.is_manually_closed:
            raise UserError(_("This Purchase Order is already closed."))
        precision = self.currency_id.decimal_places
        if self.remaining_amount < 0 or float_is_zero(self.remaining_amount, precision_digits=precision):
            raise UserError(_("There is no remaining amount to close on this Purchase Order."))
        if not self.company_id.accrual_purchase:
            raise UserError(_("Accrual Purchase Entry is not enabled for this company."))

        lines_to_close = []
        for line in self.order_line:
            if not line.accrued:
                continue
            line_remaining = line.price_subtotal - line._get_line_billed_amount()
            if not float_is_zero(line_remaining, precision_digits=precision):
                lines_to_close.append((line, line_remaining))

        if not lines_to_close:
            raise UserError(_("No accrued lines with a remaining amount were found to close."))

        self._create_close_reversal_entry(lines_to_close)

        total_closed = sum(amount for _, amount in lines_to_close)
        self.write({
            'closed_amount': self.closed_amount + total_closed,
            'is_manually_closed': True,
        })
        self.message_post(
            body=_("Purchase Order %s Closed by %s") % (self.name, self.env.user.name)
        )

    def _create_close_reversal_entry(self, lines_to_close):
        """Create the accrual reversal entry for a manual PO closure.

        Same accounting structure as palm_purchase_accrual_entry_17's
        action_create_reverse_accrual_entry: debit the accrual account,
        credit the expense account, one pair of lines per PO line, with the
        analytic distribution carried on the expense account line.
        """
        self.ensure_one()
        journal_id = self.env['account.journal'].search([('type', '=', 'general')], limit=1)
        move_dict = {
            'ref': _('Closure Reversal of Accrual Entry for PO %s') % self.name,
            'journal_id': journal_id.id,
            'move_type': 'entry',
            'date': fields.Date.today(),
        }
        line_ids = []
        for line, amount in lines_to_close:
            product = line.product_id
            if not product.property_account_expense_id:
                raise UserError(_("Please Make Sure all the products are linked with expense Acc."))
            if not product.accrual_account_id:
                raise UserError(_("Please Make Sure all the products are linked with Accrual expense Acc."))
            debit_account = product.accrual_account_id
            credit_account = product.property_account_expense_id

            line_ids.append((0, 0, {
                'name': _('Closure Reversal: %s - PO %s') % (product.name, self.name),
                'partner_id': self.partner_id.id,
                'account_id': debit_account.id,
                'journal_id': journal_id.id,
                'date': fields.Date.today(),
                'debit': amount > 0.0 and amount or 0.0,
                'credit': amount < 0.0 and -amount or 0.0,
                'analytic_distribution': False,
                'tax_line_id': 0.0,
            }))
            line_ids.append((0, 0, {
                'name': _('Closure Reversal: %s - PO %s') % (product.name, self.name),
                'partner_id': self.partner_id.id,
                'account_id': credit_account.id,
                'journal_id': journal_id.id,
                'date': fields.Date.today(),
                'debit': amount < 0.0 and -amount or 0.0,
                'credit': amount > 0.0 and amount or 0.0,
                'analytic_distribution': line.analytic_distribution,
                'tax_line_id': 0.0,
            }))
        move_dict['line_ids'] = line_ids
        move = self.env['account.move'].create(move_dict)
        self.write({'closure_reversal_move_id': move.id})
        move._post()
        return move
