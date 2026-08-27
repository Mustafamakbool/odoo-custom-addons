# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class AccountMove(models.Model):
    _inherit = 'account.move'

    poster_id = fields.Many2one(comodel_name='res.partner', string='Posted By')
    posted_on = fields.Datetime(string='Posted On')
    reviewer_id = fields.Many2one(comodel_name='res.partner', string='Reviewed By')

    @api.onchange('currency_id')
    def _inverse_currency_id(self):
        """Method is extended to change to unit price of vendor bill if purchase order and vendor bill currency change."""
        res = super(AccountMove, self)._inverse_currency_id()
        for rec in self.invoice_line_ids:
            if not rec.purchase_line_id:
                continue
            if rec.purchase_line_id and rec.purchase_line_id.currency_id != rec.move_id.currency_id:
                currency_rate = self.env['res.currency']._get_conversion_rate(
                    from_currency=rec.purchase_line_id.order_id.currency_id,
                    to_currency=rec.company_id.currency_id,
                    company=rec.company_id,
                    date=rec.date or fields.Date.context_today(self),
                )
                # currency_rate = rec.purchase_line_id.order_id.currency_id.rate_ids[0].inverse_company_rate
                rec.price_unit = rec.purchase_line_id.price_unit * currency_rate
            else:
                rec.price_unit = rec.purchase_line_id.price_unit
                # rec.quantity = rec.purchase_line_id.product_qty
        return res

    def compute_poster_id(self):
        """Compute the user who posted the move."""
        for move in self:
            if move.state == 'draft':
                move.poster_id = False
                move.posted_on = False
            else:
                tracking = sorted((move.sudo().message_ids.filtered(
                    lambda msg: msg.subtype_id.name == 'Note' and msg.tracking_value_ids.filtered(
                        lambda r: r.field_id.id == self.env.ref(
                            'account.field_account_move__state').id and r.new_value_char == 'Posted'))), reverse=True)
                if tracking:
                    move.poster_id = tracking[0].author_id.id
                    move.posted_on = tracking[0].date
                else:
                    move.poster_id = False
                    move.posted_on = False
                    
            reviewer_ids = sorted((move.sudo().message_ids.filtered(lambda msg: msg.subtype_id == move.env.ref('base_tier_validation.mt_tier_validation_accepted'))), reverse=True)
            if reviewer_ids:
                move.reviewer_id = reviewer_ids[0].author_id.id
            else:
                move.reviewer_id = False
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'sticky': True,
                'type': 'success',
                'title': _("Notification"),
                'message': _("Posted By Computed Automatically"),
            }
        }