{
    'name': 'Purchase Dynamic Approve',
    'version': '17.0',
    'category': 'Inventory/Purchase',
    'summary': 'Dynamic, Customizable and Flexible Approval Process for Purchase Orders',
    'author': 'INKERP',
    'website': 'https://www.inkerp.com/',
    'depends': [ 'purchase', 'account'],
    
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'wizards/alternate_approver.xml',
        'views/purchase_order_teams_views.xml',
        'views/purchase_order_view.xml',
    ],
    
    'images': ['static/description/banner.png'],
    'license': "OPL-1",
    'installable': True,
    'application': True,
    'auto_install': False,
}
