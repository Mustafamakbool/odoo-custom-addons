from odoo import fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    approval_request_id = fields.Many2one(
        comodel_name='approval.request',
        string='Approval Request',
        compute='_compute_approval_request_id',
        store=False,
        help='Approval request that generated this vendor bill, if any.',
    )
    approval_request_count = fields.Integer(
        string='Approval Request Count',
        compute='_compute_approval_request_id',
    )

    def _compute_approval_request_id(self):
        ApprovalRequest = self.env['approval.request'].sudo()
        for move in self:
            request = False
            if move.id and move.move_type in ('in_invoice', 'in_refund'):
                request = ApprovalRequest.search(
                    [('vendor_bill_id', '=', move.id)], limit=1
                )
            move.approval_request_id = request.id if request else False
            move.approval_request_count = 1 if request else 0

    def action_open_approval_request(self):
        self.ensure_one()
        if not self.approval_request_id:
            return
        return {
            'type': 'ir.actions.act_window',
            'name': 'Approval Request',
            'res_model': 'approval.request',
            'view_mode': 'form',
            'res_id': self.approval_request_id.id,
            'target': 'current',
        }
