{
    'name': 'General Ledger - PO Number Column',
    'version': '17.0.1.0.0',
    'summary': 'Adds Purchase Order number column to the General Ledger report',
    "category": "Accounting",
    "website": "https://masa.sa/",
    "license": "AGPL-3",
    "application": False,
    "installable": True,
    'depends': [
        'account_reports',
        'purchase',
    ],
    'data': [
        'data/general_ledger_po_column.xml',
    ],
    'auto_install': False,

}
