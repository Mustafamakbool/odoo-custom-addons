{
    'name': 'Masa Batch Payment Dates',
    'version': '17.0.1.2.0',
    'category': 'Accounting',
    'summary': 'Adds Bulk Transfer Date and Bulk Received Date to batch payments and their related payments.',
    'depends': ['account_batch_payment', 'palm_democrance_account_17'],
    'data': [
        'views/account_batch_payment_views.xml',
        'views/account_payment_views.xml',
        'views/account_move_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
