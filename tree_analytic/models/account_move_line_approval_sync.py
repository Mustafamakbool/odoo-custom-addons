from odoo import models


class AccountMoveLine(models.Model):
    """Re-trigger analytic distribution matching for vendor bill lines
    created by the Approvals -> Vendor Bill flow.

    Context of the issue:
    The approval module builds account.move.line vals with an explicit
    'analytic_distribution' key copied from the approval product line
    (which itself was copied from the purchase order line at the time
    the approval was created). When a field value is passed explicitly
    in create() vals, Odoo treats it as manually set and does not run
    the @api.depends compute for it, even though 'department_id' and
    'account_id' are already correct on the new line. As a result the
    distribution model matching in _compute_analytic_distribution never
    runs for these lines.

    This file does not change create() behavior or remove any value
    from the vals. It only re-invokes the existing compute method after
    the lines already exist, so the standard matching logic (and its
    existing fallback to keep the current value when no model matches)
    decides the final value exactly as it does for the normal PO ->
    Create Bill flow.
    """
    _inherit = 'account.move.line'

    def _needs_approval_distribution_sync(self):
        self.ensure_one()
        return (
            self.display_type == 'product'
            and self.purchase_line_id
            and self.move_id.is_invoice(include_receipts=True)
        )

    def create(self, vals_list):
        lines = super().create(vals_list)
        lines_to_sync = lines.filtered(
            lambda l: l._needs_approval_distribution_sync()
        )
        if lines_to_sync:
            lines_to_sync._compute_analytic_distribution()
        return lines
