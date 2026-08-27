# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError


class TdConfig(models.Model):
    """Singleton holding the Time Deposit auto-post switch. The value here is a
    *default for future* Time Deposits only: each TD snapshots it at creation,
    so flipping this switch never changes deposits that already exist."""
    _name = 'td.config'
    _description = 'Time Deposit Settings'

    name = fields.Char(default='Time Deposit Settings', readonly=True)
    auto_post = fields.Boolean(
        string='Auto-post journal entries',
        help='When enabled, journal entries of NEW Time Deposits are posted '
             'automatically on Create. Existing Time Deposits are not affected.',
        readonly=True,
    )

    @api.model
    def _get_singleton(self):
        record = self.sudo().search([], limit=1)
        if not record:
            record = self.sudo().create({})
        return record

    @api.model
    def get_auto_post(self):
        return self._get_singleton().auto_post

    @api.model
    def action_open_settings(self):
        record = self._get_singleton()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Auto Posting',
            'res_model': 'td.config',
            'view_mode': 'form',
            'res_id': record.id,
            'target': 'current',
        }

    def _check_autopost_rights(self):
        if not self.env.user.has_group('masa_time_deposit.group_time_deposit_autopost'):
            raise UserError('Only the Auto-Post Manager group can change this setting.')

    def action_enable_auto_post(self):
        self._check_autopost_rights()
        self.sudo().write({'auto_post': True})

    def action_disable_auto_post(self):
        self._check_autopost_rights()
        self.sudo().write({'auto_post': False})


class TdApproverRoute(models.Model):
    """Singleton list of the users who make up the Time Deposit approval route.
    They are the ones notified and shown on every TD's Approvers tab."""
    _name = 'td.approver.route'
    _description = 'Time Deposit Approvers Route'

    name = fields.Char(default='TD Approvers', readonly=True)
    approver_ids = fields.Many2many(
        comodel_name='res.users',
        string='TD Approvers',
        help='Users allowed to receive and approve Time Deposit requests. '
             'They must also be in the "Approver" group to actually approve.',
    )

    @api.model
    def _get_singleton(self):
        record = self.sudo().search([], limit=1)
        if not record:
            record = self.sudo().create({})
        return record

    @api.model
    def action_open_route(self):
        record = self._get_singleton()
        return {
            'type': 'ir.actions.act_window',
            'name': 'TD Approvers',
            'res_model': 'td.approver.route',
            'view_mode': 'form',
            'res_id': record.id,
            'target': 'current',
        }
