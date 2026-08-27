# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    date_expire = fields.Datetime(string='Expiry Date', tracking=False)

    order_date = fields.Date(
        string="Order Date",
        help="Date when the order was placed"
    )

    # billed_amount = fields.Monetary(
    #     string="Billed Amount",
    #     compute='_compute_paid_amount',
    #     store=True,
    #     help="Total amount billed for this order"
    # )
    paid_amount = fields.Monetary(
        string="Paid Amount",
        compute='_compute_paid_amount',
        store=True,
        help="Amount already paid for this order"
    )

    # unbilled_amount = fields.Monetary(
    #     string="Unbilled Amount",
    #     compute='_compute_paid_amount',
    #     store=True,
    #     help="Amount that has been ordered but not yet billed"
    # )
    # unpaid_amount = fields.Monetary(
    #     string="Unpaid Amount",
    #     compute='_compute_paid_amount',
    #     store=True,
    #     help="Amount that has been billed but not yet paid"
    # )
    remaining_amount = fields.Monetary(
        string="Remaining Amount",
        compute='_compute_paid_amount',
        store=True,
        help="Total amount remaining to be paid for this order"
    )
    
    po_type = fields.Selection(
        selection=[
            ('standard', 'Standard PO'),
            ('single', 'Single Source')
        ],
        string="PO Type",
        default='standard',
        required=True
    )

    buyer_id = fields.Many2one(
        'res.users', related='purchase_request_id.requested_by',
        string="Buyer/PR Requester",
        help="Person who requested the purchase"
    )

    closure_status = fields.Selection(
        selection=[
            ('open', 'Open'),
            ('closed', 'Closed')
        ],
        compute='_compute_closure_status',
        string="Closure Status",
    )
    not_followed_policy = fields.Boolean(string='Not Followed the Procurement Policy', default=False, tracking=True,
                                         help='When checked, indicates this PO does not follow procurement policy')
    nfp = fields.Text(string='NFP', default='NFP')

    @api.onchange('purchase_request_id')
    def _set_order_date(self):
        for rec in self:
            if rec.purchase_request_id:
                rec.order_date = rec.purchase_request_id.date_start

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date > record.end_date:
                raise UserError("Start Date cannot be after End Date")

    @api.depends('invoice_ids.amount_total', 'invoice_ids.state','invoice_ids.payment_state')
    def _compute_paid_amount(self):
        for order in self:
            paid = 0.0
            billed_amount = abs(sum(order.invoice_ids.filtered(lambda i: i.state == 'posted' and i.move_type == 'in_invoice' and i.payment_state != 'reversed' and not i.reversal_move_id).mapped('invoice_line_ids')\
                .filtered(lambda l: l.purchase_line_id.order_id.id == order.id).mapped('price_subtotal')))
            # reversed_amount = abs(sum(order.invoice_ids.filtered(lambda i: i.state == 'cancel' and i.move_type == 'in_refund').mapped('invoice_line_ids')\
            #     .filtered(lambda l: l.purchase_line_id.order_id.id == order.id).mapped('price_subtotal')))
            # remaining_billed_amount = billed_amount - reversed_amount
            # unpaid_amount = abs(sum(order.invoice_ids.filtered(lambda i: i.state == 'posted' and i.move_type == 'in_invoice' and i.payment_state == 'not_paid').mapped('invoice_line_ids')\
            #     .filtered(lambda l: l.purchase_line_id.order_id.id == order.id).mapped('price_subtotal')))
            # paid = abs(sum(order.invoice_ids.filtered(lambda i: i.state == 'posted' and i.move_type == 'in_invoice' and i.payment_state in ['paid','partial','in_payment']).mapped('invoice_line_ids')\
            #     .filtered(lambda l: l.purchase_line_id.order_id.id == order.id).mapped('price_subtotal')))
            # order.billed_amount = billed_amount
            # order.unbilled_amount = order.amount_untaxed - billed_amount
            # order.unpaid_amount = unpaid_amount
            order.paid_amount = billed_amount
            order.remaining_amount = order.amount_untaxed - billed_amount
            

    @api.depends('amount_total', 'paid_amount', 'remaining_amount')
    def _compute_closure_status(self):
        for order in self:
            if order.remaining_amount == 0.0:
                order.closure_status = 'closed'
            else:
                order.closure_status = 'open'


    def write(self, vals):
        res =  super(PurchaseOrder, self).write(vals)
        if 'purchase_request_id' in vals:
            self.order_date = self.purchase_request_id.date_start
        return res


    @api.model_create_multi
    def create(self, vals):
        res = super(PurchaseOrder, self).create(vals)
        if not res.order_date:
            res.order_date = res.purchase_request_id.date_start if res.purchase_request_id else fields.Date.today()
        return res

