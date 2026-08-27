from odoo import api, fields, models

class PurchaseRequestLine(models.Model):
    _inherit = "purchase.request.line"

    department_id = fields.Many2one(comodel_name="hr.department", related="request_id.department_id",
            string="Department", store=True,)
    account = fields.Many2one(comodel_name="account.account",
            related="product_id.property_account_expense_id",
            string="Expense Account", store=True, readonly=True,)
