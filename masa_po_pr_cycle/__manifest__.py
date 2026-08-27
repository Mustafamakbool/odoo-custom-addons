{
    'name': 'Masa PO PR cycle',
    'version': '17.0.1.0.0',
    'category': 'Purchase',
    'author': 'MASA - Makbool',
    'website': 'https://mustafa-makbool-portfolio.odoo.com/',
    'summary': 'Auto-apply analytic distribution based on PO buyer department in Purchase order lines',
    'depends': ['analytic', 'account', 'purchase', 'hr','purchase_ext'],
    'data': [
        'views/purchase_order_line.xml',
    ],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
