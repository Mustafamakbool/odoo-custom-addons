from odoo import models, fields, api, _

class ApprovalRequest(models.Model):
   _inherit = 'approval.request'
   
   line_manager_approver = fields.Many2one(
      'res.users',
      string='Line Manager',
      copy=False,
      readonly=True,
      store=True,
      compute= '_compute_line_manager_id'
      )
   
   @api.depends('request_status', 'category_id', 'approver_ids')
   def _compute_line_manager_id(self):

      for rec in self:
         if rec.request_status == 'approved':
            if rec.category_id.manager_approval == 'required':
               rec.line_manager_approver = rec.approver_ids[0].user_id
            else:
               rec.line_manager_approver = False   
         else:
            rec.line_manager_approver = False
