# -*- coding: utf-8 -*-
###################################################################################
#
#    This program is free software: you can modify
#    it under the terms of the GNU Affero General Public License (AGPL) as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
###################################################################################
{
    'name': 'Approvals - Vendor Creation',
    'summary': """""",
    'description': """""",
    'category': 'Purchases',
    'version': '17.0',
    'author': 'Palmate',
    'website': "",
    'license': 'AGPL-3',

    'depends': ['base', 'approvals', 'purchase','partner_name_ar','masa_vendor_block'],

    'data': [
        'data/approval_category_data.xml',
        'data/groups.xml',
        'data/templates.xml',
        'data/email_template.xml',
        'data/cron_job.xml',
        'security/group.xml',
        'security/ir.model.access.csv',
        'views/approval_category_views.xml',
        'views/approval_request_view.xml',
        'views/res_partner.xml',
        'views/ir_sequence_data.xml'
    ],

    'images': ['static/description/banner.png'],


    'installable': True,
    'auto_install': False,
    'application': False,
}
