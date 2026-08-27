from odoo import models, fields, api


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'
 
 # Department 
    department_id = fields.Many2one(
        comodel_name='hr.department',
        string='Department',
        compute='_compute_department_id',
        store=True,
        readonly=False,
    )
    
    
    def _is_install_or_upgrade_context(self):
        """Return True while Odoo is loading a module for install or upgrade."""
        ctx = self.env.context
        return bool(
            ctx.get('install_mode')
            or ctx.get('module')
            or ctx.get('upgrade_mode')
            or ctx.get('from_module_update')
            or ctx.get('module_name')
        )


    @api.depends('order_id.buyer_id')
    def _compute_department_id(self):
        if self._is_install_or_upgrade_context():
            return

        for line in self:
            buyer = line.order_id.buyer_id
            if not buyer:
                line.department_id = False
                continue

            employee = self.env['hr.employee'].search(
                [('user_id', '=', buyer.id)],
                limit=1
            )
            line.department_id = employee.department_id 
            

# Account
    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Account',
        compute='_compute_account_id',
        store=True,
        readonly=False,
    )
        
    @api.depends('product_id.property_account_expense_id')
    def _compute_account_id(self):
        if self._is_install_or_upgrade_context():
            return

        for line in self:
            account = line.product_id.property_account_expense_id
            if not account:
                line.account_id = False
                continue

            line.account_id = account    
