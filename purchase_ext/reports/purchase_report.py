from odoo import fields, models

class PurchaseReport(models.Model):
    _inherit = 'purchase.report'

    discount_amount = fields.Float('Discount Amount', readonly=True)
    discount = fields.Float('Discount (%)', readonly=True)
    amount_without_discount = fields.Float('Amount Before Discount', readonly=True)

    def _select(self):
        select_str = super(PurchaseReport, self)._select()
        select_str = select_str.replace(
            "count(*) as nbr_lines,",
            "count(*) as nbr_lines, sum(l.discount_amount) as discount_amount, min(l.discount) as discount, sum(l.amount_without_discount) as amount_without_discount,"
        )
        return select_str