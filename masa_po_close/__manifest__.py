# -*- coding: utf-8 -*-
{
    'name': 'Masa - Purchase Order Manual Close',
    'version': '17.0.1.0.0',
    'category': 'Purchases',
    'summary': 'Manually close the remaining unbilled balance of a Purchase Order',
    'description': """
Adds a "Close PO" action, restricted to a dedicated security group, that lets an
authorized user close the remaining unbilled amount of a Purchase Order that will
never be fully invoiced.

Closing an order:
- Reverses the accrual entry for the remaining unbilled amount, line by line,
  using the exact same accounting logic as the existing accrual/reversal flow.
- Stores the closed amount on a new `closed_amount` field.
- Makes the order behave exactly as if it were fully invoiced (same Remaining
  Amount, Closure Status and Billing Status behavior), without altering the
  normal cycle for any order that has not been manually closed.
""",
    'author': 'Masa',
    'depends': [
        'purchase',
        'purchase_ext',
        'approvals_vendor_bill_creation',
        'palm_purchase_accrual_entry_17',
    ],
    'data': [
        'security/po_close_security.xml',
        'views/purchase_order_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
