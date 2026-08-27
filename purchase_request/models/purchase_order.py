# Copyright 2018-2019 ForgeFlow, S.L. + Palmate Tech
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)
from email.policy import default

from odoo import _, api, exceptions, fields, models
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_compare, float_round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT, get_lang


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    purchase_request_id = fields.Many2one('purchase.request', string='Purchase Request',
                                domain="[('state','=','approved'),('purchase_count','<=',0)]")
    old_po = fields.Boolean(default=False)

    @api.onchange('purchase_request_id')
    def _onchange_purchase_request_id(self):
        purchase_request_id = self.purchase_request_id
        if purchase_request_id:
            self.order_line = [(5, 0, 0)]
            # if not self.order_line:
            line_vals = []
            for req in purchase_request_id.line_ids:
                product = req.product_id
                allocation_vals = {
                    "requested_product_uom_qty": 1,
                    "product_uom_id": product.uom_po_id.id or product.uom_id.id,
                    "purchase_request_line_id": req.id,
                }
                allocation = self.env['purchase.request.allocation'].create(allocation_vals)
                order_line_data = {
                    'name': product.description_purchase or product.name,
                    'product_id': product.id,
                    'product_uom': product.uom_po_id.id or product.uom_id.id,
                    "product_qty": req.product_qty,
                    "price_unit": req.estimated_cost / req.product_qty,
                    "analytic_distribution": req.analytic_distribution,
                    "analitic_line": req.analitic_line.id if req.analitic_line else False,
                    "estimated_cost": req.estimated_cost,
                    "purchase_request_line_id": req.id,
                    "purchase_request_lines": [(4, req.id)],
                    "purchase_request_allocation_ids": [(4, allocation.id)],
                }
                line_vals.append(order_line_data)
            self.user_id = purchase_request_id.requested_by.id
            self.currency_id = purchase_request_id.currency_id.id
            self.order_line = [(5, 0, 0)] + [(0, 0, line) for line in line_vals]


    ## inherited to copy the attachments from PR to PO
    @api.model_create_multi
    def create(self, vals_list):
        pos = super().create(vals_list)
        for po in pos:
            if po.purchase_request_id:
                attachments = self.env['ir.attachment'].sudo().search(
                    [('res_model', '=', 'purchase.request'), ('res_id', '=', po.purchase_request_id.id)])
                for attachment in attachments:
                    attachment.copy({
                        'res_model': 'purchase.order',
                        'res_id': po.id,
                    })
        return pos


    @api.onchange('currency_id', 'purchase_request_id')
    def _onchange_cu_pr(self):
        if self.purchase_request_id:
            if self.currency_id != self.purchase_request_id.currency_id:
                raise UserError(
                    _("You Can only change the Currency from the related PR.")
                )

    def _purchase_request_confirm_message_content(self, request, request_dict=None):
        self.ensure_one()
        if not request_dict:
            request_dict = {}
        title = _("Order confirmation %(po_name)s for your Request %(pr_name)s") % {
            "po_name": self.name,
            "pr_name": request.name,
        }
        message = "%s" % title
        message += _(
            "The following requested items from Purchase Request %(pr_name)s "
            "have now been confirmed in Purchase Order %(po_name)s:"
        ) % {
            "po_name": self.name,
            "pr_name": request.name,
        }

        for line in request_dict.values():
            message += _(
                "%(prl_name)s: Ordered quantity %(prl_qty)s %(prl_uom)s, "
                "Planned date %(prl_date_planned)s"
            ) % {
                "prl_name": line["name"],
                "prl_qty": line["product_qty"],
                "prl_uom": line["product_uom"],
                "prl_date_planned": line["date_planned"],
            }
        message += ""
        return message

    def _purchase_request_confirm_message(self):
        request_obj = self.env["purchase.request"]
        for po in self:
            requests_dict = {}
            for line in po.order_line:
                for request_line in line.sudo().purchase_request_lines:
                    request_id = request_line.request_id.id
                    if request_id not in requests_dict:
                        requests_dict[request_id] = {}
                    date_planned = "%s" % line.date_planned
                    data = {
                        "name": request_line.name,
                        "product_qty": line.product_qty,
                        "product_uom": line.product_uom.name,
                        "date_planned": date_planned,
                    }
                    requests_dict[request_id][request_line.id] = data
            for request_id in requests_dict:
                request = request_obj.sudo().browse(request_id)
                message = po._purchase_request_confirm_message_content(
                    request, requests_dict[request_id]
                )
                request.message_post(
                    body=message, subtype_id=self.env.ref("mail.mt_comment").id
                )
        return True

    def _purchase_request_line_check(self):
        for po in self:
            for line in po.order_line:
                for request_line in line.purchase_request_lines:
                    if request_line.sudo().purchase_state == "done":
                        raise exceptions.UserError(
                            _("Purchase Request %s has already been completed")
                            % (request_line.request_id.name)
                        )
        return True

    def button_confirm(self):
        self._purchase_request_line_check()
        res = super().button_confirm()
        self._purchase_request_confirm_message()
        if self.company_id.accrual_purchase and self.purchase_request_id:
            self.action_budget_unreserve()
        return res

    def button_cancel(self):
        res = super(PurchaseOrder, self).button_cancel()
        if self.company_id.accrual_purchase:
            self.accrual_move_id.button_draft()
            self.accrual_move_id.unlink()
            self.action_budget_reserve()
        return res

    def action_budget_unreserve(self):
        for line_id in self.order_line:
            if line_id.analitic_line:
                line_id.analitic_line.reserved_amount += line_id.estimated_cost

    def action_budget_reserve(self):
        for line_id in self.order_line:
            if line_id.analitic_line:
                line_id.analitic_line.reserved_amount -= line_id.estimated_cost

    def unlink(self):
        alloc_to_unlink = self.env["purchase.request.allocation"]
        for rec in self:
            for alloc in (
                rec.order_line.mapped("purchase_request_lines")
                .mapped("purchase_request_allocation_ids")
                .filtered(
                    lambda alloc, rec=rec: alloc.purchase_line_id.order_id.id == rec.id
                )
            ):
                alloc_to_unlink += alloc

            ## delete the reltaed po lines in purchase request lines
            if rec.purchase_request_id:
                for pr_line in rec.purchase_request_id.line_ids:
                    pr_line.purchase_lines.unlink()
                rec.purchase_request_id.purchase_count = rec.purchase_request_id._compute_purchase_count()

        res = super().unlink()
        alloc_to_unlink.unlink()
        return res

    def _prepare_invoice(self):
        res = super(PurchaseOrder, self)._prepare_invoice()

        request_ids = self.env['purchase.request']
        for line in self.order_line:
            request_ids |=  line.purchase_request_lines.mapped('request_id')

            if request_ids:
                manager_id = request_ids[0].department_id.manager_id
                if manager_id:
                    res['department_mgr_id'] = manager_id.user_id.id
        return res


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    purchase_request_lines = fields.Many2many(
        comodel_name="purchase.request.line",
        relation="purchase_request_purchase_order_line_rel",
        column1="purchase_order_line_id",
        column2="purchase_request_line_id",
        readonly=True,
        copy=False,
    )
    purchase_request_allocation_ids = fields.One2many(
        comodel_name="purchase.request.allocation",
        inverse_name="purchase_line_id",
        string="Purchase Request Allocation",
        copy=False,
    )
    analitic_line = fields.Many2one('crossovered.budget.lines', 'Analitic Line')
    estimated_cost = fields.Monetary(
        currency_field="currency_id",
        default=0.0,
        help="Estimated cost of Purchase Request Line, not propagated to PO.",
    )
    purchase_request_line_id = fields.Many2one('purchase.request.line', 'Purchase Request Line')

    @api.onchange('price_unit', 'order_id.purchase_request_id', 'product_qty', 'purchase_request_line_id')
    def _onchange_price_unit_estimate_cost(self):
        if self.order_id.purchase_request_id:
            if self.purchase_request_line_id:
                if self.product_qty != self.purchase_request_line_id.product_qty:
                    raise UserError(
                        _("You Can only change the Qty from the related PR.")
                    )
                # if self.price_unit:
                #     # if self.price_subtotal > (self.purchase_request_line_id.estimated_cost / self.purchase_request_line_id.product_qty):
                #     if self.price_subtotal > self.purchase_request_line_id.estimated_cost:
                #         raise UserError(
                #             _("Tax excl amount should not exceed from the related PR line.")
                #         )

    def action_open_request_line_tree_view(self):
        """
        :return dict: dictionary value for created view
        """
        request_line_ids = []
        for line in self:
            request_line_ids += line.purchase_request_lines.ids

        domain = [("id", "in", request_line_ids)]

        return {
            "name": _("Purchase Request Lines"),
            "type": "ir.actions.act_window",
            "res_model": "purchase.request.line",
            "view_mode": "tree,form",
            "domain": domain,
        }

    def _prepare_stock_moves(self, picking):
        self.ensure_one()
        val = super()._prepare_stock_moves(picking)
        all_list = []
        for v in val:
            all_ids = self.env["purchase.request.allocation"].search(
                [("purchase_line_id", "=", v["purchase_line_id"])]
            )
            for all_id in all_ids:
                all_list.append((4, all_id.id))
            v["purchase_request_allocation_ids"] = all_list
        return val

    def update_service_allocations(self, prev_qty_received):
        for rec in self:
            allocation = self.env["purchase.request.allocation"].search(
                [
                    ("purchase_line_id", "=", rec.id),
                    ("purchase_line_id.product_id.type", "=", "service"),
                ]
            )
            if not allocation:
                return
            qty_left = rec.qty_received - prev_qty_received
            for alloc in allocation:
                allocated_product_qty = alloc.allocated_product_qty
                if not qty_left:
                    alloc.purchase_request_line_id._compute_qty()
                    break
                if alloc.open_product_qty <= qty_left:
                    allocated_product_qty += alloc.open_product_qty
                    qty_left -= alloc.open_product_qty
                    alloc._notify_allocation(alloc.open_product_qty)
                else:
                    allocated_product_qty += qty_left
                    alloc._notify_allocation(qty_left)
                    qty_left = 0
                alloc.write({"allocated_product_qty": allocated_product_qty})

                message_data = self._prepare_request_message_data(
                    alloc, alloc.purchase_request_line_id, allocated_product_qty
                )
                message = self._purchase_request_confirm_done_message_content(
                    message_data
                )
                alloc.purchase_request_line_id.request_id.message_post(
                    body=message, subtype_id=self.env.ref("mail.mt_comment").id
                )

                alloc.purchase_request_line_id._compute_qty()
        return True

    @api.model
    def _purchase_request_confirm_done_message_content(self, message_data):
        title = (
            _("Service confirmation for Request %s") % (message_data["request_name"])
        )
        message = "<h3>%s</h3>" % title
        message += _(
            "The following requested services from Purchase"
            " Request %(request_name)s requested by %(requestor)s "
            "have now been received:"
        ) % {
            "request_name": message_data["request_name"],
            "requestor": message_data["requestor"],
        }
        message += "<ul>"
        message += _(
            "<li><b>%(product_name)s</b>: "
            "Received quantity %(product_qty)s %(product_uom)s</li>"
        ) % {
            "product_name": message_data["product_name"],
            "product_qty": message_data["product_qty"],
            "product_uom": message_data["product_uom"],
        }
        message += "</ul>"
        return message

    def _prepare_request_message_data(self, alloc, request_line, allocated_qty):
        return {
            "request_name": request_line.request_id.name,
            "product_name": request_line.product_id.display_name,
            "product_qty": allocated_qty,
            "product_uom": alloc.product_uom_id.name,
            "requestor": request_line.request_id.requested_by.partner_id.name,
        }

    def write(self, vals):
        #  As services do not generate stock move this tweak is required
        #  to allocate them.
        prev_qty_received = {}
        if vals.get("qty_received", False):
            service_lines = self.filtered(
                lambda line: line.product_id.type == "service"
            )
            for line in service_lines:
                prev_qty_received[line.id] = line.qty_received
        res = super().write(vals)
        if vals.get("price_unit", False):
            for line in self:
                if line.purchase_request_line_id:
                    if line.price_subtotal > self.purchase_request_line_id.estimated_cost:
                        error_msg = "Tax excl amount should not exceed from the related PR line."
                        if line.product_id:
                            error_msg = f'In line {self.product_id.name} {error_msg}'
                        raise UserError(_(error_msg))
        if prev_qty_received:
            for line in service_lines:
                line.update_service_allocations(prev_qty_received[line.id])
        return res

    def _prepare_account_move_line(self, move=False):
        res = super()._prepare_account_move_line()
        res['analitic_line'] = self.analitic_line.id
        res['estimated_cost'] = self.estimated_cost
        return res

    @api.depends('product_qty', 'product_uom', 'company_id')
    def _compute_price_unit_and_date_planned_and_name(self):
        for line in self:
            if not line.product_id or line.invoice_lines or not line.company_id:
                continue
            params = {'order_id': line.order_id}
            seller = line.product_id._select_seller(
                partner_id=line.partner_id,
                quantity=line.product_qty,
                date=line.order_id.date_order and line.order_id.date_order.date() or fields.Date.context_today(line),
                uom_id=line.product_uom,
                params=params)

            if seller or not line.date_planned:
                line.date_planned = line._get_date_planned(seller).strftime(DEFAULT_SERVER_DATETIME_FORMAT)

            # If not seller, use the standard price. It needs a proper currency conversion.
            if not seller:
                unavailable_seller = line.product_id.seller_ids.filtered(
                    lambda s: s.partner_id == line.order_id.partner_id)
                if not unavailable_seller and line.price_unit and line.product_uom == line._origin.product_uom:
                    # Avoid to modify the price unit if there is no price list for this partner and
                    # the line has already one to avoid to override unit price set manually.
                    continue
                po_line_uom = line.product_uom or line.product_id.uom_po_id
                price_unit = line.env['account.tax']._fix_tax_included_price_company(
                    line.product_id.uom_id._compute_price(line.product_id.standard_price, po_line_uom),
                    line.product_id.supplier_taxes_id,
                    line.taxes_id,
                    line.company_id,
                )
                price_unit = line.product_id.cost_currency_id._convert(
                    price_unit,
                    line.currency_id,
                    line.company_id,
                    line.date_order or fields.Date.context_today(line),
                    False
                )
                line.price_unit = float_round(price_unit, precision_digits=max(line.currency_id.decimal_places,
                                                                               self.env[
                                                                                   'decimal.precision'].precision_get(
                                                                                   'Product Price')))
                continue

            price_unit = line.env['account.tax']._fix_tax_included_price_company(seller.price,
                                                                                 line.product_id.supplier_taxes_id,
                                                                                 line.taxes_id,
                                                                                 line.company_id) if seller else 0.0
            price_unit = seller.currency_id._convert(price_unit, line.currency_id, line.company_id,
                                                     line.date_order or fields.Date.context_today(line), False)
            price_unit = float_round(price_unit, precision_digits=max(line.currency_id.decimal_places,
                                                                      self.env['decimal.precision'].precision_get(
                                                                          'Product Price')))
            line.price_unit = seller.product_uom._compute_price(price_unit, line.product_uom)
            line.discount = seller.discount or 0.0
            if line.purchase_request_line_id:
                line.price_unit = line.purchase_request_line_id.estimated_cost / line.purchase_request_line_id.product_qty

            # record product names to avoid resetting custom descriptions
            default_names = []
            vendors = line.product_id._prepare_sellers({})
            product_ctx = {'seller_id': None, 'partner_id': None, 'lang': get_lang(line.env, line.partner_id.lang).code}
            default_names.append(line._get_product_purchase_description(line.product_id.with_context(product_ctx)))
            for vendor in vendors:
                product_ctx = {'seller_id': vendor.id, 'lang': get_lang(line.env, line.partner_id.lang).code}
                default_names.append(line._get_product_purchase_description(line.product_id.with_context(product_ctx)))
            if not line.name or line.name in default_names:
                product_ctx = {'seller_id': seller.id, 'lang': get_lang(line.env, line.partner_id.lang).code}
                line.name = line._get_product_purchase_description(line.product_id.with_context(product_ctx))
