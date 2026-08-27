from odoo import models, fields


class PurchaseTeamMember(models.Model):
    _name = "purchase.team.member"
    _order = 'sequence, id'
    _description = "Purchase Team Member"

    purchase_team_id = fields.Many2one(comodel_name="purchase.order.teams", string="Purchase Team")
    partner_id = fields.Many2one(comodel_name="res.partner", string="Team Lead")
    role = fields.Char(string="Role")
    min_amount = fields.Float(string="Minimum Amount")
    max_amount = fields.Float(string="Maximum Amount")
    check_budget = fields.Boolean(string="Check budget")
    sequence = fields.Integer(string="Sequence")
    alternate_partner_id = fields.Many2one(comodel_name="res.partner", string="Alternate Approver")
    is_notify = fields.Boolean()
