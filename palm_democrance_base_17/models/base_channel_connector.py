from odoo import api, fields, models


class BaseChannelConnector(models.Model):
    _name = 'base.channel.connector'
    _description = 'Base Channel Connector'

    name = fields.Char('Channel Name', required=True, translate=True)
    code = fields.Char('Code')
    active = fields.Boolean(default=True)
    prod_environment = fields.Boolean("Environment", help="Set to True if your credentials are certified for production.")
    url = fields.Char('URL', required=True)
    api_key = fields.Char('API Key')
    api_secret = fields.Char('API Secret')
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    def toggle_prod_environment(self):
        for c in self:
            c.prod_environment = not c.prod_environment

