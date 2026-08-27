# Copyright 2018-2019 ForgeFlow, S.L.
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from unittest.result import failfast
from odoo import _, api, fields, models, exceptions
from odoo.exceptions import UserError
import json

import logging

_logger = logging.getLogger(__name__)

APPROVE_ACTIVITY_TEXT = 'Approval is required!'

_STATES = [
    ("draft", "Draft"),
    ("to_approve", "Waiting For Approval"),
    ("approved", "Approved"),
    ("rejected", "Rejected"),
    ("done", "Done"),
]


class PurchaseRequest(models.Model):
    _name = "purchase.request"
    _description = "Purchase Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    budget_reserved = fields.Boolean('Budget Reserved?')

    def action_budget_unreserve(self):
        if self.line_ids.purchase_lines:
            if self.line_ids.purchase_lines.order_id.state != 'cancel':
                raise UserError(
                    _("You Can't UnReserve The Budget of this PR! Please cancel the related RFQ/PO First.")
                )
        lines = self.env['purchase.request.line'].sudo().search([('request_id', '=', self.id)],
                                                                order="analytic_distribution DESC")
        for line_id in lines:
            if line_id.analitic_line:
                line_id.analitic_line.reserved_amount = line_id.analitic_line.reserved_amount + line_id.estimated_cost
        self.budget_reserved = False

    def action_budget_reserve(self):
        current_date = self.date_start
        budget = self.env['crossovered.budget'].sudo().search(
            [('state', 'not in', ('draft', 'cancel')), ('date_from', '<=', current_date),
             ('date_to', '>=', current_date), ], limit=1)
        analitic_lines = self.env['crossovered.budget.lines'].sudo().search(
            [('crossovered_budget_id', '=', budget.id)])
        analitic_lines.write({'reservedqty': 0})
        lines = self.env['purchase.request.line'].sudo().search([('request_id', '=', self.id)],
                                                                order="analytic_distribution DESC")
        for line_id in lines:
            general_budget_id = line_id.general_budget_id
            post = self.env['account.budget.post'].browse(int(general_budget_id))
            if line_id.analitic_line:
                line_id.analitic_line.reserved_amount = line_id.analitic_line.reserved_amount - line_id.estimated_cost
        self.budget_reserved = True

    def budget_state_action(self):
        result = "no"
        current_date = self.date_start
        budget = self.env['crossovered.budget'].sudo().search(
            [('state', 'not in', ('draft', 'cancel')), ('date_from', '<=', current_date),
             ('date_to', '>=', current_date), ], limit=1)
        _logger.info('BudgetStage budget: %s', budget)
        budget_lines = self.env['crossovered.budget.lines'].sudo().search([('crossovered_budget_id', '=', budget.id)])
        _logger.info('BudgetStage budget_lines: %s', budget_lines)
        budget_lines.write({'reservedqty': 0})
        budget_line = False
        lines = self.env['purchase.request.line'].sudo().search([('request_id', '=', self.id)],
                                                                order="analytic_distribution DESC")
        for line_id in lines:
            general_budget_id = line_id.general_budget_id
            # if not general_budget_id:
            #     raise UserError(
            #         _("Please Add the Budgetary Position to Your Request.")
            #     )
            post = self.env['account.budget.post'].browse(int(general_budget_id))
            if line_id.analytic_distribution:
                if budget:
                    for line in line_id.analytic_distribution:
                        part = line
                        if ',' in line:
                            parts = line.split(',')
                            part = parts[0]
                        else:
                            part = part
                        _logger.info('BudgetStage part: %s', part)
                        if general_budget_id:
                            budget_line = self.env['crossovered.budget.lines'].sudo().search(
                                [('crossovered_budget_id', '=', budget.id), ('analytic_account_id', '=', int(part)),
                                 ('date_from', '<=', current_date), ('date_to', '>=', current_date),
                                 ('general_budget_id', '=', post.id)], limit=1)
                        else:
                            budget_line = self.env['crossovered.budget.lines'].sudo().search(
                                [('crossovered_budget_id', '=', budget.id), ('analytic_account_id', '=', int(part)),
                                 ('date_from', '<=', current_date), ('date_to', '>=', current_date)], limit=1)
                        _logger.info('BudgetStage budget_line: %s', budget_line)
                        if budget_line:
                            yearwise_budget_lines = self.env['crossovered.budget.lines'].sudo().search(
                                [('crossovered_budget_id', '=', budget.id), ('analytic_account_id', '=', int(part)),
                                 ('general_budget_id', '=', post.id)])
                            _logger.info('BudgetStage yearwise_budget_lines: %s', yearwise_budget_lines)

                            values = list(line_id.analytic_distribution.values())
                            _logger.info('BudgetStage values: %s', values)
                            values_count = 0
                            per = (values[values_count] / 100) * line_id.estimated_cost
                            _logger.info('BudgetStage per: %s', per)
                            # is_budget_remains = budget_line.reservedqty + per > abs(budget_line.planned_amount) - (abs(
                            #         budget_line.practical_amount) + budget_line.reserved_amount)

                            reservedqty = sum(yearwise_budget_lines.mapped('reservedqty'))
                            planned_amount = sum(yearwise_budget_lines.mapped('planned_amount'))
                            practical_amount = sum(yearwise_budget_lines.mapped('practical_amount'))
                            reserved_amount = sum(yearwise_budget_lines.mapped('reserved_amount'))

                            _logger.info('BudgetStage reservedqty: %s', reservedqty)
                            _logger.info('BudgetStage planned_amount: %s', planned_amount)
                            _logger.info('BudgetStage practical_amount: %s', practical_amount)
                            _logger.info('BudgetStage reserved_amount: %s', reserved_amount)
                            _logger.info('BudgetStage reserver+per: %s', reservedqty + per)
                            _logger.info('BudgetStage total: %s',
                                         (abs(planned_amount) - abs(practical_amount) + reserved_amount))

                            is_budget_remains = reservedqty + per > (
                                    abs(planned_amount) - abs(practical_amount) + reserved_amount)
                            _logger.info('BudgetStage is_budget_remains: %s', is_budget_remains)
                            if is_budget_remains:  # or line_id.estimated_cost > (budget_line.planned_amount - budget_line.practical_amount + budget_line.reserved_amount)
                                result = "above"
                                values_count += 1
                                budget_line.reservedqty += per
                                line_id.analitic_line = budget_line.id
                            else:
                                result = "within"
                                values_count += 1
                                budget_line.reservedqty += per
                                line_id.analitic_line = budget_line.id
                        else:
                            result = "no"
            elif line_id.general_budget_id and not line_id.analytic_distribution:
                analitic_line = self.env['crossovered.budget.lines'].sudo().search(
                    [('crossovered_budget_id', '=', budget.id),
                     ('general_budget_id', '=', line_id.general_budget_id.id),
                     ('analytic_account_id', '=', False),
                     ('date_from', '<=', current_date), ('date_to', '>=', current_date)], limit=1)
                if not analitic_line:
                    result = "no"
                if analitic_line:
                    yearwise_budget_lines = self.env['crossovered.budget.lines'].sudo().search(
                        [('crossovered_budget_id', '=', budget.id),
                         ('analytic_account_id', '=', False),
                         ('general_budget_id', '=', line_id.general_budget_id.id)])
                    _logger.info('BudgetStage yearwise_budget_lines11: %s', yearwise_budget_lines)

                    reservedqty = sum(yearwise_budget_lines.mapped('reservedqty'))
                    planned_amount = sum(yearwise_budget_lines.mapped('planned_amount'))
                    practical_amount = sum(yearwise_budget_lines.mapped('practical_amount'))
                    reserved_amount = sum(yearwise_budget_lines.mapped('reserved_amount'))

                    if line_id.estimated_cost > abs(planned_amount) - (abs(practical_amount) + abs(reserved_amount)):
                        result = "above"
                    else:
                        result = "within"
                        line_id.analitic_line = analitic_line.id
            else:
                raise UserError(
                    _("Please Add the Cost Center or the Budgetary Position to Your Request.")
                )
            line_id.budget_state = result
            budget_lines.write({'reservedqty': 0})

    @api.model
    def _company_get(self):
        return self.env["res.company"].browse(self.env.company.id)

    @api.model
    def _get_default_requested_by(self):
        return self.env["res.users"].browse(self.env.uid)

    @api.model
    def _get_default_name(self):
        return self.env["ir.sequence"].next_by_code("purchase.request")

    @api.model
    def _default_picking_type(self):
        type_obj = self.env["stock.picking.type"]
        company_id = self.env.context.get("company_id") or self.env.company.id
        types = type_obj.search(
            [("code", "=", "incoming"), ("warehouse_id.company_id", "=", company_id)]
        )
        if not types:
            types = type_obj.search(
                [("code", "=", "incoming"), ("warehouse_id", "=", False)]
            )
        return types[:1]

    @api.depends('state', 'purchase_approve_line')
    def _compute_is_editable(self):
        for rec in self:
            if rec.state in ("approved", "rejected", "done"):
                rec.is_editable = False
            if rec.state == "to_approve":
                if rec.user_turn != self.env.user:
                    rec.is_editable = False
                else:
                    rec.is_editable = True
            if rec.state == "draft":
                rec.is_editable = True

    name = fields.Char(
        string="Request Reference",
        required=True,
        default=lambda self: _("New"),
        tracking=True,
    )
    is_name_editable = fields.Boolean(
        default=lambda self: self.env.user.has_group("base.group_no_one"),
    )
    origin = fields.Char(string="Source Document")
    date_start = fields.Date(
        string="Creation Date",
        help="Date when the user initiated the request.",
        default=fields.Date.context_today,
        tracking=True,
    )
    requested_by = fields.Many2one(
        comodel_name="res.users",
        required=True,
        copy=False,
        tracking=True,
        default=_get_default_requested_by,
        index=True,
    )
    department_id = fields.Many2one('hr.department', 'Department', required=True, store=True,
                                    copy=False,
                                    index=True, )
    general_budget_id = fields.Many2one('account.budget.post', 'Budgetary Position')
    analytic_distribution = fields.Json(string='Analytic Distribution')
    assigned_to = fields.Many2one(
        comodel_name="res.users",
        string="Approver",
        tracking=True,
        domain=lambda self: [
            (
                "groups_id",
                "in",
                self.env.ref("purchase_request.group_purchase_request_manager").id,
            )
        ],
        index=True,
    )
    description = fields.Text()
    company_id = fields.Many2one(
        comodel_name="res.company",
        required=False,
        default=_company_get,
        tracking=True,
    )
    line_ids = fields.One2many(
        comodel_name="purchase.request.line",
        inverse_name="request_id",
        string="Products to Purchase",
        readonly=False,
        copy=True,
        tracking=True,
    )
    product_id = fields.Many2one(
        comodel_name="product.product",
        related="line_ids.product_id",
        string="Product",
        readonly=True,
    )
    state = fields.Selection(
        selection=_STATES,
        string="Status",
        index=True,
        tracking=True,
        required=True,
        copy=False,
        default="draft",
    )
    is_editable = fields.Boolean(compute="_compute_is_editable", readonly=True)
    to_approve_allowed = fields.Boolean(compute="_compute_to_approve_allowed")
    picking_type_id = fields.Many2one(
        comodel_name="stock.picking.type",
        string="Picking Type",
        required=True,
        default=_default_picking_type,
    )
    group_id = fields.Many2one(
        comodel_name="procurement.group",
        string="Procurement Group",
        copy=False,
        index=True,
    )
    line_count = fields.Integer(
        string="Purchase Request Line count",
        compute="_compute_line_count",
        readonly=True,
    )
    move_count = fields.Integer(
        string="Stock Move count", compute="_compute_move_count", readonly=True
    )
    purchase_count = fields.Integer(
        string="Purchases count", compute="_compute_purchase_count", readonly=True, store=True
    )
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    estimated_cost = fields.Monetary(
        compute="_compute_estimated_cost",
        string="Total Estimated Cost",
        store=True,
    )

    purchase_team_id = fields.Many2one(comodel_name="purchase.order.teams", string="Purchase Team", readonly=True,
                                       default=lambda x: x.env["purchase.request"].default_r_purchase_team_id())
    purchase_approve_line = fields.One2many(comodel_name="purchase.approve.route", inverse_name="purchase_request_id")
    dapartment_approval_line = fields.Many2one("purchase.approve.route", "Department Approver")
    approval_ribbon_display = fields.Char(compute="_compute_approval_ribbon_display")
    show_approve_button = fields.Boolean('Show approve button', default=False)
    user_turn = fields.Many2one('res.users', compute='compute_show_approve', store=True)
    show_reject = fields.Boolean(compute='compute_show_reject', string='Admin User')

    def compute_show_reject(self):
        """ Compute that the user is admin or not."""
        for rec in self:
            if self.env.ref('purchase_request.group_purchase_request_reject').id in rec.env.user.groups_id.ids:
                rec.show_reject = True
            else:
                if rec.state not in ('to_approve'):
                    rec.show_reject = False
                else:
                    rec.show_reject = True

    def get_current_user(self):
        for rec in self:
            rec.current_user = self.env.user.id

    @api.depends('purchase_approve_line.approval_turn')
    def compute_show_approve(self):
        for rec in self:
            if rec.purchase_approve_line:
                user_turn = self.env['purchase.approve.route'].search(
                    [('approval_turn', '=', True), ('purchase_request_id', '=', rec.id)], limit=1)
                if user_turn.team_member_id and user_turn.team_member_id.alternate_partner_id:
                    rec.user_turn = self.env['res.users'].search(
                        [('partner_id', '=', user_turn.team_member_id.alternate_partner_id.id)], limit=1)
                else:
                    rec.user_turn = self.env['res.users'].search([('partner_id', '=', user_turn.partner_id.id)],
                                                                 limit=1)
            else:
                rec.user_turn = False

    @api.onchange('requested_by')
    def _get_default_department(self):
        if self.requested_by:
            employee_id = self.env['hr.employee'].search([('user_id', '=', self.requested_by.id)], limit=1)
            if employee_id:
                self.department_id = employee_id.department_id

    @api.onchange('department_id')
    def get_approvers_line(self):
        if self.department_id:
            if self.dapartment_approval_line:
                manager = self.department_id.manager_id
                if not manager:
                    raise UserError(
                        _("Kindly specify manger for the selected department.")
                    )
                self.dapartment_approval_line.write({'partner_id': manager.user_partner_id.id})

    @api.onchange('department_id')
    def get_analytic_distribution(self):
        if self.department_id:
            analytic_distribution = self.department_id.analytic_distribution
            general_budget_id = self.department_id.general_budget_id
            if analytic_distribution:
                self.analytic_distribution = analytic_distribution
            if general_budget_id:
                self.general_budget_id = general_budget_id

    def default_r_purchase_team_id(self):
        return self.env['purchase.order.teams'].search([('type', '=', 'pr')], limit=1).id

    def _compute_approval_ribbon_display(self):
        def get_text(r):
            if r.state not in ['draft', 'done', 'rejected']:
                for line in r.purchase_approve_line:
                    if line.state == "draft":
                        return f"{line.role} Approval"
            return ""

        def shorten_str(string):
            if len(string) <= 24:
                return string
            else:
                return string[:21] + "..."

        for rec in self:

            budget_exceeded = False
            for line in rec.line_ids:
                budget_line = rec.get_budget_line(line)
                if budget_line and budget_line.planned_amount:
                    total = abs(budget_line.practical_amount - line.estimated_cost)
                    if total >= budget_line.planned_amount:
                        budget_exceeded = True

            if budget_exceeded and rec.state not in ['done', 'rejected']:
                rec.approval_ribbon_display = ""
            else:
                rec.approval_ribbon_display = shorten_str(get_text(rec))

    @api.depends("line_ids", "line_ids.estimated_cost")
    def _compute_estimated_cost(self):
        for rec in self:
            rec.estimated_cost = sum(rec.line_ids.mapped("estimated_cost"))

    @api.depends("line_ids.purchase_lines")
    def _compute_purchase_count(self):
        for rec in self:
            rec.purchase_count = len(rec.mapped("line_ids.purchase_lines.order_id"))

    def action_view_purchase_order(self):
        action = self.env["ir.actions.actions"]._for_xml_id("purchase.purchase_rfq")
        lines = self.mapped("line_ids.purchase_lines.order_id")
        if len(lines) > 1:
            action["domain"] = [("id", "in", lines.ids)]
        elif lines:
            action["views"] = [
                (self.env.ref("purchase.purchase_order_form").id, "form")
            ]
            action["res_id"] = lines.id
        return action

    @api.depends("line_ids")
    def _compute_move_count(self):
        for rec in self:
            rec.move_count = len(
                rec.mapped("line_ids.purchase_request_allocation_ids.stock_move_id")
            )

    def action_view_stock_picking(self):
        action = self.env["ir.actions.actions"]._for_xml_id(
            "stock.action_picking_tree_all"
        )
        # remove default filters
        action["context"] = {}
        lines = self.mapped(
            "line_ids.purchase_request_allocation_ids.stock_move_id.picking_id"
        )
        if len(lines) > 1:
            action["domain"] = [("id", "in", lines.ids)]
        elif lines:
            action["views"] = [(self.env.ref("stock.view_picking_form").id, "form")]
            action["res_id"] = lines.id
        return action

    @api.depends("line_ids")
    def _compute_line_count(self):
        for rec in self:
            rec.line_count = len(rec.mapped("line_ids"))

    def action_view_purchase_request_line(self):
        action = (
            self.env.ref("purchase_request.purchase_request_line_form_action")
            .sudo()
            .read()[0]
        )
        lines = self.mapped("line_ids")
        if len(lines) > 1:
            action["domain"] = [("id", "in", lines.ids)]
        elif lines:
            action["views"] = [
                (self.env.ref("purchase_request.purchase_request_line_form").id, "form")
            ]
            action["res_id"] = lines.ids[0]
        return action

    @api.depends("state", "line_ids.product_qty", "line_ids.cancelled")
    def _compute_to_approve_allowed(self):
        for rec in self:
            rec.to_approve_allowed = rec.state == "draft" and any(
                not line.cancelled and line.product_qty for line in rec.line_ids
            )

    def copy(self, default=None):
        default = dict(default or {})
        self.ensure_one()
        default.update({"state": "draft", "name": self._get_default_name()})
        return super().copy(default)

    @api.model
    def _get_partner_id(self, request):
        user_id = request.assigned_to or self.env.user
        return user_id.partner_id.id

    def _get_team_approver(self):
        for request in self:

            seq = 0

            # Skip if no department_id to avoid errors during install/demo
            if not request.department_id:
                continue
            
            manager = request.department_id.manager_id
            if not manager:
                raise UserError(
                    _("The selected department has no manager, Check with the system administrator")
                )
            if not manager.user_id:
                raise UserError(
                    _("The selected departments' manager is not linked with an Active User, Check with the system administrator")
                )
             
            if request.purchase_team_id:
                if request.currency_id == request.company_id.currency_id:
                    amount_total = request.estimated_cost
                else:
                    amount_total = request.estimated_cost * request.currency_id.rate
                approver_lines = request.purchase_team_id.team_member.filtered(
                    lambda
                        member: member.partner_id != request.department_id.manager_id.user_partner_id and member.min_amount <= amount_total and member.max_amount >= amount_total)
                manager_sequence = request.purchase_team_id.department_manager_seq
                if manager_sequence == 0:
                    manager_sequence = 1
                seq = 0
                for member_id in approver_lines:
                    seq += 1
                    if seq == manager_sequence:
                        self.add_department_manager_approver(request, seq)
                        seq += 1
                    self.env["purchase.approve.route"].create({
                        "purchase_request_id": request.id,
                        "approval_turn": True if seq == 1 else False,
                        "purchase_id": False,
                        "partner_id": member_id.partner_id.id,
                        "role": member_id.role,
                        "check_budget": member_id.check_budget,
                        "state": "draft",
                        "sequence": seq,
                        'team_member_id': member_id.id,
                    })
                    if seq == len(approver_lines) and manager_sequence > seq:
                        seq += 1
                        self.add_department_manager_approver(request, seq)
                if not request.purchase_team_id.team_member:
                    self.add_department_manager_approver(request, seq)
            else:
                self.add_department_manager_approver(request, seq)

    def button_draft(self):
        self.mapped("line_ids").do_uncancel()
        self.purchase_approve_line.write({'state': 'draft'})
        self._get_team_approver()
        return self.write({"state": "draft"})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self._get_default_name()
        requests = super().create(vals_list)
        for vals, request in zip(vals_list, requests, strict=True):
            if vals.get("assigned_to"):
                partner_id = self._get_partner_id(request)
                request.message_subscribe(partner_ids=[partner_id])
        try:
            requests._get_team_approver()
        except Exception as e:
            import logging
            _logger = logging.getLogger(__name__)
            _logger.warning("Failed to assign team approvers during creation: %s", str(e))
        return requests

    def add_department_manager_approver(self, request, manager_sequence=0):
        if request.department_id:
            manager = request.department_id.manager_id
            if not manager:
                raise UserError(
                    _("The selected department has no manager, Check with the system administrator")
                )
            if not manager.user_id:
                raise UserError(
                    _("The selected departments' manager is not linked with an Active User, Check with the system administrator")
                )
            if manager:
                request.dapartment_approval_line = self.env["purchase.approve.route"].create(
                    {"purchase_request_id": request.id,
                     "purchase_id": False,
                     "partner_id": manager.user_partner_id.id,
                     "role": "Department Manager",
                     "approval_turn": True if manager_sequence in [0, 1] else False,
                     "state": "draft",
                     "sequence": manager_sequence or 0})

    def write(self, vals):
        res = super().write(vals)
        for request in self:
            if vals.get("assigned_to"):
                partner_id = self._get_partner_id(request)
                request.message_subscribe(partner_ids=[partner_id])

        return res

    def _can_be_deleted(self):
        self.ensure_one()
        return self.state == "draft"

    def unlink(self):
        for request in self:
            if not request._can_be_deleted():
                raise UserError(
                    _("You cannot delete a purchase request which is not draft.")
                )
        return super().unlink()

    def button_to_approve(self):
        self.to_approve_allowed_check()
        self.notify_next_approver()
        return self.write({"state": "to_approve"})

    def button_approved(self):
        flag = True
        if self.purchase_approve_line:
            flag2 = True
            flag3 = False
            for approver in self.purchase_approve_line:
                if approver.approval_turn == True:
                    flag3 = True
                    approver.approval_turn = False
                elif approver.approval_turn == False and flag3 == True:
                    approver.approval_turn = True
                    flag3 = False
                    break
            # if self.purchase_approve_line.filtered(lambda l: l.partner_id.id == self.env.user.partner_id.id):
            #   for line_id in self.purchase_approve_line.filtered(lambda l: l.partner_id.id == self.env.user.partner_id.id):

            for line_id in self.purchase_approve_line:
                if flag2:
                    if line_id.state == 'draft':
                        flag2 = False
                        can_approve = [line_id.partner_id.id]

                        if line_id.team_member_id and line_id.team_member_id.alternate_partner_id:
                            can_approve.append(line_id.team_member_id.alternate_partner_id.id)
                        if self.env.user.partner_id.id in can_approve:
                            if line_id.check_budget:
                                for line in self.line_ids:
                                    if not line.analytic_distribution and not line.general_budget_id:
                                        flag = False
                                    if line.budget_state in ('no', 'above') or not line.budget_state:
                                        flag = False

                            if flag:
                                line_id.write({"state": "done"})
                                if line_id.team_member_id and line_id.team_member_id.alternate_partner_id:
                                    self.message_post(
                                        body=f'{line_id.team_member_id.alternate_partner_id.name} approved the approval on behalf of  {line_id.partner_id.name}')
                                self.mark_prev_approve_activity()
                                self.notify_next_approver()
                                self.update_approve_state()

                            if not flag:
                                raise UserError(_("Please check the budget Status for the Items"))
                        else:
                            raise UserError(_("You don't have access for approving %s Order") % self.name)
                        self.get_previous_approval(line_id)

        if all(map(lambda x: x == 'done', self.purchase_approve_line.mapped('state'))):
            self.write({"state": "approved"})
            self.action_budget_reserve()

    def get_previous_approval(self, line_id, ):
        line_ids = self.purchase_approve_line.filtered(lambda o: o.is_notify==True)
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')


        for rec in line_ids:
            record_url = f"{base_url}/web#id={self.id}&model={self._name}&view_type=form"
            state_label = dict(self._fields['state'].selection).get(self.state, self.state) if self.state!='approved' else 'Full Approved'
            mail = self.env['mail.mail'].sudo().create({
                'subject': f'Purchase Request {self.name} - Approval status',
                'email_from': self.env.user.login,
                'recipient_ids': [(4, rec.partner_id.id)],  # partner_ids
                'body_html': f"""
                           <div>
                               <p>Dear {rec.partner_id.name},</p>
                               <p>Please review Purchase Request: <strong>{self.name}</strong></p>
                               <p>Approver: : <strong>{self.env.user.name}</strong> PR Number:  <strong>{self.name}</strong> </p>
                               <p>Please review </p>
                               <p>Status: <strong>{state_label}</strong></p>
                               
                    <!-- URL Button -->
                    <a href="{record_url}"
                       style="
                           display: inline-block;
                           padding: 10px 20px;
                           background-color: #875A7B;
                           color: #ffffff;
                           text-decoration: none;
                           border-radius: 5px;
                           font-weight: bold;
                           margin-top: 15px;
                       ">
                        View Purchase Request
                    </a>

                    <br/><br/>
                           </div>
                       """,
                'auto_delete': True,
            })
            mail.sudo().send()

        # return self.write({"state": "approved"})

    def update_approve_state(self):
        self.ensure_one()
        if all(l.state == "done" for l in self.purchase_approve_line):
            self.write({'state': 'approved'})
        if any(l.state == "cancel" for l in self.purchase_approve_line):
            self.write({'state': 'rejected'})

    def button_rejected(self):
        self.mapped("line_ids").do_cancel()
        if self.purchase_approve_line:
            self.purchase_approve_line.unlink()
        return self.write({"state": "rejected"})

    def button_done(self):
        if self.purchase_count == 0:
            raise UserError(_("You can't Mark The Request As Done Before Create RFQ"))
        return self.write({"state": "done"})

    def check_auto_reject(self):
        """When all lines are cancelled the purchase request should be
        auto-rejected."""
        for pr in self:
            if not pr.line_ids.filtered(lambda line: line.cancelled is False):
                pr.write({"state": "rejected"})

    def to_approve_allowed_check(self):
        for rec in self:
            if not rec.to_approve_allowed:
                raise UserError(
                    _(
                        "You can't request an approval for a purchase request "
                        "which is empty. (%s)"
                    )
                    % rec.name
                )

    def get_budget_line(self, line):
        self.ensure_one()
        active_budget_line = False
        flag = False
        for line in self.line_ids:
            if line.analytic_distribution:
                flag = True
        if flag:
            analytic_account_ids = [int(x) for x in line.analytic_distribution.keys()]
            for budget_line in self.env['crossovered.budget.lines'].sudo().search([
                ('crossovered_budget_state', '=', ['validate', 'done']),
                ('date_from', '<=', self.date_start),
                ('date_to', '>=', self.date_start),
            ]):

                if budget_line.analytic_account_id and budget_line.analytic_account_id.id in analytic_account_ids:
                    active_budget_line = budget_line
                # elif budget_line.general_budget_id and self.account_id.id in budget_line.general_budget_id.account_ids.ids:
                #     active_budget_line = budget_line
        return active_budget_line

    #   @api.constrains("line_ids", "estimated_cost")
    #  def check_budget_check(self):
    #     print ("##########----------------------############")
    #    for request in self:
    #       need_approve = False
    #      for line in request.line_ids:
    #         budget_line = request.get_budget_line(line)
    #        if budget_line and budget_line.planned_amount:
    #           total = abs(budget_line.practical_amount - line.estimated_cost)
    #          if total >= budget_line.planned_amount:
    #             need_approve = True

    # if need_approve and self.env['ir.config_parameter'].sudo().get_param('purchase.enable_pr_restrict_budget'):
    #   raise UserError("Your purchase request exceeded the budget.")

    def notify_next_approver(self):
        self.ensure_one()

        for line in self.purchase_approve_line:
            if line.state == "draft" and line.partner_id.user_ids:
                if line.team_member_id and line.team_member_id.alternate_partner_id:
                    user_id = self.env['res.users'].search(
                        [('partner_id', '=', line.team_member_id.alternate_partner_id.id)], limit=1)
                else:
                    user_id = self.env['res.users'].search([('partner_id', '=', line.partner_id.id)], limit=1)
                self.sudo().activity_schedule('mail.mail_activity_data_todo', user_id=user_id.id,
                                              note=APPROVE_ACTIVITY_TEXT)
                break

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
