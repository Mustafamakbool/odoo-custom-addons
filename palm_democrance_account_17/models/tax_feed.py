from odoo import api, fields, models
from datetime import date, datetime, timedelta


class TaxFeed(models.Model):
    _name = 'tax.feed'
    _inherit = ['base.channel.feed', 'mail.thread', 'mail.activity.mixin']
    _description = 'Tax Feed'
    mapping_object = 'channel.tax.mapping'

    name = fields.Char(string="Tax Name")
    type_tax_use = fields.Selection([
        ('sale', 'Sale'),
        ('purchase', 'Purchase'),
        ('none', 'None'),
    ], string="Tax Type")
    amount = fields.Float("Amount")
    price_include = fields.Boolean("Included in Price", help="Check this if the price you use on the product and invoices includes this tax.")

    def fetch_record_vals(self):
        vals = super().fetch_record_vals()
        vals.update({
            'name': self.name,
            'type_tax_use': self.type_tax_use,
            'amount': self.amount,
            'price_include': self.price_include,
            'channel_doc_id': self.channel_doc_id,
            'company_id': self.channel_id.company_id.id,
        })
        return vals

    def action_open_tax(self):
        mapping = self.env['channel.tax.mapping'].search([('feed_id', '=', self.id)], limit=1)
        if mapping and mapping.odoo_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Tax',
                'view_mode': 'form',
                'res_model': 'account.tax',
                'res_id': mapping.odoo_id.id,
            }

    def action_open_tax_mapping(self):
        mapping = self.env['channel.tax.mapping'].search([('feed_id', '=', self.id)], limit=1)
        if mapping:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Tax Mapping',
                'view_mode': 'form',
                'res_model': 'channel.tax.mapping',
                'res_id': mapping.id,
            }