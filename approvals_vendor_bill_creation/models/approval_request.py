from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo import Command
from odoo.addons.account.models.account_move import PAYMENT_STATE_SELECTION

try:
    from sale_purchase_inter_company_rules.models.purchase_order import purchase_order
except:
    pass


class ApprovalRequest(models.Model):
    _inherit = 'approval.request'

    _sql_constraints = [
        ('unique_reference', 'UNIQUE(reference)', 'Reference should be unique!.'),
    ]


    # has_vendor_bill_creation = fields.Selection(related="category_id.has_vendor_bill_creation")
    # vendor_bill_line_ids = fields.One2many('approval.request.vendor.bill.line', 'request_id')
    vendor_bill_id = fields.Many2one('account.move', string='Vendor Bill')
    purchase_request_id = fields.Many2one('purchase.request', string='Purchase Request') #domain="['|', ('department_id.manager_id.user_id','=',uid), ('requested_by','=',uid)]"
    purchase_request_department_id = fields.Many2one('hr.department', string='Purchase Request Department', related='purchase_request_id.department_id', store=True)
    request_purchase_order_ids = fields.Many2many('purchase.order', compute='_compute_request_purchase_order')
    purchase_order_id = fields.Many2one('purchase.order', string='Purchase Order',
                domain="[('id', '=', request_purchase_order_ids)]")
    vendor_id = fields.Many2one(
        related='purchase_order_id.partner_id',
        string="Supplier",
        store=True,
    )
    currency_id = fields.Many2one(
        related='purchase_order_id.currency_id',
        string="Currency",
        store=True,
    )
    vendor_bill_line_total = fields.Monetary(compute='_compute_vendor_bill_line_total',
                                             currency_field='currency_id', store=True)
    payment_state = fields.Selection(selection=PAYMENT_STATE_SELECTION, string="Payment Status",
                                     related='vendor_bill_id.payment_state')

    @api.depends('product_line_ids', 'product_line_ids.amount_with_tax')
    def _compute_vendor_bill_line_total(self):
        for rec in self:
            # if rec.approval_type == 'vendor_bill':
            total = 0
            for line in rec.product_line_ids:
                total += line.amount_with_tax
                #     tax = line.purchase_tax_ids.compute_all(
                #         line.amount,
                #         currency=self.env.company.currency_id,
                #         quantity=line.quantity,
                #
                #     )
                #     total += (line.quantity * line.amount) + sum([t['amount'] for t in tax['taxes']])

            rec.vendor_bill_line_total = total
            rec.amount = total
            # else:
            #     rec.vendor_bill_line_total = 0

    @api.depends('purchase_request_id')
    def _compute_request_purchase_order(self):
        for rec in self:
            if rec.purchase_request_id:
                purchase_order_ids = rec.purchase_request_id.mapped("line_ids.purchase_lines.order_id")
                rec.request_purchase_order_ids = purchase_order_ids.ids
            else:
                purchase_order_ids = self.env['purchase.order'].filtered(lambda x:x.invoice_status != "invoiced" and x.state in ('purchase', 'done'))
                self_po = self.env['purchase.order'].search([('user_id', '=', self.env.uid), ('invoice_status','!=','invoiced'),
                            ('state','in',('purchase', 'done'))])
                purchase_order_ids |= self_po

                if self.user_has_groups('purchase.group_purchase_manager'):
                    other_po = self.env['purchase.order'].search([('invoice_status', '!=', 'invoiced'),
                         ('state', 'in', ('purchase', 'done'))])
                    purchase_order_ids |= other_po

                user_company_id = self.env.context['allowed_company_ids'] and self.env.context['allowed_company_ids'][0]
                if user_company_id:
                    purchase_order_ids = purchase_order_ids.filtered(lambda x: x.company_id.id == user_company_id)
                rec.request_purchase_order_ids = purchase_order_ids.ids

    @api.onchange('purchase_order_id')
    def onchange_purchase_order(self):
        if self.purchase_order_id:
            self.product_line_ids = [(5, 0, 0)]
            new_lines = []
            for po_line in self.purchase_order_id.order_line:
                qty_invoiced = po_line.qty_invoiced
                qty_to_bill = po_line.product_qty - qty_invoiced
                if qty_to_bill > 0:
                    new_lines.append((0, 0, {
                        'product_id': po_line.product_id.id,
                        'description': po_line.name,
                        'amount': po_line.price_unit,
                        'quantity': qty_to_bill,
                        'purchase_tax_ids': po_line.taxes_id.ids,
                        'purchase_line_id': po_line.id,
                        'analytic_distribution': po_line.analytic_distribution,
                    }))
            self.product_line_ids = new_lines

    def check_bill_reference(self):
        if not self.reference:
            return

        if self.env['account.move'].search([('move_type', '=', 'in_invoice'), ('ref', '=', self.reference) ]):
            raise UserError(f"A bill has already been created with the reference {self.reference}.")

    def action_create_vendor_bill(self):
        self.ensure_one()
        self.check_bill_reference()

        lines = []
        for line in self.product_line_ids:
            move_line_vals = {
                    'product_id': line.product_id.id,
                    'name': line.description,
                    'price_unit': line.amount,
                    'quantity': line.quantity,
                    'purchase_line_id': line.purchase_line_id and line.purchase_line_id.id or False,
                    'analytic_distribution': line.analytic_distribution,
                    'tax_ids': line.purchase_tax_ids,
            }
            if line.purchase_line_id:
                if line.purchase_line_id.analitic_line:
                    move_line_vals['analitic_line'] = line.purchase_line_id.analitic_line.id
                    move_line_vals['estimated_cost'] = line.purchase_line_id.estimated_cost
            lines.append(Command.create(move_line_vals),)
        move_vals = {
            'move_type': 'in_invoice',
            'partner_id': self.partner_id.id,
            'date': fields.Date.today(),
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': lines,
            'name': '/',
            'ref': self.reference,
        }
        if self.purchase_order_id:
            move_vals['purchase_id'] = self.purchase_order_id.id
            move_vals['partner_id'] = self.partner_id.id or self.purchase_order_id.partner_id.id

            journal = self.env['account.journal'].sudo().search(
                [('type', '=', 'purchase'), ('company_id', '=', self.purchase_order_id.company_id.id)], limit=1)
            if journal:
                move_vals['journal_id'] = journal.id

        move_id = self.env['account.move'].create([move_vals])
        attachments = self.env['ir.attachment'].sudo().search(
            [('res_model', '=', 'approval.request'), ('res_id', '=', self.id)])
        for attachment in attachments:
            attachment.copy({
                'res_model': 'account.move',
                'res_id': move_id.id,
            })
        self.write({'vendor_bill_id': move_id.id})

    def _create_or_update_approver(self, user_id, users_to_approver, approver_id_vals, required, sequence):
        if user_id in users_to_approver:
            # Update existing approver
            approver = users_to_approver[user_id]
            self._update_approver_vals(approver_id_vals, approver, required, sequence)
        else:
            # Create new approver
            approver_id_vals.append((0, 0, {
                'user_id': user_id,
                'required': required,
                'sequence': sequence,
            }))

    def _update_approver_vals(self, approver_id_vals, approver, required, sequence):
        approver_id_vals.append((1, approver.id, {
            'required': required,
            'sequence': sequence,
        }))

    # to add requester's manager insteade of line manager
    @api.depends('category_id', 'request_owner_id')
    def _compute_approver_ids(self):
        if self.approval_type != 'vendor_bill':
            return super()._compute_approver_ids()

        for request in self:
            users_to_approver = {}
            for approver in request.approver_ids:
                users_to_approver[approver.user_id.id] = approver

            users_to_category_approver = {}
            for approver in request.category_id.approver_ids:
                users_to_category_approver[approver.user_id.id] = approver

            approver_id_vals = []

            if request.category_id.manager_approval:
                employee = self.env['hr.employee'].search([('user_id', '=', request.request_owner_id.id)], limit=1)
                ## To add requester's manager insteade of line manager
                if employee and employee.department_id and employee.department_id.manager_id:
                    manager_required = request.category_id.manager_approval == 'required'
                    manager_employee = employee.department_id.manager_id
                    manager_user_id = manager_employee.user_id and manager_employee.user_id.id or False
                    self._create_or_update_approver(manager_user_id, users_to_approver, approver_id_vals, manager_required, 9)
                    if manager_user_id in users_to_category_approver.keys():
                        users_to_category_approver.pop(manager_user_id)

                # if employee.parent_id.user_id:
                #     manager_user_id = employee.parent_id.user_id.id
                #     manager_required = request.category_id.manager_approval == 'required'
                #     # We set the manager sequence to be lower than all others (9) so they are the first to approve.
                #     self._create_or_update_approver(manager_user_id, users_to_approver, approver_id_vals, manager_required, 9)
                #     if manager_user_id in users_to_category_approver.keys():
                #         users_to_category_approver.pop(manager_user_id)

            for user_id in users_to_category_approver:
                self._create_or_update_approver(user_id, users_to_approver, approver_id_vals,
                                                users_to_category_approver[user_id].required,
                                                users_to_category_approver[user_id].sequence)

            for current_approver in users_to_approver.values():
                # Reset sequence and required for the remaining approvers that are no (longer) part of the category approvers or managers.
                # Set the sequence of these manually added approvers to 1000, so that they always appear after the category approvers.
                self._update_approver_vals(approver_id_vals, current_approver, False, 1000)

            request.update({'approver_ids': approver_id_vals})

    def _notify_vendor_bill_group(self):
        group = self.env.ref('approvals_vendor_bill_creation.group_vendor_bill_notify', raise_if_not_found=False)
        if not group:
            return
        users = group.users - self.env.user
        if not users:
            return
        note = _("A vendor bill approval request has been submitted by %s.") % self.env.user.display_name
        for user in users:
            self.activity_schedule('mail.mail_activity_data_todo', user_id=user.id, note=note)

    def action_confirm(self):
        if self.approval_type == "vendor_bill"  and self.attachment_number < 1:
            raise UserError('Please ensure that the invoice is attached.')
        # make sure that the manager is present in the list if he is required
        self.ensure_one()
        if self.category_id.manager_approval == 'required':
            employee = self.env['hr.employee'].search([('user_id', '=', self.request_owner_id.id)], limit=1)
            if not employee.parent_id:
                raise UserError(_('This request needs to be approved by your manager. There is no manager linked to your employee profile.'))
            if not employee.parent_id.user_id:
                raise UserError(_('This request needs to be approved by your manager. There is no user linked to your manager.'))
            # if not self.approver_ids.filtered(lambda a: a.user_id.id == employee.parent_id.user_id.id):
            #     raise UserError(_('This request needs to be approved by your manager. Your manager is not in the approvers list.'))
            if employee and employee.department_id and employee.department_id.manager_id:
                manager_required = self.category_id.manager_approval == 'required'
                manager_employee = employee.department_id.manager_id
                manager_user_id = manager_employee.user_id and manager_employee.user_id.id or False
                if manager_user_id:
                    if not self.approver_ids.filtered(lambda a: a.user_id.id == manager_user_id):
                        raise UserError(_('This request needs to be approved by your manager. Your manager is not in the approvers list.'))

        if len(self.approver_ids) < self.approval_minimum:
            raise UserError(_("You have to add at least %s approvers to confirm your request.", self.approval_minimum))
        if self.requirer_document == 'required' and not self.attachment_number:
            raise UserError(_("You have to attach at least one document."))

        approvers = self.approver_ids
        if self.approver_sequence:
            approvers = approvers.filtered(lambda a: a.status in ['new', 'pending', 'waiting'])

            approvers[1:].sudo().write({'status': 'waiting'})
            approvers = approvers[0] if approvers and approvers[0].status != 'pending' else self.env['approval.approver']
        else:
            approvers = approvers.filtered(lambda a: a.status == 'new')

        approvers._create_activity()
        approvers.sudo().write({'status': 'pending'})
        self.sudo().write({'date_confirmed': fields.Datetime.now()})
        if self.approval_type == 'vendor_bill':
            self._notify_vendor_bill_group()