{
    'name': 'Masa - Approval Bill Link',
    'version': '17.0.1.0.0',
    'category': 'Purchases',
    'summary': 'Smart button on Vendor Bill linking back to its source Approval Request',
    'author': 'Masa',
    'depends': ['account', 'approvals_vendor_bill_creation'],
    'data': [
        'views/account_move_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
