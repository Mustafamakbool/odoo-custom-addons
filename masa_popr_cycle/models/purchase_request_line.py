from odoo import models, fields, api
from odoo.tools import frozendict


class PurchaseRequestLine(models.Model):
    _inherit = 'purchase.request.line'
 
    department_id = fields.Many2one(
        comodel_name='hr.department',
        string='Department',
        compute='_compute_department_id',
        store=True,
        readonly=False,
    )

    @api.depends('request_id','request_id.department_id')
    def _compute_department_id(self):
        for line in self:
            line.department_id = line.request_id.department_id



    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Expense Account',
        compute='_compute_expense_account',
        store=True,
        readonly=False,
    )
    
    
    @api.depends('product_id',)
    def _compute_expense_account(self):
        for line in self:
            line.account_id = line.product_id.property_account_expense_id

    # ------------------------------------------------------------------
    # Analytic distribution
    # ------------------------------------------------------------------
    # purchase_request declares analytic_distribution as a plain Json field
    # with no compute, which is why the standard Odoo distribution models
    # (even a plain product-based one) never prefill anything on a request
    # line, while they do work on a purchase order line. We redefine the
    # field as a stored, editable compute and run the same matching the
    # vendor bill lines use in tree_analytic, so account + department are
    # part of the criteria here too.
    analytic_distribution = fields.Json(
        string='Analytic Distribution',
        compute='_compute_analytic_distribution',
        store=True,
        copy=True,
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

    def _get_analytic_distribution_arguments(self):
        """Criteria handed to the distribution model matcher.

        Every field the model can score on must be present, otherwise a
        model that has that field set raises NonMatchingDistribution and is
        dropped -- that is exactly why a department-based model can never
        match on a standard purchase order line.
        """
        self.ensure_one()
        return frozendict({
            "product_id": self.product_id.id,
            "product_categ_id": self.product_id.categ_id.id,
            "partner_id": self.supplier_id.id,
            "partner_category_id": self.supplier_id.category_id.ids,
            "account_prefix": self.account_id.code,
            "company_id": self.company_id.id,
            "department_id": self.department_id.id,
        })

    @api.depends(
        'product_id',
        'account_id',
        'department_id',
        'supplier_id',
        'company_id',
    )
    def _compute_analytic_distribution(self):
        if self._is_install_or_upgrade_context():
            return

        cache = {}
        distribution_model = self.env['account.analytic.distribution.model']

        for line in self:
            if not line.product_id:
                # keep whatever the user typed manually
                line.analytic_distribution = line.analytic_distribution
                continue

            arguments = line._get_analytic_distribution_arguments()
            if arguments not in cache:
                cache[arguments] = distribution_model._get_distribution(arguments)

            # fall back to the current value when no model matches, same as core
            line.analytic_distribution = cache[arguments] or line.analytic_distribution
