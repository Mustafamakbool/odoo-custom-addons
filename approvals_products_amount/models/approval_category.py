from odoo import api, fields, models
from odoo.addons.approvals.models.approval_category import CATEGORY_SELECTION


class ApprovalCategory(models.Model):
    _inherit = 'approval.category'

    has_product_amount = fields.Selection(CATEGORY_SELECTION, string="Has Product Amount", default="no", required=True)

    

