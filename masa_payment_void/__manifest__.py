{
    'name': 'Masa - Payment Void',
    'version': '17.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Void/Reverse posted payments with unreconciliation',
    'author': 'Masa',
    'depends': ['account', 'masa_account_payment_internal'],
    'data': [
        'security/payment_void_security.xml',
        'security/ir.model.access.csv',
        'views/account_payment_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
