from odoo import api, fields, models, _
from odoo.exceptions import UserError


class BaseChannelMapping(models.AbstractModel):
    _name = 'base.channel.mapping'
    _description = 'Base Channel Mapping'

    '''
    The inherited class should use "odoo_id" as field name for referencing the corresponding odoo class
    '''

    name = fields.Char('Name', required=True, translate=True)
    active = fields.Boolean(default=True, readonly=True)
    channel_id = fields.Many2one('base.channel.connector', string='Channel', index=True)
    channel_doc_id = fields.Char('Channel Doc ID')
    need_update = fields.Boolean('Need Update')
    default_form_view_ref_id = fields.Many2one('ir.ui.view', string='Default Form View', readonly=True)

    def prepare_mapping_vals(self, odoo_record, record_vals, feed_info):
       
        return {
            # 'name': record_vals.get('name', odoo_record.name),
            'name': feed_info.get('name', odoo_record.name),
            'odoo_id': odoo_record.id,
            'channel_doc_id': feed_info['channel_doc_id'],
            'channel_id': feed_info['channel_id'],
            'feed_id': feed_info['feed_id'],

        }

    def create_mapping(self, record_vals, feed_info):
        ### Create mapped odoo record
        odoo_record = self.odoo_id.sudo().create(record_vals)

        ### Prepare vals for creating mapping record
        mapping_vals = self.prepare_mapping_vals(odoo_record, record_vals, feed_info)
        ### Create mapping record
        self.create(mapping_vals)

        return odoo_record

    def action_open_odoo_record(self):
        return {
            'type': 'ir.actions.act_window',
            # 'name': 'Partner',
            'view_mode': 'form',
            'res_model': self.odoo_id._name,
            'res_id': self.odoo_id.id,
        }

    def action_open_feed(self):
        return {
            'type': 'ir.actions.act_window',
            # 'name': 'Partner Feed',
            'view_mode': 'form',
            'res_model': self.feed_id._name,
            'res_id': self.feed_id.id,
        }

    def fetch_odoo_record(self, **record_vals):
        if not record_vals.get('channel_doc_id', False):
            raise UserError(_('Channel Document ID missing while fetching Odoo record!'))

        ### Search in mapping table if record exist
        channel_mapping = self.search([
            ('channel_doc_id', '=', record_vals['channel_doc_id'])
        ])
        if channel_mapping:
            return channel_mapping.odoo_id

        ### If mapping doesn't exist then either the feed is not processed or feed is missing
        ### 1. Feed is there but not processed (feed.state == draft)


        ### 2. If feed is missing, then create and process feed


        return odoo_record
