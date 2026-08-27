from odoo import models, fields, api


class AccountMove(models.Model):
    _inherit = 'account.move'

    reconciled_items_display = fields.Char(
        string='Reconciled Items',
        compute='_compute_reconciled_display',
    )
    bulk_transfer_date_display = fields.Char(
        string='Bulk Transfer Date',
        compute='_compute_reconciled_display',
    )
    bulk_received_date_display = fields.Char(
        string='Bulk Received Date',
        compute='_compute_reconciled_display',
    )
    transactionid_display = fields.Char(
        string='Transaction ID.',
        compute='_compute_reconciled_display',
    )

    @api.depends('line_ids.matched_debit_ids', 'line_ids.matched_credit_ids')
    def _compute_reconciled_display(self):
        for move in self:
            counterpart_moves = self.env['account.move']
            payments = self.env['account.payment']

            for line in move.line_ids:
                for partial in line.matched_debit_ids:
                    cm = partial.debit_move_id.move_id
                    if cm.id != move.id:
                        counterpart_moves |= cm
                        if cm.payment_id:
                            payments |= cm.payment_id
                for partial in line.matched_credit_ids:
                    cm = partial.credit_move_id.move_id
                    if cm.id != move.id:
                        counterpart_moves |= cm
                        if cm.payment_id:
                            payments |= cm.payment_id

            move.reconciled_items_display = ', '.join(
                n for n in counterpart_moves.mapped('name') if n
            )
            move.bulk_transfer_date_display = ', '.join(
                fields.Date.to_string(p.bulk_transfer_date)
                for p in payments
                if p.bulk_transfer_date
            )
            move.bulk_received_date_display = ', '.join(
                fields.Date.to_string(p.bulk_received_date)
                for p in payments
                if p.bulk_received_date
            )
            move.transactionid_display = ', '.join(
                p.transactionid
                for p in payments
                if p.transactionid
            )
