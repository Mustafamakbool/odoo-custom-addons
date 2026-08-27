from odoo import api, models # type: ignore


class ApprovalRequest(models.Model):
    _inherit = 'approval.request'

    @api.onchange('purchase_order_id')
    def onchange_purchase_order(self):
        if not self.purchase_order_id:
            return
        self.product_line_ids = [(5, 0, 0)]
        new_lines = []
        for po_line in self.purchase_order_id.order_line:
            amount = po_line.price_subtotal / po_line.product_qty
            qty_invoiced = po_line.qty_invoiced
            qty_to_bill = po_line.product_qty - qty_invoiced
            if qty_to_bill > 0:
                new_lines.append((0, 0, {
                    'product_id': po_line.product_id.id,
                    'description': po_line.name,
                    'amount': amount,
                    'quantity': qty_to_bill,
                    'purchase_tax_ids': po_line.taxes_id.ids,
                    'purchase_line_id': po_line.id,
                    'analytic_distribution': po_line.analytic_distribution,
                }))
        self.product_line_ids = new_lines