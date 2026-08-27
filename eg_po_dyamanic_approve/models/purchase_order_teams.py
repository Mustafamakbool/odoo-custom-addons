from odoo import models, fields


class PurchaseOrderTeams(models.Model):
    _name = "purchase.order.teams"
    _description = "Purchase Order Teams"

    name = fields.Char(string="Name")
    team_lead_id = fields.Many2one(comodel_name="res.partner", string="Team Lead")
    type = fields.Selection([
        ('po', 'Purchase Order'),
        ('pr', 'Purchase Request')],
        string='Type',
        default='po')
    team_member = fields.One2many(comodel_name="purchase.team.member", inverse_name="purchase_team_id", string="Team Member")
    department_manager_seq = fields.Integer(string="Department Manager Sequence")
    official_email = fields.Char()
    alternate_manager_approver =fields.Many2one(comodel_name="res.partner", string="Alternate Manager Approver")

    def update_approval(self):
        if self.type == 'po':
            for approval_route in self.team_member:
                partner = approval_route.partner_id
                for purchase in self.env['purchase.order'].search([('state', 'in', ('draft','sent','to approve')),
                                                                   ('purchase_team_id', '=', self.id),
                                                                   # ('id', '=', 687),
                                                                   ]):
                    records = self.env['purchase.approve.route'].search([('purchase_id', '=', purchase.id),
                                                                       ('role', '=', approval_route.role),
                                                                       ('state', '!=', 'done')])
                    if records:
                        records.write({"partner_id": partner.id})

                    user_turn = self.env['purchase.approve.route'].search(
                        [('approval_turn', '=', True), ('purchase_id', '=', purchase.id)], limit=1)
                    purchase.user_turn = self.env['res.users'].search([('partner_id', '=', user_turn.partner_id.id)],
                                                                 limit=1)

        if self.type == 'pr':
            for approval_route2 in self.team_member:
                partner = approval_route2.partner_id
                for purchase_request in self.env['purchase.request'].search([('state', '=', 'to_approve'),
                                                                   ('purchase_team_id', '=', self.id),
                                                                   # ('id', '=', 36),
                                                                             ]):
                    records = self.env['purchase.approve.route'].search([('purchase_request_id', '=', purchase_request.id),
                                                                       ('role', '=', approval_route2.role),
                                                                       ('state', '!=', 'done')])
                    if records:
                        records.write({"partner_id": partner.id})

                    manager = purchase_request.department_id.manager_id
                    manager_partner_id = manager.user_partner_id.id
                    records = self.env['purchase.approve.route'].search([('purchase_request_id', '=', purchase_request.id),
                                                                       ('role', '=', 'Department Manager'),
                                                                       ('state', '!=', 'done')])
                    if records:
                        records.write({"partner_id": manager_partner_id})

                    # purchase_request.user_turn = purchase_request.compute_show_approve()
                    user_turn = self.env['purchase.approve.route'].search(
                        [('approval_turn', '=', True), ('purchase_request_id', '=', purchase_request.id)], limit=1)
                    purchase_request.user_turn = self.env['res.users'].search([('partner_id', '=', user_turn.partner_id.id)],
                                                                 limit=1)
