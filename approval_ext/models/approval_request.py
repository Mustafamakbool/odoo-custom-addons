# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ApprovalRequest(models.Model):
    _inherit = 'approval.request'

    approver_status = fields.Selection([
        ('new', 'New'),
        ('pending', 'To Approve'),
        ('waiting', 'Waiting'),
        ('approved', 'Approved'),
        ('refused', 'Refused'),
        ('cancel', 'Cancel')],
        string="First Approver Status", compute='_compute_first_approver_status', store=True, index=True)

    @api.depends('approver_ids.status', 'approver_ids.sequence')
    def _compute_first_approver_status(self):
        for request in self:
            if request.approver_ids:
                first_approver = min(request.approver_ids, key=lambda x: x.sequence)
                request.approver_status = first_approver.status
            else:
                request.approver_status = False