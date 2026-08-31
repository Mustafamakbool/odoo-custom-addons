from odoo import models


class PurchaseRequest(models.Model):
    _inherit = "purchase.request"

    def button_to_approve(self):
        active_lines = self.mapped("line_ids").filtered(
            lambda line: not line.cancelled and line.product_qty
        )
        active_lines._validate_analytic_distribution()
        return super().button_to_approve()