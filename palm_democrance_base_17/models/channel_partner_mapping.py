from odoo import api, fields, models


class ChannelPartnerMapping(models.Model):
    _name = 'channel.partner.mapping'
    _inherit = ['base.channel.mapping', 'mail.thread', 'mail.activity.mixin']
    _description = 'Channel Partner Mapping'

    odoo_id = fields.Many2one('res.partner', string="Odoo Partner", required=True, readonly=True)
    feed_id = fields.Many2one('partner.feed', string='Partner Feed', index=True, readonly=True)

    # def action_open_odoo_record(self):
    #     return {
    #         'type': 'ir.actions.act_window',
    #         # 'name': 'Partner',
    #         'view_mode': 'form',
    #         'res_model': self.odoo_id._name,
    #         'res_id': self.odoo_id.id,
    #     }
    #
    # def action_open_feed(self):
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Partner Feed',
    #         'view_mode': 'form',
    #         'res_model': 'partner.feed',
    #         'res_id': self.feed_id.id,
    #     }