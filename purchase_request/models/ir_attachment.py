from odoo import models, _
from odoo.exceptions import UserError


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    def unlink(self):
        attachments = self.filtered(
            lambda attachment: attachment.res_model in (
                "purchase.request",
                "purchase.request.line",
            )
            and attachment.res_id
        )
        if attachments:
            blocked_requests = self.env["purchase.request"]
            request_attachments = attachments.filtered(
                lambda attachment: attachment.res_model == "purchase.request"
            )
            if request_attachments:
                blocked_requests |= self.env["purchase.request"].browse(
                    request_attachments.mapped("res_id")
                ).filtered(lambda request: request.state in ("approved", "done"))
            line_attachments = attachments.filtered(
                lambda attachment: attachment.res_model == "purchase.request.line"
            )
            if line_attachments:
                blocked_requests |= self.env["purchase.request.line"].browse(
                    line_attachments.mapped("res_id")
                ).mapped("request_id").filtered(
                    lambda request: request.state in ("approved", "done")
                )
            if blocked_requests:
                raise UserError(
                    _(
                        "You cannot delete attachments for a Purchase Request that is in Approved or Done state."
                    )
                )
        return super(IrAttachment, self).unlink()
