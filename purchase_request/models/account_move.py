# Copyright 2018-2019 ForgeFlow, S.L.
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import _, api, exceptions, fields, models
#
#
class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    analitic_line = fields.Many2one('crossovered.budget.lines', 'Analitic Line')
    estimated_cost = fields.Monetary(
        currency_field="currency_id",
        default=0.0,
        help="Estimated cost of Purchase Request Line, not propagated to PO.",
    )


class AccountMove(models.Model):
    _inherit = "account.move"

    department_mgr_id = fields.Many2one('res.users', string='Department Manager')

    def action_post(self):
        res = super().action_post()
        if not self.company_id.accrual_purchase:
            for line in self.line_ids:
                if line.analitic_line:
                    line.analitic_line.reserved_amount += line.estimated_cost
        return res

    def button_draft(self):
        res = super().button_draft()
        if not self.company_id.accrual_purchase:
            for line in self.line_ids:
                if line.analitic_line:
                    line.analitic_line.reserved_amount -= line.estimated_cost
        return res
