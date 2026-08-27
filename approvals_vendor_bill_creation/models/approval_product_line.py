from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ApprovalProductLine(models.Model):
    _name = "approval.product.line"
    _inherit = ['approval.product.line', 'analytic.mixin']

    purchase_tax_ids = fields.Many2many('account.tax', 'approval_product_line_purchase_taxes_rel', domain=[('type_tax_use', '=', 'purchase')],)
    amount_with_tax = fields.Float(compute='_compute_amount_with_tax', store=True)
    purchase_line_id = fields.Many2one('purchase.order.line', 'Purchase Order Line', ondelete='set null',
                                       index='btree_not_null')

    @api.depends('quantity', 'amount', 'purchase_tax_ids')
    def _compute_amount_with_tax(self):
        for rec in self:
            tax = rec.purchase_tax_ids.compute_all(rec.amount, currency=self.env.company.currency_id, quantity=rec.quantity,)
            rec.amount_with_tax = (rec.quantity * rec.amount) + sum([t['amount'] for t in tax['taxes']])


    def create(self, vals_list):
        for val in vals_list:
            if val.get('approval_request_id',False) and not val.get('purchase_line_id', False):
                if self.env['approval.request'].sudo().browse(val['approval_request_id']).purchase_order_id:
                    raise UserError(_('You can not add line manually as its created from Purchase Order.'))
        return super().create(vals_list)

    @api.onchange('quantity')
    def _onchange_qty(self):
        if self.purchase_line_id:
            qty_invoiced = self.purchase_line_id.qty_invoiced
            qty_to_bill = self.purchase_line_id.product_qty - qty_invoiced
            if self.quantity > qty_to_bill:
                raise UserError('You are not able to invoice more than the demand qty in PO.')
