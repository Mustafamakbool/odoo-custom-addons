{
    'name': 'Masa - Bill Reconciliation Notification',
    'version': '17.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Notify approval requesters and approvers when a vendor bill becomes Paid',
    'author': 'Masa',
    'depends': ['account', 'approvals_vendor_bill_creation'],
    'data': [
        'data/mail_template_data.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
