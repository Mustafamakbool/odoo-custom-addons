# Copyright 2018-2019 ForgeFlow, S.L.
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from unittest.result import failfast
from odoo import _, api, fields, models, exceptions
from odoo.exceptions import UserError
import json


class HrDepartment(models.Model):
    _inherit = "hr.department"

    analytic_precision = fields.Integer(
        store=False,
        default=lambda self: self.env['decimal.precision'].precision_get("Percentage Analytic"),
    )
    analytic_distribution = fields.Json(string='Analytic Distribution')
    general_budget_id = fields.Many2one('account.budget.post', 'Budgetary Position')
