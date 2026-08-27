from odoo import models, fields, api
from odoo.tools import frozendict
 
 
class AccountAnalyticDistributionModel(models.Model):
    _inherit = 'account.analytic.distribution.model'
 
    department_id = fields.Many2one(
        comodel_name='hr.department',
        string='Department',
        ondelete='set null',
        help='Apply this distribution when the bill line department matches.',
    )
 
 
class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'
 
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

    @api.depends('purchase_line_id.order_id.buyer_id')
    def _compute_department_id(self):
        if self._is_install_or_upgrade_context():
            return

        for line in self:
            buyer = line.purchase_line_id.order_id.buyer_id
            if not buyer:
                line.department_id = False
                continue

            employee = self.env['hr.employee'].search(
                [('user_id', '=', buyer.id)],
                limit=1
            )
            line.department_id = employee.department_id 
 
    @api.depends(
        'matched_debit_ids',
        'matched_credit_ids',
        'matching_number',
        'account_id',
        'partner_id',
        'product_id',
        'department_id',
    )
    def _compute_analytic_distribution(self):
        # Skip this compute while the module is being installed or upgraded.
        # During module loading, Odoo can recompute existing records before
        # the new fields and related models are fully ready.
        if self._is_install_or_upgrade_context():
            return

        # ==========================================================
        # Part 1: Your analytic distribution model logic
        # ==========================================================
        cache = {}

        for line in self:
            if line.display_type == 'product' or not line.move_id.is_invoice(include_receipts=True):
                arguments = frozendict({
                    "product_id": line.product_id.id,
                    "product_categ_id": line.product_id.categ_id.id,
                    "partner_id": line.partner_id.id,
                    "partner_category_id": line.partner_id.category_id.ids,
                    "account_prefix": line.account_id.code,
                    "company_id": line.company_id.id,
                    "department_id": line.department_id.id,
                })

                if arguments not in cache:
                    cache[arguments] = (
                        self.env['account.analytic.distribution.model']
                        ._get_distribution(arguments)
                    )

                if cache[arguments]:
                    line.analytic_distribution = cache[arguments]

        # ==========================================================
        # Part 2: Existing reconciliation logic
        # (copy exactly from the old module)
        # ==========================================================

        lines = self._all_reconciled_lines().filtered(
            lambda l: l.matched_debit_ids or l.matched_credit_ids
        )

        reconcile_lines = self.env['account.move.line']
        account_moves = self.env['account.move']

        for move in lines.mapped('move_id'):
            for line in move.line_ids:
                if line.matched_debit_ids:
                    reconcile_lines |= line.matched_debit_ids.mapped('credit_move_id')
                    reconcile_lines |= line.matched_debit_ids.mapped('debit_move_id')

                if line.matched_credit_ids:
                    reconcile_lines |= line.matched_credit_ids.mapped('credit_move_id')
                    reconcile_lines |= line.matched_credit_ids.mapped('debit_move_id')

                lines_with_ad = reconcile_lines.filtered(
                    lambda x: x.analytic_distribution
                )

                lines_without_ad = reconcile_lines.filtered(
                    lambda x: not x.analytic_distribution
                )

                if lines_with_ad and lines_without_ad:
                    lines_without_ad.analytic_distribution = (
                        lines_with_ad[0].analytic_distribution
                    )
                    lines_without_ad._inverse_analytic_distribution()

        account_moves |= reconcile_lines.mapped('move_id')
        account_moves |= lines.mapped('move_id')
        account_moves |= self.mapped('move_id')

        account_moves.update_analytic_account_in_counterpart_line()
