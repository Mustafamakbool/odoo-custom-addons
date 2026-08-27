from odoo import models, fields, api


class PurchaseOrderLineAnalyticDistibution(models.Model):
    _inherit = 'purchase.order.line'
           
    @api.depends('product_id', 'order_id.partner_id', 'account_id', 'department_id')
    def _compute_analytic_distribution(self):
        for line in self:
            if not line.display_type:
                distribution = self.env['account.analytic.distribution.model']._get_distribution({
                    "product_id": line.product_id.id,
                    "product_categ_id": line.product_id.categ_id.id,
                    "partner_id": line.order_id.partner_id.id,
                    "partner_category_id": line.order_id.partner_id.category_id.ids,
                    "company_id": line.company_id.id,
                    "department_id": line.department_id.id,
                    "account_prefix": line.account_id.code,
                })
                line.analytic_distribution = distribution or line.analytic_distribution

