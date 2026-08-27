from odoo import models, fields


class PurchaseApproveRoute(models.Model):
    _name = "purchase.approve.route"
    _order = 'sequence, id'
    _description = "Purchase Approve Route"

    purchase_id = fields.Many2one(comodel_name="purchase.order", string="Purchase Order")
    partner_id = fields.Many2one(comodel_name="res.partner", string="Approver")
    role = fields.Char(string="Role")
    check_budget = fields.Boolean(string="Check budget")
    state = fields.Selection(selection=[('draft', 'Pending'), ('done', 'Approved'), ('cancel', 'Cancelled')], string='Status', default='draft')
    approval_turn = fields.Boolean('Turn for Approval', default = False)
    sequence = fields.Integer(string="Sequence")
    team_member_id = fields.Many2one(comodel_name="purchase.team.member", string="Team Member")
    alternate_partner_id = fields.Many2one(comodel_name="res.partner", related='team_member_id.alternate_partner_id', string="Alternate Approver")
    is_notify = fields.Boolean(related='team_member_id.is_notify')
