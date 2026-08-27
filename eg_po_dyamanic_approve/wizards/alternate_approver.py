# -*- coding: utf-8 -*-
from odoo import models, fields, api


class WizardAlternateApprover(models.TransientModel):
    _name = 'wizard.alternate.approver'

    user_id = fields.Many2one('res.users', string='Current User', default=lambda self: self.env.user)
    alternate_approver_user_id = fields.Many2one('res.users')
    remove_alternate_approver = fields.Boolean(string='Remove Alternate Approver')



    def update_alternate_approver(self):
        pr_team = self.env['purchase.order.teams'].sudo().search([('type', '=', 'pr')], limit=1)
        if self.remove_alternate_approver:
            team_line = pr_team.team_member.filtered(lambda line:line.partner_id.id == self.user_id.partner_id.id)
            team_line.write({'alternate_partner_id': False})
        elif self.alternate_approver_user_id:
            team_line = pr_team.team_member.filtered(lambda line: line.partner_id.id == self.user_id.partner_id.id)
            team_line.write({'alternate_partner_id': self.alternate_approver_user_id.partner_id.id})
        else:
            pass

        return {'type': 'ir.actions.act_window_close'}

    @api.model
    def default_get(self, field_list):
        result = super(WizardAlternateApprover, self).default_get(field_list)
        pr_team = self.env['purchase.order.teams'].sudo().search([('type', '=', 'pr')], limit=1)
        team_line = pr_team.team_member.filtered(lambda line: line.partner_id.id == self.env.user.partner_id.id)
        if team_line and team_line.alternate_partner_id and team_line.alternate_partner_id.user_ids:
            user_id = team_line.alternate_partner_id.user_ids[0] if len(
                team_line.alternate_partner_id.user_ids) > 0 else False
            result['alternate_approver_user_id'] = user_id
        return result