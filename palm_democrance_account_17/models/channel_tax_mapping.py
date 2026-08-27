from odoo import api, fields, models


class ChannelTaxMapping(models.Model):
    _name = 'channel.tax.mapping'
    _inherit = ['base.channel.mapping', 'mail.thread', 'mail.activity.mixin']
    _description = 'Channel Tax Mapping'

    odoo_id = fields.Many2one('account.tax', string="Odoo Tax", required=True, )
    feed_id = fields.Many2one('tax.feed', string='TAx Feed', index=True)
