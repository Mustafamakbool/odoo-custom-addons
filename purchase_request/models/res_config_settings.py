# -*- coding: utf-8 -*-
from odoo import api, fields, models 


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pr_restrict_budget = fields.Boolean(config_parameter='purchase.enable_pr_restrict_budget')
    general_budget_id = fields.Many2one('account.budget.post', string="Budgetary Position")
    def set_values(self):
        super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('purchase.general_budget_id', self.general_budget_id.id)

    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        general_budget_id = self.env['ir.config_parameter'].sudo().get_param('purchase.general_budget_id')
        res.update(
            general_budget_id=int(general_budget_id) if general_budget_id else False
        )
        return res