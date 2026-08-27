# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class SalesChannel(models.Model):
    _name = 'sales.channel'
    _description = "Sales Channel"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string="Name", index=True, copy=False)


class CommissionSource(models.Model):
    _name = 'commission.source'
    _description = "Commission Source"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'
    _rec_name = 'source'

    source = fields.Char(string="Source", index=True, copy=False)
    # aggregator = fields.Char(string="Aggregator", index=True, copy=False, help='Ananas, BCare, Temeeni etc')
    sales_channel_id = fields.Many2one(
        'sales.channel', ondelete='restrict',
        string='Sales Channel')


class CommissionMaster(models.Model):
    _name = 'commission.master'
    _description = "Commission Master"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'
    _rec_name = 'source'

    name = fields.Char(string="Name", index=True, copy=False)
    # sales_channel_id = fields.Many2one(
    #     'sales.channel',ondelete='restrict',
    #     string='Sales Channel')
    comm_source_id = fields.Many2one(
        'commission.source',ondelete='restrict',
        string='Source')
    source = fields.Char(string="Source", related="comm_source_id.source")
    company_commission_percent = fields.Float(string='Company Commission Percentage')
    aggregator_commission_percent = fields.Float(string='Aggregator Commission Percentage')
    active = fields.Boolean(string="Active", copy=False, default=True)
