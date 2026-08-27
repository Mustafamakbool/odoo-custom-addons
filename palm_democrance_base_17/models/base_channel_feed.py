from odoo import api, fields, models


class BaseChannelFeed(models.AbstractModel):
    _name = 'base.channel.feed'
    _description = 'Base Channel Feed'

    name = fields.Char('Feed Name', translate=True)
    active = fields.Boolean(default=True)
    channel_id = fields.Many2one('base.channel.connector', string='Channel', index=True)
    channel_doc_id = fields.Char('Core Reference Number')
    state = fields.Selection([
            ('draft', 'Draft'),
            ('done', 'Done'),
            ('error', 'Error'),
            ('cancel', 'Cancel'),
        ], string='Status', index=True, readonly=True, copy=False, default='draft', tracking=True)

    def fetch_record_vals(self):
        
        ### Implemented by child class
        return {}

    def do_action_process(self):
        ### 1. Clean the vals
        record_vals = self.fetch_record_vals()
        
        ### 2. Create mapping record
        # try:
        if True:
            mapping_object = getattr(self, 'mapping_object')
            feed_info = {'channel_doc_id': self.channel_doc_id, 'channel_id':self.channel_id.id, 'feed_id':self.id, 'name':self.name}

            odoo_record = self.env[mapping_object].create_mapping(record_vals, feed_info)
            self.state = 'done'
        # except Exception as e:
        #     self.state = 'error'

        return odoo_record

    def action_process(self):
        self.do_action_process()
        return True

    def action_cancel(self):
        self.state = 'cancel'

    def set_draft(self):
        self.state = 'draft'
