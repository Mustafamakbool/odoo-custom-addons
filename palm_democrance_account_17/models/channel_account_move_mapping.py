from odoo import api, fields, models


class ChannelAccountMoveMapping(models.Model):
    _name = 'channel.accountmove.mapping'
    _inherit = ['base.channel.mapping', 'mail.thread', 'mail.activity.mixin']
    _description = 'Channel AccountMove Mapping'

    feed_id = fields.Many2one('account.move.feed', string='Account Move Feed', index=True, readonly=True)
    odoo_id = fields.Many2one('account.move', string="Odoo Account Move", required=True, readonly=True)

    # def clean_record_vals(self, **record_vals):
    #     record_vals = super().clean_record_vals(**record_vals)
    #     return record_vals