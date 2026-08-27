from odoo import fields, models, api,_
from datetime import datetime,date
from odoo.exceptions import ValidationError, UserError

class AccountMove(models.Model):
    _inherit = "account.move"

    def action_post(self):
        today = date.today()
        for line in self:
            if line.partner_id.x_license_expired_date:
                if line.partner_id.x_license_expired_date< today:
                    raise ValidationError(_("%s have been license expired at %s" % (line.partner_id.name,line.partner_id.x_license_expired_date)))
            
            if line.partner_id.x_expired_date:
                if line.partner_id.x_expired_date< today:
                    raise ValidationError(_("%s have been expired %s"%(line.partner_id.name,line.partner_id.x_expired_date)))
           
        res = super(AccountMove, self).action_post()
        return res

