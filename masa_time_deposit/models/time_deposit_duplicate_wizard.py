from odoo import api, fields, models


class TimeDepositDuplicateWizard(models.TransientModel):
    _name = 'time.deposit.duplicate.wizard'
    _description = 'Time Deposit Duplicate Confirmation'

    time_deposit_id = fields.Many2one(
        comodel_name='time.deposit',
        string='Time Deposit',
        required=True,
    )
    duplicate_id = fields.Many2one(
        comodel_name='time.deposit',
        string='Existing Time Deposit',
        required=True,
    )
    message = fields.Html(string='Message', compute='_compute_message')

    @api.depends('duplicate_id')
    def _compute_message(self):
        for wizard in self:
            dup = wizard.duplicate_id
            wizard.message = (
                '<p>A Time Deposit with the exact same data already exists:</p>'
                '<ul>'
                '<li><b>Number:</b> %s</li>'
                '<li><b>Created by:</b> %s</li>'
                '</ul>'
                '<p>Do you still want to confirm this new Time Deposit?</p>'
            ) % (dup.name or 'New', dup.create_uid.name or '')

    def action_confirm_anyway(self):
        self.ensure_one()
        return self.time_deposit_id.with_context(
            skip_duplicate_check=True).action_create()
