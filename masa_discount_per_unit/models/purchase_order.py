from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    @api.depends(
        'order_line.price_total',
        'order_line.price_subtotal',
        'order_line.price_tax'
    )
    def _amount_all(self):

        for order in self:

            amount_untaxed = sum(
                line.price_subtotal
                for line in order.order_line
            )

            amount_tax = sum(
                line.price_tax
                for line in order.order_line
            )

            order.update({
                'amount_untaxed': amount_untaxed,
                'amount_tax': amount_tax,
                'amount_total': amount_untaxed + amount_tax,
            })