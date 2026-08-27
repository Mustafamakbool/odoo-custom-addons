from odoo import api, fields, models


class ApprovalRequest(models.Model):
    _inherit = 'approval.request'

    has_product_amount = fields.Selection(related="category_id.has_product_amount")
    

