{
    'name': 'Masa Vendor Creation Notification',
    'version': '17.0.1.0.0',
    'category': 'Purchases',
    'summary': 'Notify GRC and Data teams when a new vendor is created',
    'description': """
Vendor Creation Notification
=============================
Automatically emails the GRC and Data teams as soon as a partner becomes
a vendor in the system, regardless of how it was created:

* Through an Approval Request flow
* Created on the fly (e.g. quick-created from a Purchase Order)

The notification email includes a direct link to open the vendor record.
""",
    'author': 'Tree Insurance',
    'depends': ['base', 'mail', 'contacts'],
    'data': [
        'security/vendor_notification_groups.xml',
        'data/mail_template_data.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
