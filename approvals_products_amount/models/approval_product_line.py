from odoo import api, fields, models


class ApprovalProductLine(models.Model):
    _inherit = 'approval.product.line'

    amount = fields.Float("Unit Price")

