# from odoo import api, fields, models

# DEPARTMENT_PLAN_PARAM = 'masa_department_cost_centers.department_plan_id'
# COST_CENTER_PLAN_PARAM = 'masa_department_cost_centers.cost_center_plan_id'


# class AccountMoveLine(models.Model):
#     _inherit = 'account.move.line'

#     department_analytic_id = fields.Many2one(
#         comodel_name='account.analytic.account',
#         string='Department (Analytic)',
#         compute='_compute_department_cost_center',
#         store=True,
#         help='Analytic account belonging to the Department plan, '
#              'extracted from the Analytic Distribution of this line.',
#     )
#     cost_center_analytic_id = fields.Many2one(
#         comodel_name='account.analytic.account',
#         string='Cost Center (Analytic)',
#         compute='_compute_department_cost_center',
#         store=True,
#         help='Analytic account belonging to the Cost Center plan, '
#              'extracted from the Analytic Distribution of this line.',
#     )

#     @api.depends('analytic_distribution')
#     def _compute_department_cost_center(self):
#         department_plan_id, cost_center_plan_id = self._get_department_cost_center_plan_ids()

#         for line in self:
#             department = self.env['account.analytic.account']
#             cost_center = self.env['account.analytic.account']

#             if line.analytic_distribution:
#                 analytic_account_ids = set()
#                 for key in line.analytic_distribution.keys():
#                     analytic_account_ids.update(int(account_id) for account_id in key.split(','))

#                 accounts = self.env['account.analytic.account'].browse(analytic_account_ids)
#                 for account in accounts:
#                     if department_plan_id and account.plan_id.id == department_plan_id:
#                         department = account
#                     elif cost_center_plan_id and account.plan_id.id == cost_center_plan_id:
#                         cost_center = account

#             line.department_analytic_id = department.id
#             line.cost_center_analytic_id = cost_center.id

#     def _get_department_cost_center_plan_ids(self):
#         """Reads the analytic plan IDs from System Parameters so they can be
#         adjusted per environment (local / pre-prod / production) without
#         touching the code."""
#         icp = self.env['ir.config_parameter'].sudo()
#         department_plan_id = icp.get_param(DEPARTMENT_PLAN_PARAM)
#         cost_center_plan_id = icp.get_param(COST_CENTER_PLAN_PARAM)
#         return (
#             int(department_plan_id) if department_plan_id else False,
#             int(cost_center_plan_id) if cost_center_plan_id else False,
#         )
