# -*- coding: utf-8 -*-
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class TimeDeposit(models.Model):
    _name = 'time.deposit'
    _description = 'Time Deposit'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start_date desc, id desc'

    name = fields.Char(string='Serial', readonly=True, copy=False, default='New')
    td_type_id = fields.Many2one(
        comodel_name='td.type',
        string='Bank',
        required=True,
        tracking=True,
        readonly=False,
    )
    investment_amount = fields.Monetary(string='Investment Amount', required=True, tracking=True)
    rate = fields.Float(string='Rate (%)', required=True, digits=(16, 4), tracking=True)
    start_date = fields.Date(string='Start Date', required=True, tracking=True)
    end_date = fields.Date(string='End Date', required=True, tracking=True)
    days_of_investment = fields.Integer(string='Days of Investment', compute='_compute_days_of_investment', store=True)
    profit_per_day = fields.Monetary(string='Profit Per Day', compute='_compute_profit_per_day', store=True)
    total_profit = fields.Monetary(string='Total Profit', compute='_compute_total_profit', store=True)
    bank_reference = fields.Char(string='Bank Reference')
    deposit_reference = fields.Char(string='Deposit Reference')
    label = fields.Char(string='Label')
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        related='company_id.currency_id',
        store=True,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('submitted', 'Submitted for Approval'),
            ('approved', 'Approved'),
            ('active', 'Active'),
            ('completed', 'Completed'),
            ('submit_terminate', 'Submitted for Termination Approval'),
            ('approve_terminate', 'Approved for Termination'),
            ('terminated', 'Terminated'),
        ],
        string='TD Status',
        default='draft',
        tracking=True,
        copy=False,
        required=True,
    )
    auto_post = fields.Boolean(
        string='Auto-post Entries',
        copy=False,
        help='Snapshot of the Auto Posting setting at creation time. When set, '
             'this TD posts its journal entries automatically on Create.',
    )
    approver_ids = fields.Many2many(
        comodel_name='res.users',
        string='Approvers',
        compute='_compute_approver_ids',
    )
    can_approve = fields.Boolean(compute='_compute_can_approve')
    submitted_by_id = fields.Many2one('res.users', string='Submitted By', readonly=True, copy=False)
    approved_by_id = fields.Many2one('res.users', string='Approved By', readonly=True, copy=False)
    approved_date = fields.Datetime(string='Approved On', readonly=True, copy=False)

    # Pending termination request (captured at submit, executed after approval)
    pending_termination_type = fields.Selection(
        selection=[('with_interest', 'With Interest'), ('without_interest', 'Without Interest')],
        string='Requested Termination Type', readonly=True, copy=False)
    pending_termination_date = fields.Date(string='Requested Termination Date', readonly=True, copy=False)
    pending_termination_reason = fields.Char(string='Requested Termination Reason', readonly=True, copy=False)
    pending_termination_comment = fields.Text(string='Requested Termination Comment', readonly=True, copy=False)
    termination_submitted_by_id = fields.Many2one('res.users', string='Termination Requested By',
                                                   readonly=True, copy=False)
    termination_approved_by_id = fields.Many2one('res.users', string='Termination Approved By',
                                                  readonly=True, copy=False)
    collection_status = fields.Selection(
        selection=[
            ('collected', 'Collected'),
            ('uncollected', 'Uncollected'),
        ],
        string='Collection Status',
        compute='_compute_collection_status',
        store=True,
    )
    monthly_breakdown_ids = fields.One2many(
        comodel_name='time.deposit.monthly.breakdown',
        inverse_name='time_deposit_id',
        string='Monthly Breakdown',
        copy=False,
    )
    move_ids = fields.One2many(
        comodel_name='account.move',
        inverse_name='time_deposit_id',
        string='Journal Entries',
        copy=False,
    )
    move_count = fields.Integer(string='Journal Entries Count', compute='_compute_move_count')

    termination_date = fields.Date(string='Termination Date', copy=False, readonly=True)
    termination_reason = fields.Char(string='Termination Reason', copy=False, readonly=True)
    termination_comment = fields.Text(string='Termination Comment', copy=False, readonly=True)
    termination_type = fields.Selection(
        selection=[
            ('with_interest', 'With Interest'),
            ('without_interest', 'Without Interest'),
        ],
        string='Termination Type',
        copy=False,
        readonly=True,
    )

    @api.depends('start_date', 'end_date')
    def _compute_days_of_investment(self):
        for td in self:
            if td.start_date and td.end_date and td.end_date > td.start_date:
                td.days_of_investment = (td.end_date - td.start_date).days
            else:
                td.days_of_investment = 0

    @api.depends('investment_amount', 'rate')
    def _compute_profit_per_day(self):
        for td in self:
            td.profit_per_day = (td.investment_amount * td.rate / 100.0) / 360.0

    @api.depends('monthly_breakdown_ids.interest_amount')
    def _compute_total_profit(self):
        for td in self:
            td.total_profit = sum(td.monthly_breakdown_ids.mapped('interest_amount'))

    def _interest_for_days(self, days):
        """Interest for a number of days, computed from the raw formula at full
        precision. Using the stored (rounded) profit_per_day here would drift by
        a few cents per month, so the daily rate is kept unrounded until the
        final per-period multiplication."""
        self.ensure_one()
        return (self.investment_amount * self.rate / 100.0 / 360.0) * days

    def _compute_move_count(self):
        for td in self:
            td.move_count = len(td.move_ids)

    @api.depends('move_ids.state', 'move_ids.ref')
    def _compute_collection_status(self):
        for td in self:
            maturity_move = td.move_ids.filtered(lambda m: m.ref and 'Maturity' in m.ref)
            if maturity_move and all(m.state == 'posted' for m in maturity_move):
                td.collection_status = 'collected'
            else:
                td.collection_status = 'uncollected'

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for td in self:
            if td.start_date and td.end_date and td.end_date <= td.start_date:
                raise UserError('End Date must be after Start Date.')

    @api.model_create_multi
    def create(self, vals_list):
        # The serial number is intentionally NOT assigned here. It stays 'New'
        # while the record is Draft (like Bills/Invoices) and is generated only
        # when the Time Deposit is confirmed in action_create().
        # Snapshot the current auto-post setting so later config changes only
        # affect future Time Deposits, never existing ones.
        default_auto_post = self.env['td.config'].get_auto_post()
        for vals in vals_list:
            if 'auto_post' not in vals:
                vals['auto_post'] = default_auto_post
        records = super().create(vals_list)
        records._refresh_breakdown_preview()
        return records

    def _route_approvers(self):
        """Live read of the approvers configured in the route singleton. Read
        directly (not via the cached compute) wherever a real decision is made,
        so a stale non-stored compute can never affect notifications or rights."""
        return self.env['td.approver.route']._get_singleton().approver_ids

    def _compute_approver_ids(self):
        approvers = self._route_approvers()
        for td in self:
            td.approver_ids = approvers

    @api.depends_context('uid')
    def _compute_can_approve(self):
        user = self.env.user
        in_group = user.has_group('masa_time_deposit.group_time_deposit_approver')
        in_route = user in self._route_approvers()
        can = bool(in_group and in_route)
        for td in self:
            td.can_approve = can

    def write(self, vals):
        result = super().write(vals)
        if any(f in vals for f in ('start_date', 'end_date', 'investment_amount', 'rate')):
            self.filtered(lambda td: td.state == 'draft')._refresh_breakdown_preview()
        return result

    def _compute_monthly_periods(self, end_boundary=None):
        """Split [start_date, end_boundary) into per-calendar-month periods.
        end_boundary defaults to end_date. It is always exclusive, applied
        naturally to whichever month it falls in."""
        self.ensure_one()
        boundary = end_boundary or self.end_date
        periods = []
        cursor = self.start_date
        while cursor < boundary:
            month_start = cursor.replace(day=1)
            next_month_start = month_start + relativedelta(months=1)
            period_end = min(next_month_start, boundary)
            days = (period_end - cursor).days
            periods.append({
                'month_label': cursor.strftime('%B %Y'),
                'date_from': cursor,
                'date_to': period_end - relativedelta(days=1),
                'days': days,
            })
            cursor = next_month_start
        return periods

    def _refresh_breakdown_preview(self):
        """Recompute the Monthly Breakdown preview on save (draft only),
        without creating any journal entries yet."""
        for td in self:
            if td.state != 'draft' or not td.start_date or not td.end_date:
                continue
            if td.end_date <= td.start_date:
                continue
            td.monthly_breakdown_ids.unlink()
            periods = td._compute_monthly_periods()
            for period in periods:
                interest_amount = td._interest_for_days(period['days'])
                td.monthly_breakdown_ids.create({
                    'time_deposit_id': td.id,
                    'month_label': period['month_label'],
                    'date_from': period['date_from'],
                    'date_to': period['date_to'],
                    'days': period['days'],
                    'interest_amount': interest_amount,
                })

    def _base_label(self):
        self.ensure_one()
        base = '%s - %s - %s - %s%% - %s to %s' % (
            self.td_type_id.name,
            self.bank_reference or '',
            self.deposit_reference or '',
            self.rate,
            self.start_date,
            self.end_date,
        )
        if self.label:
            base += ' - (%s)' % self.label
        return base

    def _find_duplicate(self):
        """Return one existing Time Deposit (if any) whose core data is
        identical to this one: same bank, amount, rate and period."""
        self.ensure_one()
        return self.search([
            ('id', '!=', self.id),
            ('td_type_id', '=', self.td_type_id.id),
            ('investment_amount', '=', self.investment_amount),
            ('rate', '=', self.rate),
            ('start_date', '=', self.start_date),
            ('end_date', '=', self.end_date),
        ], limit=1)

    def _duplicate_warning_action(self, duplicate):
        """Open the confirmation dialog listing the matching Time Deposit."""
        self.ensure_one()
        wizard = self.env['time.deposit.duplicate.wizard'].create({
            'time_deposit_id': self.id,
            'duplicate_id': duplicate.id,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Possible Duplicate Time Deposit',
            'res_model': 'time.deposit.duplicate.wizard',
            'view_mode': 'form',
            'target': 'new',
            'res_id': wizard.id,
        }

    # ------------------------------------------------------------------
    # Approval workflow
    # ------------------------------------------------------------------
    def action_submit_for_approval(self):
        for td in self:
            if td.state != 'draft':
                raise UserError('Only draft Time Deposits can be submitted for approval.')
            td.write({'state': 'submitted', 'submitted_by_id': self.env.user.id})
            td._notify_approvers(
                subject='Time Deposit awaiting your approval',
                body='%s submitted Time Deposit <b>%s</b> for your approval.'
                     % (self.env.user.name, td.name if td.name != 'New' else '(new)'))

    def _check_approver_rights(self):
        self.ensure_one()
        user = self.env.user
        if not user.has_group('masa_time_deposit.group_time_deposit_approver'):
            raise UserError('You are not in the Time Deposit Approver group.')
        if user not in self._route_approvers():
            raise UserError('You are not listed in the TD Approvers route.')

    def action_approve(self):
        self.ensure_one()
        if self.state != 'submitted':
            raise UserError('Only submitted Time Deposits can be approved.')
        self._check_approver_rights()
        # Approver group is read-only on TD, so the state change is done sudo,
        # gated by the rights check above.
        self.sudo().write({
            'state': 'approved',
            'approved_by_id': self.env.user.id,
            'approved_date': fields.Datetime.now(),
        })
        self._notify_creator('Time Deposit %s was approved by %s.'
                             % (self.name, self.env.user.name))

    def action_create(self):
        for td in self:
            if td.state != 'approved':
                raise UserError('Only approved Time Deposits can be created. '
                                'Submit for approval and get it approved first.')
            if not (td.td_type_id.bank_account_id and td.td_type_id.interest_account_id
                    and td.td_type_id.profit_account_id):
                raise UserError('The selected Bank configuration is missing required accounts.')

            # Warn once about an identical existing Time Deposit. Confirming
            # from the warning dialog re-enters with skip_duplicate_check set.
            if not self.env.context.get('skip_duplicate_check'):
                duplicate = td._find_duplicate()
                if duplicate:
                    return td._duplicate_warning_action(duplicate)

            # Serial is assigned on confirmation only (Draft stays 'New').
            if not td.name or td.name in ('New', '/'):
                td.name = self.env['ir.sequence'].next_by_code('time.deposit') or 'New'

            # Leftover moves from a previous Reset to Draft must be editable so
            # they can be updated in place instead of duplicated.
            td.move_ids.filtered(lambda m: m.state == 'posted').button_draft()

            periods = td._compute_monthly_periods()
            base_label = td._base_label()

            deposit_move = td.move_ids.filtered(lambda m: m.ref and 'Deposit' in m.ref)[:1]
            maturity_move = td.move_ids.filtered(lambda m: m.ref and 'Maturity' in m.ref)[:1]
            interest_moves = (td.move_ids - deposit_move - maturity_move).sorted(
                lambda m: (m.date, m.id))

            # 1) Deposit entry — reuse the existing one if present.
            td._upsert_deposit_move(deposit_move, base_label)

            # 2) Interest entries — one per period, reusing existing moves in
            #    date order so a Reset-and-edit updates them instead of making
            #    fresh duplicates.
            td.monthly_breakdown_ids.unlink()
            for idx, period in enumerate(periods):
                interest_amount = td._interest_for_days(period['days'])
                is_last_period = (idx == len(periods) - 1)
                move_date = td.end_date if is_last_period else None
                existing = interest_moves[idx] if idx < len(interest_moves) \
                    else self.env['account.move']
                move = td._upsert_interest_move(existing, base_label, period,
                                                interest_amount, move_date=move_date)
                td.monthly_breakdown_ids.create({
                    'time_deposit_id': td.id,
                    'month_label': period['month_label'],
                    'date_from': period['date_from'],
                    'date_to': period['date_to'],
                    'days': period['days'],
                    'interest_amount': interest_amount,
                    'move_id': move.id,
                })

            # Remove surplus interest moves left from a previously longer period.
            surplus = interest_moves[len(periods):]
            surplus.unlink()

            # 3) Maturity entry — reuse the existing one if present.
            total_interest = sum(td.monthly_breakdown_ids.mapped('interest_amount'))
            td._upsert_maturity_move(maturity_move, base_label, total_interest)
            was_recreate = bool(deposit_move)
            td.state = 'active'
            td.message_post(body=(
                '%s journal entries: 1 Deposit, %d Interest, 1 Maturity.'
                % ('Updated' if was_recreate else 'Created', len(periods))))

            # Auto-post: don't post everything now. Flag each entry with Odoo's
            # native auto-post so the standard accounting cron posts it on its
            # own accounting date (like deferrals). Termination never auto-posts.
            if td.auto_post:
                draft_moves = td.move_ids.filtered(lambda m: m.state == 'draft')
                draft_moves.write({'auto_post': 'at_date'})
                td.message_post(body='Journal entries set to auto-post on their '
                                     'accounting date (Auto-Post is enabled).')

    def _upsert_deposit_move(self, move, base_label):
        """DR. Investment account / CR. Bank account. Updates ``move`` in place
        if given, otherwise creates a new entry."""
        self.ensure_one()
        ref = '%s Deposit for %s' % (self.start_date.strftime('%b %Y'), self.name)
        move_vals = self._prepare_move_vals(ref, self.start_date)
        move_vals['line_ids'] = [(5, 0, 0)] + [
            (0, 0, {
                'name': base_label,
                'account_id': self.td_type_id.interest_account_id.id,
                'debit': self.investment_amount,
                'credit': 0.0,
            }),
            (0, 0, {
                'name': base_label,
                'account_id': self.td_type_id.bank_account_id.id,
                'debit': 0.0,
                'credit': self.investment_amount,
            }),
        ]
        return self._apply_move_vals(move, move_vals)

    def _apply_move_vals(self, move, move_vals):
        """Create the entry, or update it in place and log the exact field
        changes (accounting date / amount) on the entry's own chatter, so any
        action on the Time Deposit that touches a journal entry is traceable
        from that entry."""
        self.ensure_one()
        if not move:
            return self.env['account.move'].create(move_vals)
        old_date = move.date
        old_amount = sum(move.line_ids.filtered(lambda l: l.debit > 0).mapped('debit'))
        move.write(move_vals)
        new_amount = sum(move.line_ids.filtered(lambda l: l.debit > 0).mapped('debit'))
        changes = []
        if old_date != move.date:
            changes.append('Accounting Date: %s → %s' % (old_date, move.date))
        if abs(old_amount - new_amount) > 0.005:
            changes.append('Amount: %s → %s' % (
                '{:,.2f}'.format(old_amount), '{:,.2f}'.format(new_amount)))
        if changes:
            move.message_post(body='Updated by Time Deposit %s: %s.'
                              % (self.name, '; '.join(changes)))
        return move

    def _upsert_interest_move(self, move, base_label, period, interest_amount, move_date=None):
        """DR. Investment account / CR. Profit account. Updates ``move`` in place
        if given, otherwise creates a new entry."""
        self.ensure_one()
        month_label = period['date_from'].strftime('%b %Y')
        ref = '%s interest for %s' % (month_label, self.name)
        move_vals = self._prepare_move_vals(ref, move_date or period['date_to'])
        move_vals['line_ids'] = [(5, 0, 0)] + [
            (0, 0, {
                'name': base_label,
                'account_id': self.td_type_id.interest_account_id.id,
                'debit': interest_amount,
                'credit': 0.0,
            }),
            (0, 0, {
                'name': base_label,
                'account_id': self.td_type_id.profit_account_id.id,
                'debit': 0.0,
                'credit': interest_amount,
            }),
        ]
        return self._apply_move_vals(move, move_vals)

    def _upsert_maturity_move(self, move, base_label, total_interest, move_date=None):
        """DR. Bank (principal) + DR. Bank (interest) / CR. Investment account.
        Updates ``move`` in place if given, otherwise creates a new entry."""
        self.ensure_one()
        maturity_date = move_date or self.end_date
        ref = '%s Maturity for %s' % (maturity_date.strftime('%b %Y'), self.name)
        move_vals = self._prepare_move_vals(ref, maturity_date)
        move_vals['line_ids'] = [(5, 0, 0)] + [
            (0, 0, {
                'name': '%s - Principal' % base_label,
                'account_id': self.td_type_id.bank_account_id.id,
                'debit': self.investment_amount,
                'credit': 0.0,
            }),
            (0, 0, {
                'name': '%s - Interest' % base_label,
                'account_id': self.td_type_id.bank_account_id.id,
                'debit': total_interest,
                'credit': 0.0,
            }),
            (0, 0, {
                'name': base_label,
                'account_id': self.td_type_id.interest_account_id.id,
                'debit': 0.0,
                'credit': self.investment_amount + total_interest,
            }),
        ]
        return self._apply_move_vals(move, move_vals)

    def _prepare_move_vals(self, ref, date):
        self.ensure_one()
        return {
            'journal_id': self.td_type_id.journal_id.id,
            'date': date,
            'ref': ref,
            'time_deposit_id': self.id,
        }

    def action_view_journal_entries(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entries',
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.move_ids.ids)],
        }

    def action_open_termination_wizard(self):
        self.ensure_one()
        if self.state != 'active':
            raise UserError('Only Active Time Deposits can be terminated.')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Terminate Time Deposit',
            'res_model': 'time.deposit.termination.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_time_deposit_id': self.id},
        }

    def _submit_termination_request(self, termination_date, reason, comment, termination_type):
        """Store the requested termination (from the wizard) and move to the
        termination-approval stage. No accounting change happens here."""
        self.ensure_one()
        if self.state != 'active':
            raise UserError('Only Active Time Deposits can be terminated.')
        self.write({
            'state': 'submit_terminate',
            'pending_termination_type': termination_type,
            'pending_termination_date': termination_date,
            'pending_termination_reason': reason,
            'pending_termination_comment': comment,
            'termination_submitted_by_id': self.env.user.id,
        })
        type_label = dict(self._fields['pending_termination_type'].selection).get(termination_type)
        self._notify_approvers(
            subject='Time Deposit termination awaiting approval',
            body='%s requested to terminate Time Deposit <b>%s</b> (%s) on %s.'
                 % (self.env.user.name, self.name, type_label, termination_date))

    def action_approve_terminate(self):
        self.ensure_one()
        if self.state != 'submit_terminate':
            raise UserError('This Time Deposit is not awaiting termination approval.')
        self._check_approver_rights()
        self.sudo().write({
            'state': 'approve_terminate',
            'termination_approved_by_id': self.env.user.id,
        })
        self._notify_creator('Termination of Time Deposit %s was approved by %s.'
                             % (self.name, self.env.user.name))

    def action_execute_termination(self):
        self.ensure_one()
        if self.state != 'approve_terminate':
            raise UserError('Termination must be approved before it can be executed.')
        # Execution touches journal entries, so it must be run by a TD User who
        # holds real accounting rights — NOT elevated. An Approver approves the
        # termination but does not execute it, keeping accounting access with
        # whoever legitimately has it (no privilege escalation).
        if not self.env.user.has_group('masa_time_deposit.group_time_deposit_user'):
            raise UserError('Only a Time Deposit User can execute an approved termination.')
        self._apply_termination(
            termination_date=self.pending_termination_date,
            reason=self.pending_termination_reason,
            comment=self.pending_termination_comment,
            termination_type=self.pending_termination_type,
        )

    def _apply_termination(self, termination_date, reason, comment, termination_type):
        """Recalculate interest up to termination_date (with_interest) or drop
        all interest (without_interest), then rebuild the maturity entry.

        with_interest (no reversals — entries are edited/removed directly):
        - Months entirely before termination_date: kept exactly as they are
          (Posted or Draft) — their interest is already earned.
        - The month containing termination_date (partial): recalculated to the
          actual days elapsed and its move edited in place. If the move was
          Posted it is first sent back to Draft, then amended — never reversed.
        - Months entirely after termination_date: Draft moves are deleted;
          a Posted one is only sent back to Draft and left as-is (not reversed).

        without_interest (unchanged behaviour):
        - Every affected month is dropped: Posted moves are reversed (their
          accounting effect must be cancelled, not erased), Draft moves are
          deleted.
        """
        self.ensure_one()
        if self.state not in ('active', 'approve_terminate'):
            raise UserError('Only Active Time Deposits can be terminated.')

        self.termination_date = termination_date
        self.termination_reason = reason
        self.termination_comment = comment
        self.termination_type = termination_type

        base_label = self._base_label()

        untouched_breakdowns = self.monthly_breakdown_ids.filtered(
            lambda b: b.date_to < termination_date
        )
        partial_breakdown = self.monthly_breakdown_ids.filtered(
            lambda b: b.date_from < termination_date <= b.date_to
        )
        future_breakdowns = self.monthly_breakdown_ids - untouched_breakdowns - partial_breakdown

        # Always drop the old maturity entry first; it will be rebuilt at the end.
        old_maturity = self.move_ids.filtered(lambda m: m.ref and 'Maturity' in m.ref)
        old_maturity.filtered(lambda m: m.state == 'posted').button_draft()
        old_maturity.unlink()

        total_interest = 0.0

        notes = []  # chatter lines describing every journal-entry change

        if termination_type == 'with_interest':
            # --- Months fully after termination_date: not earned. ---
            for breakdown in future_breakdowns:
                move = breakdown.move_id
                if move and move.state == 'posted':
                    # Rare: entry already posted. Just send it back to Draft
                    # and leave it (no reversal, no deletion).
                    move.button_draft()
                    notes.append('%s (after termination, posted): set back to Draft.' % (move.ref or ''))
                elif move:
                    notes.append('%s (after termination, draft): deleted.' % (move.ref or ''))
                    move.unlink()
                breakdown.unlink()

            # --- The partial month: recalc to elapsed days, edit in place. ---
            if partial_breakdown:
                new_days = (termination_date - partial_breakdown.date_from).days
                new_interest = self._interest_for_days(new_days)
                new_date_to = termination_date + relativedelta(days=-1)
                move = partial_breakdown.move_id
                was_posted = bool(move) and move.state == 'posted'
                if was_posted:
                    # Draft it first, then amend the same entry — no reversal.
                    move.button_draft()
                period = {'date_from': partial_breakdown.date_from, 'date_to': new_date_to}
                new_move = self._upsert_interest_move(move, base_label, period, new_interest,
                                                      move_date=termination_date)
                partial_breakdown.write({
                    'date_to': new_date_to,
                    'days': new_days,
                    'interest_amount': new_interest,
                    'move_id': new_move.id,
                })
                total_interest += new_interest
                notes.append(
                    '%s (partial month%s): recalculated to %d day(s), amount %s, dated %s.'
                    % (new_move.ref or '', ' — drafted then amended' if was_posted else '',
                       new_days, new_interest, termination_date))

            # --- Months fully before termination_date: kept as-is. ---
            total_interest += sum(untouched_breakdowns.mapped('interest_amount'))
            if untouched_breakdowns:
                notes.append('%d earlier month(s) kept unchanged.' % len(untouched_breakdowns))
        else:
            # without_interest: drop every affected month (reverse if Posted,
            # delete if Draft). No interest is kept.
            dropped = future_breakdowns | partial_breakdown | untouched_breakdowns
            posted_cnt = len(dropped.mapped('move_id').filtered(lambda m: m.state == 'posted'))
            self._drop_breakdown(future_breakdowns, base_label, reversal_date=termination_date)
            if partial_breakdown:
                self._drop_breakdown(partial_breakdown, base_label, reversal_date=termination_date)
            self._drop_breakdown(untouched_breakdowns, base_label, reversal_date=termination_date)
            notes.append('No interest kept: %d posted entry(ies) reversed, the rest deleted.'
                         % posted_cnt)

        self._upsert_maturity_move(self.env['account.move'], base_label, total_interest,
                                   move_date=termination_date)
        self.state = 'terminated'

        term_label = dict(self._fields['termination_type'].selection).get(termination_type,
                                                                          termination_type)
        body = ('<b>Terminated (%s) on %s.</b><br/>Journal entries updated:<ul>%s</ul>'
                'Maturity rebuilt with total interest %s.'
                % (term_label, termination_date,
                   ''.join('<li>%s</li>' % n for n in notes) or '<li>None</li>',
                   total_interest))
        self.message_post(body=body)

    def _drop_breakdown(self, breakdowns, base_label, reversal_date=None):
        """Remove the accounting effect of the given breakdown lines: reverse
        the move if it is Posted, delete it outright if it is still Draft."""
        for breakdown in breakdowns:
            move = breakdown.move_id
            if move:
                if move.state == 'posted':
                    self._reverse_move(move, base_label, reversal_date=reversal_date)
                else:
                    move.unlink()
            breakdown.unlink()

    def _reverse_move(self, move, base_label, reversal_date=None):
        """Post a reversal entry for an already-posted interest move. The
        reversal shows up in the same Time Deposit's Journal Entries list."""
        self.ensure_one()
        reversed_moves = move._reverse_moves(default_values_list=[{
            'ref': 'Reversal - %s' % (move.ref or base_label),
            'time_deposit_id': self.id,
            'date': reversal_date or fields.Date.context_today(self),
        }], cancel=False)
        reversed_moves.action_post()
        return reversed_moves

    def action_check_completed(self):
        """Flips Active TDs to Completed once end_date has passed and the
        maturity entry is posted. Called by the daily cron (on an empty
        recordset, checking every Active TD) and also right after any of the
        TD's moves get posted (on that specific TD, for immediate feedback)."""
        today = fields.Date.context_today(self)
        candidates = self if self else self.search([])
        active_tds = candidates.filtered(lambda td: td.state == 'active' and td.end_date <= today)
        for td in active_tds:
            maturity_move = td.move_ids.filtered(lambda m: m.ref and 'Maturity' in m.ref)
            if maturity_move and all(m.state == 'posted' for m in maturity_move):
                td.state = 'completed'

    def action_reset_to_draft(self):
        """Sends the Time Deposit back to Draft along with every one of its
        journal entries, whatever their current state (Posted or Draft)."""
        if not self.env.user.has_group('masa_time_deposit.group_time_deposit_manager'):
            raise UserError('You are not allowed to reset a Time Deposit to Draft.')
        for td in self:
            if td.state == 'draft':
                raise UserError('This Time Deposit is already in Draft.')
            posted_moves = td.move_ids.filtered(lambda m: m.state == 'posted')
            posted_moves.button_draft()
            td.write({
                'termination_date': False,
                'termination_reason': False,
                'termination_comment': False,
                'termination_type': False,
                'pending_termination_type': False,
                'pending_termination_date': False,
                'pending_termination_reason': False,
                'pending_termination_comment': False,
                'termination_submitted_by_id': False,
                'termination_approved_by_id': False,
                'submitted_by_id': False,
                'approved_by_id': False,
                'approved_date': False,
                'state': 'draft',
            })

    # ------------------------------------------------------------------
    # Notifications (default Odoo emails via message_post)
    # ------------------------------------------------------------------
    def _notify_approvers(self, subject, body):
        """Email every user on the TD Approvers route with the standard Odoo
        document notification (includes the record link)."""
        self.ensure_one()
        partners = self._route_approvers().mapped('partner_id')
        if partners:
            # Posted sudo: an Approver is read-only on the TD but the workflow
            # still needs to record the notification.
            self.sudo().message_post(
                body=body, subject=subject,
                partner_ids=partners.ids,
                message_type='notification',
                subtype_xmlid='mail.mt_comment')

    def _notify_creator(self, body):
        self.ensure_one()
        creator = self.submitted_by_id or self.create_uid
        if creator and creator.partner_id:
            self.sudo().message_post(
                body=body,
                partner_ids=creator.partner_id.ids,
                message_type='notification',
                subtype_xmlid='mail.mt_comment')
