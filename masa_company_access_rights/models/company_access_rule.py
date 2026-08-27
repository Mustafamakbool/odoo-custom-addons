from odoo import api, fields, models


class MasaCompanyAccessRule(models.Model):
    _name = 'masa.company.access.rule'
    _description = 'Company Access Rights'

    name = fields.Char(string='Name', required=True)
    group_id = fields.Many2one(
        comodel_name='res.groups',
        string='Group',
        required=True,
        ondelete='cascade',
        help='Users added to this group will automatically get the menu, '
             'model access, and company restriction defined below.',
    )
    active = fields.Boolean(default=True)
    line_ids = fields.One2many(
        comodel_name='masa.company.access.rule.line',
        inverse_name='rule_id',
        string='Access Lines',
    )

    def write(self, vals):
        res = super().write(vals)
        self.line_ids._apply_access()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records.line_ids._apply_access()
        return records

    def unlink(self):
        self.line_ids._remove_generated_access()
        return super().unlink()


class MasaCompanyAccessRuleLine(models.Model):
    _name = 'masa.company.access.rule.line'
    _description = 'Company Access Rights Line'

    rule_id = fields.Many2one(
        comodel_name='masa.company.access.rule',
        string='Rule',
        required=True,
        ondelete='cascade',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
    )
    menu_id = fields.Many2one(
        comodel_name='ir.ui.menu',
        string='Menu Item',
        required=True,
    )
    model_id = fields.Many2one(
        comodel_name='ir.model',
        string='Model',
        required=True,
        ondelete='cascade',
    )
    perm_read = fields.Boolean(string='Read', default=True)
    perm_write = fields.Boolean(string='Write')
    perm_create = fields.Boolean(string='Create')
    perm_unlink = fields.Boolean(string='Delete')

    generated_access_id = fields.Many2one(
        comodel_name='ir.model.access',
        string='Generated Access Right',
        readonly=True,
        copy=False,
    )
    generated_rule_id = fields.Many2one(
        comodel_name='ir.rule',
        string='Generated Record Rule',
        readonly=True,
        copy=False,
    )

    def write(self, vals):
        res = super().write(vals)
        self._apply_access()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._apply_access()
        return records

    def unlink(self):
        self._remove_generated_access()
        return super().unlink()

    def _apply_access(self):
        for line in self:
            group = line.rule_id.group_id
            if not group or not line.model_id or not line.company_id:
                continue

            # 1. Menu visibility: add the group to the menu's groups_id
            if line.menu_id and group.id not in line.menu_id.groups_id.ids:
                line.menu_id.write({'groups_id': [(4, group.id)]})

            # 2. Model access right (ir.model.access)
            access_vals = {
                'name': '%s - %s' % (group.name, line.model_id.model),
                'model_id': line.model_id.id,
                'group_id': group.id,
                'perm_read': line.perm_read,
                'perm_write': line.perm_write,
                'perm_create': line.perm_create,
                'perm_unlink': line.perm_unlink,
            }
            if line.generated_access_id:
                line.generated_access_id.sudo().write(access_vals)
            else:
                access = self.env['ir.model.access'].sudo().create(access_vals)
                line.generated_access_id = access.id

            # 3. Company record rule (ir.rule)
            rule_vals = {
                'name': '%s - Company Restriction (%s)' % (group.name, line.model_id.model),
                'model_id': line.model_id.id,
                'domain_force': "[('company_id', '=', %d)]" % line.company_id.id,
                'groups': [(6, 0, [group.id])],
                'perm_read': True,
                'perm_write': True,
                'perm_create': True,
                'perm_unlink': True,
            }
            if line.generated_rule_id:
                line.generated_rule_id.sudo().write(rule_vals)
            else:
                rule = self.env['ir.rule'].sudo().create(rule_vals)
                line.generated_rule_id = rule.id

    def _remove_generated_access(self):
        for line in self:
            if line.generated_access_id:
                line.generated_access_id.sudo().unlink()
            if line.generated_rule_id:
                line.generated_rule_id.sudo().unlink()
            if line.menu_id and line.rule_id.group_id:
                # Only remove the group from the menu if no other active line
                # for the same group still needs that menu.
                other_lines = self.env['masa.company.access.rule.line'].search([
                    ('id', '!=', line.id),
                    ('menu_id', '=', line.menu_id.id),
                    ('rule_id.group_id', '=', line.rule_id.group_id.id),
                ])
                if not other_lines:
                    line.menu_id.write({'groups_id': [(3, line.rule_id.group_id.id)]})
