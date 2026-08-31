from odoo import api, fields, models
from odoo.tools import frozendict

class PurchaseRequestLine(models.Model):
    _inherit = "purchase.request.line"

    department_id = fields.Many2one(comodel_name="hr.department", related="request_id.department_id",
            string="Department", store=True,)
    account = fields.Many2one(comodel_name="account.account",
            related="product_id.property_account_expense_id",
            string="Expense Account", store=True, readonly=True,)
    analytic_distribution = fields.Json(
            string="Analytic Distribution",
            compute="_compute_analytic_distribution",
            store=True,
            copy=True,
            readonly=False,
    )

    @api.depends(
            "product_id",
            "product_id.categ_id",
            "account",
            "account.code",
            "department_id",
            "company_id",
            "request_id.requested_by",
            "request_id.requested_by.partner_id",
    )
    def _compute_analytic_distribution(self):
            distribution_model = self.env["account.analytic.distribution.model"]

            for line in self:
                    arguments = frozendict({
                            "product_id": line.product_id.id,
                            "product_categ_id": line.product_id.categ_id.id,
                            "partner_id": line.request_id.requested_by.partner_id.id,
                            "partner_category_id": line.request_id.requested_by.partner_id.category_id.ids,
                            "account_prefix": line.account.code,
                            "company_id": line.company_id.id,
                            "department_id": line.department_id.id,
                    })
                    line.analytic_distribution = distribution_model._get_distribution(arguments) or False

    def _validate_analytic_distribution(self):
            for line in self:
                    line._validate_distribution(
                            product=line.product_id.id,
                            business_domain="purchase_request",
                            company_id=line.company_id.id,
                    )
