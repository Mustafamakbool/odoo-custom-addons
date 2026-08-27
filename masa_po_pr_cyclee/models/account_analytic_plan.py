from odoo import api, fields, models

class AccountAnalyticApplicability(models.Model):
    _inherit = "account.analytic.applicability"

    business_domain = fields.Selection(
        selection_add=[
            ("purchase_request", "Purchase Request"),
        ],
        ondelete={
            "purchase_request": "cascade",
        },
    )