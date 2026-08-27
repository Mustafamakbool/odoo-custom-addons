# Copyright <2024> Palmate Technologies>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)

from odoo import _, api, models, fields


class AccountAccount(models.Model):
    _inherit = "account.account"

    segment_code = fields.Char(string='Segment Code', copy=False,   help='Full account code as per Tawuniya segments')
