{
    'name': 'PO PR Cycle',
    'version': '17.0.1.0.0',
    'category': 'Accounting',
    'author': 'MASA - Makbool',
    'website': 'https://mustafa-makbool-portfolio.odoo.com/',
    'summary': 'PO and PR cycle',
    'depends': ['purchase_request', 'hr', 'account', 'tree_analytic'],
    'data': [
        'views/purchase_request_line.xml',
    ],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
