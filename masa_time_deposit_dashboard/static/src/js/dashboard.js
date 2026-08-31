/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { DateTimeInput } from "@web/core/datetime/datetime_input";
import { serializeDate } from "@web/core/l10n/dates";
import { Component, onWillStart, onMounted, onWillUnmount, useRef, useState } from "@odoo/owl";

// luxon is provided as a global by Odoo's web assets (not an ES module).
const { DateTime } = luxon;

const PALETTE = ["#2563eb", "#0ea5e9", "#14b8a6", "#f59e0b", "#ef4444", "#8b5cf6", "#64748b"];
const MAX_BAR = 55; // cap bar thickness so few bars never look oversized
const PERIODS = [
    { key: "today", label: "Today" },
    { key: "week", label: "This Week" },
    { key: "month", label: "This Month" },
    { key: "quarter", label: "This Quarter" },
    { key: "year", label: "This Year" },
    { key: "prev_month", label: "Previous Month" },
    { key: "prev_quarter", label: "Previous Quarter" },
    { key: "prev_year", label: "Previous Year" },
    { key: "custom", label: "Custom" },
];

export class TdDashboard extends Component {
    setup() {
        this.orm = useService("orm");
        this.charts = [];
        this.periods = PERIODS;
        // Reactive state: all filters + fetched data, so KPIs and charts
        // re-render together on every filter change.
        this.state = useState({
            period: "all",
            date_from: false, date_to: false,   // Start Date range (luxon)
            mat_from: false, mat_to: false,      // Maturity (End Date) range
            bank_ids: [],                        // selected td.type ids
            showPeriod: false, showTypes: false, // dropdown toggles
            data: null,
        });
        this.refs = {
            maturities: useRef("maturities"),
            bank: useRef("bank"),
            profit: useRef("profit"),
            status: useRef("status"),
            rate: useRef("rate"),
            collection: useRef("collection"),
        };
        onWillStart(async () => {
            this.state.data = await this._fetch();
        });
        onMounted(() => this.renderCharts());
        onWillUnmount(() => this.charts.forEach((c) => c.destroy()));
    }

    _ser(d) {
        return d ? serializeDate(d) : null;
    }

    _fetch() {
        const s = this.state;
        return this.orm.call("td.dashboard", "get_dashboard_data", [
            this._ser(s.date_from), this._ser(s.date_to),
            s.bank_ids.length ? s.bank_ids : null,
            this._ser(s.mat_from), this._ser(s.mat_to),
        ]);
    }

    async _reload() {
        this.state.data = await this._fetch();
        this.charts.forEach((c) => c.destroy());
        this.charts = [];
        this.renderCharts();
    }

    _range(key) {
        const now = DateTime.now();
        switch (key) {
            case "today": return [now.startOf("day"), now.endOf("day")];
            case "week": return [now.startOf("week"), now.endOf("week")];
            case "month": return [now.startOf("month"), now.endOf("month")];
            case "quarter": return [now.startOf("quarter"), now.endOf("quarter")];
            case "year": return [now.startOf("year"), now.endOf("year")];
            case "prev_month": { const d = now.minus({ months: 1 }); return [d.startOf("month"), d.endOf("month")]; }
            case "prev_quarter": { const d = now.minus({ quarters: 1 }); return [d.startOf("quarter"), d.endOf("quarter")]; }
            case "prev_year": { const d = now.minus({ years: 1 }); return [d.startOf("year"), d.endOf("year")]; }
            default: return [false, false];
        }
    }

    get periodLabel() {
        if (this.state.period === "all") return "All Time";
        const p = PERIODS.find((x) => x.key === this.state.period);
        return p ? p.label : "Custom";
    }

    get bankLabel() {
        const n = this.state.bank_ids.length;
        return n ? `Deposit Type: ${n}` : "Deposit Type: All";
    }

    togglePeriodMenu() { this.state.showPeriod = !this.state.showPeriod; this.state.showTypes = false; }
    toggleTypesMenu() { this.state.showTypes = !this.state.showTypes; this.state.showPeriod = false; }

    selectPeriod(key) {
        this.state.period = key;
        if (key === "custom") { return; } // wait for the custom Apply
        const [f, t] = this._range(key);
        this.state.date_from = f;
        this.state.date_to = t;
        this.state.showPeriod = false;
        this._reload();
    }

    applyCustom() { this.state.showPeriod = false; this._reload(); }

    onFromChange(d) { this.state.date_from = d || false; this.state.period = "custom"; }
    onToChange(d) { this.state.date_to = d || false; this.state.period = "custom"; }
    onMatFromChange(d) { this.state.mat_from = d || false; }
    onMatToChange(d) { this.state.mat_to = d || false; }

    isBankSelected(id) { return this.state.bank_ids.includes(id); }
    toggleBank(id) {
        const arr = this.state.bank_ids;
        const i = arr.indexOf(id);
        if (i >= 0) { arr.splice(i, 1); } else { arr.push(id); }
        this._reload();
    }

    onApply() { this._reload(); }

    onClear() {
        Object.assign(this.state, {
            period: "all", date_from: false, date_to: false,
            mat_from: false, mat_to: false, bank_ids: [],
            showPeriod: false, showTypes: false,
        });
        this._reload();
    }

    fmtMoney(v) {
        v = v || 0;
        const abs = Math.abs(v);
        if (abs >= 1e6) return (v / 1e6).toFixed(2) + "M";
        if (abs >= 1e3) return (v / 1e3).toFixed(1) + "k";
        return v.toFixed(0);
    }

    _make(ref, config) {
        if (!ref.el || !window.Chart) return;
        this.charts.push(new window.Chart(ref.el, config));
    }

    renderCharts() {
        const d = this.state.data;
        if (!d) return;
        const gridColor = "rgba(0,0,0,0.06)";
        const baseOpts = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { color: gridColor } },
                y: { grid: { color: gridColor }, beginAtZero: true },
            },
        };
        // Horizontal bars: value axis is X (beginAtZero), category axis is Y.
        const hbarOpts = {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: "y",
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { color: gridColor }, beginAtZero: true },
                y: { grid: { display: false } },
            },
        };

        // (1) Maturities by month - vertical bars
        this._make(this.refs.maturities, {
            type: "bar",
            data: {
                labels: d.maturities.labels,
                datasets: [{ data: d.maturities.values, backgroundColor: PALETTE[0], borderRadius: 4, maxBarThickness: MAX_BAR }],
            },
            options: baseOpts,
        });

        // (2) Capital by bank - doughnut
        this._make(this.refs.bank, {
            type: "doughnut",
            data: {
                labels: d.capital_by_bank.labels,
                datasets: [{ data: d.capital_by_bank.values, backgroundColor: PALETTE }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "62%",
                plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } },
            },
        });

        // (3) Expected profit by month - line
        this._make(this.refs.profit, {
            type: "line",
            data: {
                labels: d.profit_by_month.labels,
                datasets: [{
                    data: d.profit_by_month.values,
                    borderColor: PALETTE[2],
                    backgroundColor: "rgba(20,184,166,0.15)",
                    tension: 0.3,
                    fill: true,
                    pointRadius: 3,
                }],
            },
            options: baseOpts,
        });

        // (4) Deposits by status - horizontal bars
        this._make(this.refs.status, {
            type: "bar",
            data: {
                labels: d.by_status.labels,
                datasets: [{ data: d.by_status.values, backgroundColor: PALETTE, borderRadius: 4, maxBarThickness: MAX_BAR }],
            },
            options: hbarOpts,
        });

        // (5) Avg rate by bank - horizontal bars
        this._make(this.refs.rate, {
            type: "bar",
            data: {
                labels: d.avg_rate_by_bank.labels,
                datasets: [{ data: d.avg_rate_by_bank.values, backgroundColor: PALETTE, borderRadius: 4, maxBarThickness: MAX_BAR }],
            },
            options: hbarOpts,
        });

        // (6) Collection status - doughnut
        this._make(this.refs.collection, {
            type: "doughnut",
            data: {
                labels: d.collection.labels,
                datasets: [{ data: d.collection.values, backgroundColor: [PALETTE[2], PALETTE[4]] }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "62%",
                plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } },
            },
        });
    }
}

TdDashboard.template = "masa_time_deposit_dashboard.Dashboard";
TdDashboard.components = { DateTimeInput };
registry.category("actions").add("td_dashboard", TdDashboard);
