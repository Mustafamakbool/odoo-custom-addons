from odoo import api, fields, models


class PurchaseApproveRoute(models.Model):
    _inherit = 'purchase.approve.route'

    purchase_request_id = fields.Many2one('purchase.request')


