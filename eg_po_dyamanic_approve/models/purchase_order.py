from odoo import models, fields, api, _
from odoo.exceptions import UserError
import requests
import json

APPROVE_ACTIVITY_TEXT = 'Approval is required!'


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    purchase_team_id = fields.Many2one(comodel_name="purchase.order.teams", string="Purchase Team", readonly=True, default=lambda x:x.default_purchase_team_id())
    purchase_approve_line = fields.One2many(comodel_name="purchase.approve.route", inverse_name="purchase_id")
    approval_ribbon_display = fields.Char(compute="_compute_approval_ribbon_display")
    approve_state = fields.Selection([
        ('new', 'New'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], default='new', copy=False)
    show_confirm = fields.Boolean(string='Show Confirm', default=False, compute='_compute_confirm')
    user_turn = fields.Many2one('res.users', compute='compute_show_approve', store=True)
    is_editable = fields.Boolean(compute="_compute_is_editable", readonly=True)

    @api.depends('purchase_approve_line.approval_turn')
    def compute_show_approve(self):
        for rec in self:
            if rec.purchase_approve_line:
                user_turn = self.env['purchase.approve.route'].search(
                    [('approval_turn', '=', True), ('purchase_id', '=', rec.id)], limit=1)
                rec.user_turn = self.env['res.users'].search([('partner_id', '=', user_turn.partner_id.id)], limit=1)
            else:
                rec.user_turn = False

    def button_draft(self):
        self.purchase_approve_line.write({'state': 'draft'})
        self.write({'approve_state': 'new'})
        self._get_team_approver()
        res = super(PurchaseOrder, self).button_draft()
        return res

    def _compute_approval_ribbon_display(self):

        def get_text(p):
            if p.state not in ['purchase', 'done', 'cancel'] and p.approve_state == "submitted":
                for line in p.purchase_approve_line:
                    if line.state == "draft":
                        return f"{line.role or ''} Approval"
            return ""

        def shorten_str(string):
            if len(string) <= 24:
                return string
            else:
                return string[:21] + "..."

        for purchase in self:
            purchase.approval_ribbon_display = shorten_str(get_text(purchase))

    def default_purchase_team_id(self):
        return self.env['purchase.order.teams'].search([('type','=','po')], limit=1).id

    def _get_team_approver(self):
        for res in self:
            if res.purchase_team_id:
                first_approver = True
                for member_id in res.purchase_team_id.team_member:
                    if res.currency_id == res.company_id.currency_id:
                        amount_total = res.amount_total
                    else:
                        amount_total = res.amount_total * res.currency_id.rate
                    if member_id.min_amount <= amount_total and member_id.max_amount >= amount_total:
                        if first_approver == True:
                            self.env["purchase.approve.route"].create({
                                "purchase_id": res.id,
                                "partner_id": member_id.partner_id.id,
                                "role": member_id.role,
                                "state": "draft",
                                "approval_turn": True,
                            })
                            first_approver = False
                        else:
                            self.env["purchase.approve.route"].create({
                                "purchase_id": res.id,
                                "partner_id": member_id.partner_id.id,
                                "role": member_id.role,
                                "state": "draft",
                                "approval_turn": False,
                            })

    @api.model
    def create(self, vals):
        res = super(PurchaseOrder, self).create(vals)
        if res.purchase_team_id:
            res._get_team_approver()
        return res

    @api.model
    def write(self, vals):
        res = super(PurchaseOrder, self).write(vals)
        if self.approve_state in ['new']:
            if self.purchase_approve_line:
                self.purchase_approve_line.unlink()
                if self.purchase_team_id:
                    self._get_team_approver()
        return res

    @api.depends('purchase_approve_line', 'purchase_approve_line.state')
    def _compute_confirm(self):
        for rec in self:
            rec.show_confirm = False
            if rec.purchase_approve_line.filtered(lambda l: l.state != 'done'):
                rec.show_confirm = False
            else:
                rec.show_confirm = True

    def button_confirm(self):
        if self.purchase_approve_line:
            if self.purchase_approve_line.filtered(lambda l: l.state != 'done'):
                raise UserError(_('%s Order is not approved') % self.name)
        return super(PurchaseOrder, self).button_confirm()

    def button_cancel(self):
        if self.purchase_approve_line:
            self.purchase_approve_line.unlink()
        return super(PurchaseOrder, self).button_cancel()

    def button_approved(self):
        flag = True
        if self.purchase_approve_line:
           # if self.purchase_approve_line.filtered(lambda l: l.partner_id.id == self.env.user.partner_id.id):
             #   for line_id in self.purchase_approve_line.filtered(lambda l: l.partner_id.id == self.env.user.partner_id.id):
            flag2 = True
            for line_id in self.purchase_approve_line:
                if flag2 :
                    if line_id.state == 'draft':
                        flag2 = False
                    
                        if line_id.partner_id.id == self.env.user.partner_id.id:
                            if line_id.check_budget:
                                for line in self.line_ids:
                                    if line.budget_state in ('no', 'above'):
                                        flag = False
                            if flag :
                                line_id.write({"state": "done"})
                                self.mark_prev_approve_activity()
                                self.notify_next_approver()
                                self.update_approve_state()
                            if not flag:
                                raise UserError(_("Sorry, Please check the budget ") )
                        else:
                            raise UserError(_("Sorry, you don't have access for approve %s Order") % self.name)     

        if all(map(lambda x: x == 'done', self.purchase_approve_line.mapped('state'))):
            self.write({"state": "approved"})

    def approve_purchase(self):
        if self.approve_state != "submitted":
            return

        if self.purchase_approve_line:
            flag3 = False
            for approver in self.purchase_approve_line:

                if approver.approval_turn == True:
                    flag3 = True
                    approver.approval_turn = False
                elif approver.approval_turn == False and flag3 == True:
                    approver.approval_turn = True
                    flag3 = False
                    break
           # approve_line_ids = self.purchase_approve_line.filtered(lambda l: l.partner_id.id == self.env.user.partner_id.id and l.state == 'draft')
            flag2 = True
            for line_id in self.purchase_approve_line:
                if flag2 :
                    if line_id.state == 'draft':
                        flag2 = False
                        if line_id.partner_id.id == self.env.user.partner_id.id:
    
                            line_id.write({
                                "state": "done"
                            })
                            self.mark_prev_approve_activity()
                            self.notify_next_approver()
                            self.update_approve_state()
                        else:
                            raise UserError(_("Sorry, you don't have access for approve %s Order") % self.name)

    def update_approve_state(self):
        self.ensure_one()
        if all(l.state == "done" for l in self.purchase_approve_line):
            self.write({'approve_state': 'approved'})
        if any(l.state == "cancel" for l in self.purchase_approve_line):
            self.write({'approve_state': 'rejected'})

    def disapprove_purchase(self):
        self.ensure_one()
        if self.purchase_approve_line:
            if self.purchase_approve_line.filtered(lambda l: l.partner_id.id == self.env.user.partner_id.id):
                for line_id in self.purchase_approve_line.filtered(lambda l: l.partner_id.id == self.env.user.partner_id.id):
                    line_id.write({
                        "state": "cancel"
                    })
            else:
                raise UserError(_("Sorry, you don't have access for cancel %s Order") % self.name)

        # Standard Cancel Button
        for inv in self.invoice_ids:
            if inv and inv.state not in ('cancel', 'draft'):
                raise UserError(_("Unable to cancel this purchase order. You must first cancel the related vendor bills."))
        self.write({'state': 'cancel', 'mail_reminder_confirmed': False})

    def notify_next_approver(self):
        self.ensure_one()

        for line in self.purchase_approve_line:
            if line.state == "draft" and line.partner_id.user_ids:
                self.activity_schedule('mail.mail_activity_data_todo', user_id=line.partner_id.user_ids[0].id, note=APPROVE_ACTIVITY_TEXT)
                return

    def submit_for_approve(self):
        self.ensure_one()
        self.notify_next_approver()
        self.write({'approve_state': 'submitted'})

    def get_prev_approve_activity(self):
        self.ensure_one()
        result = []
        for activity_id in self.activity_ids:
            if APPROVE_ACTIVITY_TEXT in activity_id.note:
                result.append(activity_id)
        return result

    def mark_prev_approve_activity(self):
        self.ensure_one()
        activity_ids = self.get_prev_approve_activity()
        for activity in activity_ids:
            if activity.user_id.id == self.env.user.id:
                activity.action_done()

    @api.depends('approve_state')
    def _compute_is_editable(self):
        for rec in self:
            if rec.approve_state == "new":
                rec.is_editable = True
            else:
                rec.is_editable = False
