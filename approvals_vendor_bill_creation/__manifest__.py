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
    'name': 'Approvals - Vendor Bills Creation',
    'summary': """""",
    'description': """""",
    'category': 'Purchases',
    'version': '17.0',
    'author': 'Palmate',
    'website': "",
    'license': 'AGPL-3',
    'depends': ['base',
                'approvals',
                'purchase',
                'purchase_request',
                'approvals_products_amount',
                'account',
                # 'partner_name_ar'
                ],

    'data': [
        'security/ir.model.access.csv',
        # 'security/security_views.xml',
        # 'security/group.xml',
        'data/approval_category_data.xml',
        'views/approval_category_views.xml',
        'views/approval_request_view.xml',
        'views/approval_product_line_view.xml',
        # 'views/res_partner.xml',
        # 'views/ir_sequence_data.xml'
    ],

    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': False,
}
