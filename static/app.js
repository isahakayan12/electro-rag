/* ==========================================================================
   ElectroRAG Engine - Frontend Application Logic
   Vanilla JavaScript with Chart.js, Live Telemetry, Dynamic Dashboards & Auth
   ========================================================================== */

// Hardcoded Demo Credentials
const HARDCODED_AUTH = {
    admin: {
        username: 'admin',
        password: 'grid@admin2026',
        name: 'Rajesh Sharma',
        role: 'Chief Grid Dispatcher & SCADA Admin',
        discom: 'National Power Control Centre (NPCC)',
        badge: 'LEVEL-4 CLEARANCE'
    },
    operator: {
        username: 'operator',
        password: 'powergrid123',
        name: 'Priya Venkatesh',
        role: 'Substation Control Room Engineer',
        discom: 'BESCOM / MSEDCL Central Operations',
        badge: 'OPERATOR LEVEL-2'
    }
};

// Global Application State
const state = {
    auth: {
        isAuthenticated: false,
        currentUser: null,
        token: null
    },
    transformers: [],
    selectedTransformerId: 1,
    selectedDays: 30,
    liveChartType: 'line',
    allEvents: [],
    currentEventFilter: 'all',
    availableDates: [],
    selectedHistoryDate: '',
    selectedDailyTransformerId: 1,
    
    // Dynamic Analytics & Visual Dashboards State
    dynamic: {
        metric: 'kva',               // 'kva', 'kw', 'voltage', 'pf'
        chartType: 'line',           // 'line', 'bar', 'area', 'radar', 'polarArea'
        days: 7,                     // 7, 14, 30
        hours: null,                 // 1, 6, 12, 24, 48 (or null if using days)
        hourFilter: 'all',           // 'all', 'morning', 'solar', 'evening', 'night', 'custom'
        startHour: 0,                // 0 to 23
        endHour: 23,                 // 0 to 23
        diurnalMetric: 'avg_kva',    // 'avg_kva', 'max_kva', 'avg_kw', 'avg_voltage', 'avg_pf'
        activeTransformers: [1, 2, 3, 4, 5],
        isSimulating: false,
        simInterval: null,
        sortCapacity: 'id',          // 'id', 'load', 'util'
        pieTypes: {
            regionalPie: 'doughnut',
            generationPie: 'doughnut',
            incidentPie: 'doughnut',
            loadSharePie: 'doughnut'
        },
        radarTransformer: 'all',
        data: null
    },

    // Chart.js Instances
    charts: {
        loadChart: null,
        voltageChart: null,
        pfChart: null,
        daily24hChart: null,
        dailyComparisonBarChart: null,
        aiStationChart: null,
        dynamicMasterChart: null,
        diurnalHourlyChart: null,
        regionalPieChart: null,
        generationMixPieChart: null,
        incidentPieChart: null,
        loadSharePieChart: null,
        healthRadarChart: null,
        capacityGroupedBarChart: null,
        natRegionalPieChart: null,
        natGreenMixPieChart: null
    }
};

const API_BASE = '';

// Transformer Color Palette
const TRANSFORMER_COLORS = [
    { border: '#00e5ff', bg: 'rgba(0, 229, 255, 0.18)', name: 'BESCOM Bangalore' },
    { border: '#00e676', bg: 'rgba(0, 230, 118, 0.18)', name: 'MSEDCL Pune' },
    { border: '#ffb300', bg: 'rgba(255, 179, 0, 0.18)', name: 'BSES Delhi' },
    { border: '#ff1744', bg: 'rgba(255, 23, 68, 0.18)', name: 'TANGEDCO Chennai' },
    { border: '#b388ff', bg: 'rgba(179, 136, 255, 0.18)', name: 'UPPCL Noida' }
];

// DOM Elements Cache
const el = {
    // Auth & Session
    loginOverlay: document.getElementById('login-overlay'),
    loginForm: document.getElementById('login-form'),
    loginUsername: document.getElementById('login-username'),
    loginPassword: document.getElementById('login-password'),
    togglePasswordBtn: document.getElementById('toggle-password-btn'),
    autofillAdminBtn: document.getElementById('autofill-admin-btn'),
    autofillOperatorBtn: document.getElementById('autofill-operator-btn'),
    rememberMe: document.getElementById('remember-me'),
    currentClearanceTag: document.getElementById('current-clearance-tag'),
    userSessionBadge: document.getElementById('user-session-badge'),
    userDisplayName: document.getElementById('user-display-name'),
    userDisplayRole: document.getElementById('user-display-role'),
    logoutBtn: document.getElementById('logout-btn'),

    // Ticker
    tickerFreq: document.getElementById('ticker-freq'),
    tickerDemand: document.getElementById('ticker-demand'),
    tickerGw: document.getElementById('ticker-gw'),
    tickerRe: document.getElementById('ticker-re'),
    tickerReMw: document.getElementById('ticker-re-mw'),
    tickerStatus: document.getElementById('ticker-status'),

    // Navigation & Views
    navTabs: document.querySelectorAll('.nav-tab'),
    views: {
        'view-live': document.getElementById('view-live'),
        'view-dynamic': document.getElementById('view-dynamic'),
        'view-history': document.getElementById('view-history'),
        'view-national': document.getElementById('view-national')
    },

    // Live Monitoring Elements
    transformerCardsContainer: document.getElementById('transformer-cards-container'),
    transformerSelect: document.getElementById('transformer-select'),
    timeWindowSelect: document.getElementById('time-window-select'),
    chartMainTitle: document.getElementById('chart-main-title'),
    trippedCountBadge: document.getElementById('tripped-count-badge'),
    kpiOverloads7d: document.getElementById('kpi-overloads-7d'),
    kpiTopLine: document.getElementById('kpi-top-line'),
    kpiTopLineCount: document.getElementById('kpi-top-line-count'),
    kpiAvgPf: document.getElementById('kpi-avg-pf'),
    currentVVal: document.getElementById('current-v-val'),
    currentPfVal: document.getElementById('current-pf-val'),
    eventFilterContainer: document.getElementById('event-filter-container'),
    eventsTbody: document.getElementById('events-tbody'),
    eventsCountDisplay: document.getElementById('events-count-display'),

    // RAG Engine Elements
    queryInput: document.getElementById('query-input'),
    submitQueryBtn: document.getElementById('submit-query-btn'),
    aiIdleState: document.getElementById('ai-idle-state'),
    aiLoadingState: document.getElementById('ai-loading-state'),
    aiResultBox: document.getElementById('ai-result-box'),
    aiAnswerText: document.getElementById('ai-answer-text'),
    aiStationCard: document.getElementById('ai-station-card'),
    aiStationName: document.getElementById('ai-station-name'),
    aiStationSub: document.getElementById('ai-station-sub'),
    aiStationStatusBadge: document.getElementById('ai-station-status-badge'),
    aiStationFocusBtn: document.getElementById('ai-station-focus-btn'),
    aiStatRating: document.getElementById('ai-stat-rating'),
    aiStatCurrent: document.getElementById('ai-stat-current'),
    aiStatPeak: document.getElementById('ai-stat-peak'),
    aiStatUtil: document.getElementById('ai-stat-util'),
    sqlQueryDisplay: document.getElementById('sql-query-display'),
    sourcesContainer: document.getElementById('sources-container'),
    refreshAllBtn: document.getElementById('refresh-all-btn'),
    toastContainer: document.getElementById('toast-container'),

    // Dynamic Visual Analytics View
    dynamicSimToggle: document.getElementById('dynamic-sim-toggle'),
    simToggleText: document.getElementById('sim-toggle-text'),
    dynamicHorizonContainer: document.getElementById('dynamic-horizon-container'),
    dynamicHourShiftPills: document.getElementById('dynamic-hour-shift-pills'),
    hourRangeDisplay: document.getElementById('hour-range-display'),
    hourStartInput: document.getElementById('hour-start-input'),
    hourStartSlider: document.getElementById('hour-start-slider'),
    hourEndInput: document.getElementById('hour-end-input'),
    hourEndSlider: document.getElementById('hour-end-slider'),
    exportChartPngBtn: document.getElementById('export-chart-png-btn'),
    exportGridCsvBtn: document.getElementById('export-grid-csv-btn'),
    dynamicMasterTitle: document.getElementById('dynamic-master-title'),
    dynamicMasterSubtitle: document.getElementById('dynamic-master-subtitle'),
    dynamicMetricPills: document.getElementById('dynamic-metric-pills'),
    dynamicChartTypePills: document.getElementById('dynamic-chart-type-pills'),
    dynamicTransformerToggles: document.getElementById('dynamic-transformer-toggles'),
    diurnalMetricPills: document.getElementById('diurnal-metric-pills'),
    diurnalHeatmapTbody: document.getElementById('diurnal-heatmap-tbody'),
    diurnalPeakHour: document.getElementById('diurnal-peak-hour'),
    diurnalSolarWindow: document.getElementById('diurnal-solar-window'),
    diurnalLowHour: document.getElementById('diurnal-low-hour'),
    diurnalHighestDt: document.getElementById('diurnal-highest-dt'),
    radarTransformerSelect: document.getElementById('radar-transformer-select'),
    regionalPieFooter: document.getElementById('regional-pie-footer'),
    generationPieFooter: document.getElementById('generation-pie-footer'),
    incidentPieFooter: document.getElementById('incident-pie-footer'),
    loadSharePieFooter: document.getElementById('load-share-pie-footer'),

    // 30-Day Day-by-Day View
    daySelectDropdown: document.getElementById('day-select-dropdown'),
    timelineSlider: document.getElementById('timeline-range-slider'),
    sliderStartDate: document.getElementById('slider-start-date'),
    sliderCurrentDate: document.getElementById('slider-current-date'),
    sliderEndDate: document.getElementById('slider-end-date'),
    prevDayBtn: document.getElementById('prev-day-btn'),
    nextDayBtn: document.getElementById('next-day-btn'),
    dailyKpiEnergy: document.getElementById('daily-kpi-energy'),
    dailyKpiMwh: document.getElementById('daily-kpi-mwh'),
    dailyKpiPeak: document.getElementById('daily-kpi-peak'),
    dailyKpiPeakSource: document.getElementById('daily-kpi-peak-source'),
    dailyKpiAlerts: document.getElementById('daily-kpi-alerts'),
    dailyKpiAlertsSub: document.getElementById('daily-kpi-alerts-sub'),
    dailyKpiLogs: document.getElementById('daily-kpi-logs'),
    dailyKpiLogsSub: document.getElementById('daily-kpi-logs-sub'),
    dailyChartTitle: document.getElementById('daily-chart-title'),
    dailyTransformerSelect: document.getElementById('daily-transformer-select'),
    dailyBriefingContainer: document.getElementById('daily-briefing-container'),

    // National Grid View
    wrDemandVal: document.getElementById('wr-demand-val'),
    nrDemandVal: document.getElementById('nr-demand-val'),
    srDemandVal: document.getElementById('sr-demand-val'),
    erDemandVal: document.getElementById('er-demand-val'),
    nerDemandVal: document.getElementById('ner-demand-val'),
    natTotalDemand: document.getElementById('nat-total-demand'),
    natTotalRe: document.getElementById('nat-total-re')
};

// --- Initialization ---
document.addEventListener('DOMContentLoaded', async () => {
    setupAuth();
    setupEventListeners();
});

// =============================================================================
// AUTHENTICATION & LOGIN MANAGEMENT
// =============================================================================

function setupAuth() {
    // 1. Check for stored session in localStorage or sessionStorage
    const savedUser = localStorage.getItem('scada_auth_user') || sessionStorage.getItem('scada_auth_user');
    
    if (savedUser) {
        try {
            const userObj = JSON.parse(savedUser);
            setAuthenticated(userObj, false);
            return;
        } catch (e) {
            localStorage.removeItem('scada_auth_user');
            sessionStorage.removeItem('scada_auth_user');
        }
    }

    // 2. Default: show login overlay with pre-filled Admin credentials
    showLoginScreen();
    applyAutofillProfile('admin');
}

function showLoginScreen() {
    if (el.loginOverlay) {
        el.loginOverlay.classList.remove('fade-out');
        el.loginOverlay.style.display = 'flex';
    }
}

function applyAutofillProfile(profileKey) {
    const creds = HARDCODED_AUTH[profileKey] || HARDCODED_AUTH['admin'];
    
    if (el.loginUsername) el.loginUsername.value = creds.username;
    if (el.loginPassword) el.loginPassword.value = creds.password;
    if (el.currentClearanceTag) el.currentClearanceTag.textContent = creds.badge;

    if (profileKey === 'admin') {
        if (el.autofillAdminBtn) el.autofillAdminBtn.classList.add('active');
        if (el.autofillOperatorBtn) el.autofillOperatorBtn.classList.remove('active');
    } else {
        if (el.autofillOperatorBtn) el.autofillOperatorBtn.classList.add('active');
        if (el.autofillAdminBtn) el.autofillAdminBtn.classList.remove('active');
    }
}

function setAuthenticated(user, showToastFlag = true) {
    state.auth.isAuthenticated = true;
    state.auth.currentUser = user;

    // Update Header Profile Badge
    if (el.userDisplayName) el.userDisplayName.textContent = user.name || user.username;
    if (el.userDisplayRole) el.userDisplayRole.textContent = user.role || 'SCADA Operator';

    // Hide Login Overlay with smooth fade-out animation
    if (el.loginOverlay) {
        el.loginOverlay.classList.add('fade-out');
        setTimeout(() => {
            el.loginOverlay.style.display = 'none';
        }, 360);
    }

    if (showToastFlag) {
        showToast(`⚡ Welcome, ${user.name}! SCADA Session Authorized (${user.badge || 'Level-4'}).`, 'success');
    }

    // Load full dashboard data & start live ticker
    loadInitialData();
    startLiveGridTicker();
}

function handleLogout() {
    state.auth.isAuthenticated = false;
    state.auth.currentUser = null;
    state.auth.token = null;

    localStorage.removeItem('scada_auth_user');
    sessionStorage.removeItem('scada_auth_user');

    showToast('🚪 Logged out of DISCOM SCADA Control Session.', 'info');
    showLoginScreen();
    applyAutofillProfile('admin');
}

async function handleLoginSubmit(e) {
    if (e) e.preventDefault();

    const username = el.loginUsername.value.trim();
    const password = el.loginPassword.value.trim();
    const remember = el.rememberMe ? el.rememberMe.checked : true;

    if (!username || !password) {
        showToast('Please enter both username and password.', 'error');
        return;
    }

    // 1. Verify against hardcoded auth
    const matchedUser = HARDCODED_AUTH[username];
    if (matchedUser && matchedUser.password === password) {
        const userObj = {
            username: matchedUser.username,
            name: matchedUser.name,
            role: matchedUser.role,
            discom: matchedUser.discom,
            badge: matchedUser.badge
        };

        if (remember) {
            localStorage.setItem('scada_auth_user', JSON.stringify(userObj));
        } else {
            sessionStorage.setItem('scada_auth_user', JSON.stringify(userObj));
        }

        setAuthenticated(userObj, true);
        return;
    }

    // 2. Alternatively check server endpoint
    try {
        const res = await fetch(`${API_BASE}/api/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        const data = await res.json();
        if (res.ok && data.success) {
            if (remember) {
                localStorage.setItem('scada_auth_user', JSON.stringify(data.user));
            } else {
                sessionStorage.setItem('scada_auth_user', JSON.stringify(data.user));
            }
            setAuthenticated(data.user, true);
        } else {
            showToast(data.error || 'Authentication failed: Invalid credentials.', 'error');
        }
    } catch (err) {
        showToast('Invalid SCADA operator credentials. Use the 1-click auto-fill buttons above.', 'error');
    }
}

// =============================================================================
// DOM EVENT LISTENERS SETUP
// =============================================================================

function setupEventListeners() {
    // 1. Auth Form & Buttons
    if (el.loginForm) {
        el.loginForm.addEventListener('submit', handleLoginSubmit);
    }

    if (el.autofillAdminBtn) {
        el.autofillAdminBtn.addEventListener('click', () => applyAutofillProfile('admin'));
    }

    if (el.autofillOperatorBtn) {
        el.autofillOperatorBtn.addEventListener('click', () => applyAutofillProfile('operator'));
    }

    if (el.togglePasswordBtn) {
        el.togglePasswordBtn.addEventListener('click', () => {
            if (el.loginPassword.type === 'password') {
                el.loginPassword.type = 'text';
                el.togglePasswordBtn.textContent = '🔒';
            } else {
                el.loginPassword.type = 'password';
                el.togglePasswordBtn.textContent = '👁️';
            }
        });
    }

    if (el.logoutBtn) {
        el.logoutBtn.addEventListener('click', handleLogout);
    }

    // 2. Top Navigation Tabs
    el.navTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            el.navTabs.forEach(t => t.classList.remove('active'));
            Object.values(el.views).forEach(v => {
                if (v) v.classList.add('hidden');
            });

            tab.classList.add('active');
            const targetView = tab.dataset.view;
            if (el.views[targetView]) {
                el.views[targetView].classList.remove('hidden');
            }

            // Trigger view-specific loads
            if (targetView === 'view-dynamic') {
                loadDynamicDashboardData();
            } else if (targetView === 'view-history' && state.availableDates.length > 0) {
                loadDailyHistoricalData(state.selectedHistoryDate);
            }
        });
    });

    // 3. Live View: Mini Chart Type Switcher
    const livePills = document.querySelectorAll('#live-chart-type-pills .mini-pill');
    livePills.forEach(pill => {
        pill.addEventListener('click', () => {
            livePills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            state.liveChartType = pill.dataset.type;
            updateLiveLoadChart();
        });
    });

    // 4. Live View: Transformer select
    if (el.transformerSelect) {
        el.transformerSelect.addEventListener('change', (e) => {
            state.selectedTransformerId = parseInt(e.target.value, 10);
            updateLiveLoadChart();
        });
    }

    // 5. Live View: Time window select
    if (el.timeWindowSelect) {
        el.timeWindowSelect.addEventListener('change', (e) => {
            state.selectedDays = parseInt(e.target.value, 10);
            updateLiveLoadChart();
        });
    }

    // 6. Global refresh
    if (el.refreshAllBtn) {
        el.refreshAllBtn.addEventListener('click', async () => {
            showToast('Refreshing grid telemetry and analytics...', 'info');
            await loadInitialData();
            if (el.views['view-dynamic'] && !el.views['view-dynamic'].classList.contains('hidden')) {
                await loadDynamicDashboardData();
            }
        });
    }

    // 7. Live View: Event filter pills
    if (el.eventFilterContainer) {
        el.eventFilterContainer.addEventListener('click', (e) => {
            if (e.target.classList.contains('filter-pill')) {
                document.querySelectorAll('.filter-pill').forEach(btn => btn.classList.remove('active'));
                e.target.classList.add('active');
                state.currentEventFilter = e.target.dataset.filter;
                renderEventsTable();
            }
        });
    }

    // 8. Live View: Sample question chips
    document.querySelectorAll('.chip').forEach(chip => {
        chip.addEventListener('click', () => {
            if (el.queryInput) {
                el.queryInput.value = chip.dataset.question;
                submitAIQuery();
            }
        });
    });

    // 9. AI query submit
    if (el.submitQueryBtn) {
        el.submitQueryBtn.addEventListener('click', submitAIQuery);
    }
    if (el.queryInput) {
        el.queryInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') submitAIQuery();
        });
    }

    // 10. AI Transparency Tab Switching
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            btn.classList.add('active');
            const target = document.getElementById(btn.dataset.tab);
            if (target) target.classList.add('active');
        });
    });

    // =========================================================================
    // Dynamic Dashboard Event Listeners
    // =========================================================================

    // Metric Switcher Pills
    if (el.dynamicMetricPills) {
        el.dynamicMetricPills.addEventListener('click', (e) => {
            const btn = e.target.closest('.metric-pill');
            if (!btn) return;
            el.dynamicMetricPills.querySelectorAll('.metric-pill').forEach(p => p.classList.remove('active'));
            btn.classList.add('active');
            state.dynamic.metric = btn.dataset.metric;
            renderDynamicMasterChart();
        });
    }

    // Chart Type Switcher Pills
    if (el.dynamicChartTypePills) {
        el.dynamicChartTypePills.addEventListener('click', (e) => {
            const btn = e.target.closest('.type-pill');
            if (!btn) return;
            el.dynamicChartTypePills.querySelectorAll('.type-pill').forEach(p => p.classList.remove('active'));
            btn.classList.add('active');
            state.dynamic.chartType = btn.dataset.type;
            renderDynamicMasterChart();
        });
    }

    // Horizon Selector Pills (Supports both Hours and Days)
    if (el.dynamicHorizonContainer) {
        el.dynamicHorizonContainer.addEventListener('click', (e) => {
            const btn = e.target.closest('.horizon-pill');
            if (!btn) return;
            el.dynamicHorizonContainer.querySelectorAll('.horizon-pill').forEach(p => p.classList.remove('active'));
            btn.classList.add('active');

            if (btn.dataset.hours) {
                state.dynamic.hours = parseInt(btn.dataset.hours, 10);
                state.dynamic.days = null;
            } else if (btn.dataset.days) {
                state.dynamic.days = parseInt(btn.dataset.days, 10);
                state.dynamic.hours = null;
            }
            loadDynamicDashboardData();
        });
    }

    // Hour-of-Day Shift Filter Pills
    if (el.dynamicHourShiftPills) {
        el.dynamicHourShiftPills.addEventListener('click', (e) => {
            const btn = e.target.closest('.hour-pill');
            if (!btn) return;
            el.dynamicHourShiftPills.querySelectorAll('.hour-pill').forEach(p => p.classList.remove('active'));
            btn.classList.add('active');

            const filter = btn.dataset.filter;
            state.dynamic.hourFilter = filter;

            if (filter === 'all') {
                state.dynamic.startHour = 0;
                state.dynamic.endHour = 23;
            } else if (btn.dataset.start !== undefined && btn.dataset.end !== undefined) {
                state.dynamic.startHour = parseInt(btn.dataset.start, 10);
                state.dynamic.endHour = parseInt(btn.dataset.end, 10);
            }

            syncHourSliderUI();
            loadDynamicDashboardData();
        });
    }

    // Interactive Hour Range Sliders & Inputs
    function updateHourRangeFromSliders() {
        let s = parseInt(el.hourStartSlider.value, 10);
        let e = parseInt(el.hourEndSlider.value, 10);

        state.dynamic.startHour = s;
        state.dynamic.endHour = e;
        state.dynamic.hourFilter = 'custom';

        if (el.dynamicHourShiftPills) {
            el.dynamicHourShiftPills.querySelectorAll('.hour-pill').forEach(p => {
                if (p.dataset.filter === 'custom') p.classList.add('active');
                else p.classList.remove('active');
            });
        }

        syncHourSliderUI();
        loadDynamicDashboardData();
    }

    if (el.hourStartSlider && el.hourEndSlider) {
        el.hourStartSlider.addEventListener('input', updateHourRangeFromSliders);
        el.hourEndSlider.addEventListener('input', updateHourRangeFromSliders);
    }

    if (el.hourStartInput && el.hourEndInput) {
        el.hourStartInput.addEventListener('change', () => {
            let val = Math.max(0, Math.min(23, parseInt(el.hourStartInput.value, 10) || 0));
            el.hourStartSlider.value = val;
            updateHourRangeFromSliders();
        });
        el.hourEndInput.addEventListener('change', () => {
            let val = Math.max(0, Math.min(23, parseInt(el.hourEndInput.value, 10) || 23));
            el.hourEndSlider.value = val;
            updateHourRangeFromSliders();
        });
    }

    // Diurnal Metric Selector Pills
    if (el.diurnalMetricPills) {
        el.diurnalMetricPills.addEventListener('click', (e) => {
            const btn = e.target.closest('.metric-pill');
            if (!btn) return;
            el.diurnalMetricPills.querySelectorAll('.metric-pill').forEach(p => p.classList.remove('active'));
            btn.classList.add('active');
            state.dynamic.diurnalMetric = btn.dataset.metric;
            renderDynamicDiurnalHourly();
        });
    }

    // Live Auto-Stream Simulation Toggle
    if (el.dynamicSimToggle) {
        el.dynamicSimToggle.addEventListener('click', toggleLiveSimulation);
    }

    // Export PNG
    if (el.exportChartPngBtn) {
        el.exportChartPngBtn.addEventListener('click', exportChartAsPNG);
    }

    // Export CSV
    if (el.exportGridCsvBtn) {
        el.exportGridCsvBtn.addEventListener('click', exportGridDataAsCSV);
    }

    // Pie Chart Type Toggles (Doughnut vs Pie vs Polar Area)
    document.querySelectorAll('.card-type-toggle .btn-icon-toggle').forEach(btn => {
        btn.addEventListener('click', () => {
            const parentToggle = btn.closest('.card-type-toggle');
            parentToggle.querySelectorAll('.btn-icon-toggle').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const chartKey = btn.dataset.chart;
            const newType = btn.dataset.type;
            state.dynamic.pieTypes[chartKey] = newType;
            renderDynamicPieCharts();
        });
    });

    // Radar Transformer Select
    if (el.radarTransformerSelect) {
        el.radarTransformerSelect.addEventListener('change', (e) => {
            state.dynamic.radarTransformer = e.target.value;
            renderHealthRadarChart();
        });
    }

    // Capacity Sort Controls
    document.querySelectorAll('.chart-sort-controls .sort-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.chart-sort-controls .sort-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            state.dynamic.sortCapacity = btn.dataset.sort;
            renderCapacityGroupedBarChart();
        });
    });

    // =========================================================================
    // 30-Day Explorer Event Listeners
    // =========================================================================
    if (el.daySelectDropdown) {
        el.daySelectDropdown.addEventListener('change', (e) => {
            state.selectedHistoryDate = e.target.value;
            syncSliderWithDropdown();
            loadDailyHistoricalData(state.selectedHistoryDate);
        });
    }

    if (el.timelineSlider) {
        el.timelineSlider.addEventListener('input', (e) => {
            const idx = parseInt(e.target.value, 10);
            if (idx >= 0 && idx < state.availableDates.length) {
                state.selectedHistoryDate = state.availableDates[idx];
                el.daySelectDropdown.value = state.selectedHistoryDate;
                el.sliderCurrentDate.textContent = state.selectedHistoryDate;
                loadDailyHistoricalData(state.selectedHistoryDate);
            }
        });
    }

    if (el.prevDayBtn) {
        el.prevDayBtn.addEventListener('click', () => {
            const curIdx = state.availableDates.indexOf(state.selectedHistoryDate);
            if (curIdx > 0) {
                state.selectedHistoryDate = state.availableDates[curIdx - 1];
                el.daySelectDropdown.value = state.selectedHistoryDate;
                syncSliderWithDropdown();
                loadDailyHistoricalData(state.selectedHistoryDate);
            }
        });
    }

    if (el.nextDayBtn) {
        el.nextDayBtn.addEventListener('click', () => {
            const curIdx = state.availableDates.indexOf(state.selectedHistoryDate);
            if (curIdx < state.availableDates.length - 1) {
                state.selectedHistoryDate = state.availableDates[curIdx + 1];
                el.daySelectDropdown.value = state.selectedHistoryDate;
                syncSliderWithDropdown();
                loadDailyHistoricalData(state.selectedHistoryDate);
            }
        });
    }

    if (el.dailyTransformerSelect) {
        el.dailyTransformerSelect.addEventListener('change', (e) => {
            state.selectedDailyTransformerId = parseInt(e.target.value, 10);
            loadDailyHistoricalData(state.selectedHistoryDate);
        });
    }
}

// --- Data Fetching & Setup ---
async function loadInitialData() {
    try {
        await Promise.all([
            fetchTransformers(),
            fetchEvents(),
            fetchAvailableHistoryDates(),
            pollNationalGridLive()
        ]);
        await updateLiveLoadChart();
    } catch (error) {
        console.error('Error loading initial data:', error);
        showToast('Error loading grid data.', 'error');
    }
}

async function fetchTransformers() {
    const res = await fetch(`${API_BASE}/transformers`);
    if (!res.ok) throw new Error('Failed to fetch transformers');
    const data = await res.json();
    state.transformers = data.transformers || [];
    renderTransformerCards();
    populateTransformerSelects();
    populateDynamicTransformerToggles();
}

async function fetchEvents() {
    const res = await fetch(`${API_BASE}/events?limit=100`);
    if (!res.ok) throw new Error('Failed to fetch events');
    const data = await res.json();
    state.allEvents = data.events || [];
    renderEventsTable();
    updateKPIs();
}

async function fetchAvailableHistoryDates() {
    try {
        const res = await fetch(`${API_BASE}/api/history/dates`);
        if (!res.ok) return;
        const data = await res.json();
        state.availableDates = data.dates || [];

        if (state.availableDates.length > 0 && el.daySelectDropdown) {
            el.daySelectDropdown.innerHTML = '';
            state.availableDates.forEach((d, idx) => {
                const opt = document.createElement('option');
                opt.value = d;
                const isLatest = (idx === state.availableDates.length - 1);
                opt.textContent = isLatest ? `📅 ${d} (Today / Live)` : `📅 ${d}`;
                el.daySelectDropdown.appendChild(opt);
            });

            // Set default date to most recent (Today)
            state.selectedHistoryDate = state.availableDates[state.availableDates.length - 1];
            el.daySelectDropdown.value = state.selectedHistoryDate;

            // Setup slider range
            if (el.timelineSlider) {
                el.timelineSlider.max = state.availableDates.length - 1;
                el.timelineSlider.value = state.availableDates.length - 1;
                el.sliderStartDate.textContent = `Day 1: ${state.availableDates[0]}`;
                el.sliderEndDate.textContent = `Today: ${state.availableDates[state.availableDates.length - 1]}`;
                el.sliderCurrentDate.textContent = state.selectedHistoryDate;
            }
        }
    } catch (err) {
        console.error('Error loading dates:', err);
    }
}

function syncSliderWithDropdown() {
    const idx = state.availableDates.indexOf(state.selectedHistoryDate);
    if (idx !== -1 && el.timelineSlider) {
        el.timelineSlider.value = idx;
        el.sliderCurrentDate.textContent = state.selectedHistoryDate;
    }
}

function populateTransformerSelects() {
    if (!el.transformerSelect || !el.dailyTransformerSelect) return;
    const curVal = el.transformerSelect.value;
    el.transformerSelect.innerHTML = '';
    el.dailyTransformerSelect.innerHTML = '';
    
    if (el.radarTransformerSelect) {
        el.radarTransformerSelect.innerHTML = '<option value="all">Compare All 5 DISCOMs</option>';
    }

    state.transformers.forEach(t => {
        const opt1 = document.createElement('option');
        opt1.value = t.transformer_id;
        opt1.textContent = `${t.name} (${t.line_id})`;
        el.transformerSelect.appendChild(opt1);

        const opt2 = document.createElement('option');
        opt2.value = t.transformer_id;
        opt2.textContent = `${t.name} (${t.line_id})`;
        el.dailyTransformerSelect.appendChild(opt2);

        if (el.radarTransformerSelect) {
            const opt3 = document.createElement('option');
            opt3.value = t.transformer_id;
            opt3.textContent = t.name;
            el.radarTransformerSelect.appendChild(opt3);
        }
    });

    if (curVal && state.transformers.some(t => t.transformer_id == curVal)) {
        el.transformerSelect.value = curVal;
        el.dailyTransformerSelect.value = curVal;
    } else if (state.transformers.length > 0) {
        el.transformerSelect.value = state.transformers[0].transformer_id;
        el.dailyTransformerSelect.value = state.transformers[0].transformer_id;
        state.selectedTransformerId = state.transformers[0].transformer_id;
        state.selectedDailyTransformerId = state.transformers[0].transformer_id;
    }
}

function populateDynamicTransformerToggles() {
    if (!el.dynamicTransformerToggles) return;
    el.dynamicTransformerToggles.innerHTML = '';

    state.transformers.forEach((t, idx) => {
        const color = TRANSFORMER_COLORS[idx % TRANSFORMER_COLORS.length];
        const isChecked = state.dynamic.activeTransformers.includes(t.transformer_id);

        const pill = document.createElement('div');
        pill.className = `t-filter-pill ${isChecked ? 'active' : ''}`;
        pill.dataset.id = t.transformer_id;
        if (isChecked) {
            pill.style.borderColor = color.border;
            pill.style.background = color.bg;
        }

        pill.innerHTML = `
            <span class="t-filter-dot" style="background: ${color.border}"></span>
            <span>${t.name}</span>
        `;

        pill.addEventListener('click', () => {
            const tId = t.transformer_id;
            const index = state.dynamic.activeTransformers.indexOf(tId);
            if (index > -1) {
                if (state.dynamic.activeTransformers.length === 1) {
                    showToast('At least one transformer must remain selected.', 'info');
                    return;
                }
                state.dynamic.activeTransformers.splice(index, 1);
                pill.classList.remove('active');
                pill.style.borderColor = '';
                pill.style.background = '';
            } else {
                state.dynamic.activeTransformers.push(tId);
                pill.classList.add('active');
                pill.style.borderColor = color.border;
                pill.style.background = color.bg;
            }
            renderDynamicMasterChart();
        });

        el.dynamicTransformerToggles.appendChild(pill);
    });
}

// --- Live Indian National Grid Ticker & Feeds ---
async function pollNationalGridLive() {
    try {
        const res = await fetch(`${API_BASE}/api/live-grid`);
        if (!res.ok) return;
        const data = await res.json();

        // Update Ticker
        if (el.tickerFreq) el.tickerFreq.textContent = `${data.national_frequency_hz.toFixed(2)} Hz`;
        if (el.tickerDemand) el.tickerDemand.textContent = `${data.all_india_demand_mw.toLocaleString()} MW`;
        if (el.tickerGw) el.tickerGw.textContent = `${data.all_india_demand_gw.toFixed(1)} GW`;
        if (el.tickerRe) el.tickerRe.textContent = `${data.renewable_energy.re_share_pct.toFixed(1)}%`;
        if (el.tickerReMw) el.tickerReMw.textContent = `${data.renewable_energy.total_re_mw.toLocaleString()} MW`;

        // Update National Grid View
        if (el.wrDemandVal) {
            el.wrDemandVal.textContent = `${data.regions.western_region_mw.toLocaleString()} MW`;
            el.nrDemandVal.textContent = `${data.regions.northern_region_mw.toLocaleString()} MW`;
            el.srDemandVal.textContent = `${data.regions.southern_region_mw.toLocaleString()} MW`;
            el.erDemandVal.textContent = `${data.regions.eastern_region_mw.toLocaleString()} MW`;
            el.nerDemandVal.textContent = `${data.regions.north_eastern_region_mw.toLocaleString()} MW`;
            el.natTotalDemand.textContent = `${data.all_india_demand_mw.toLocaleString()} MW (${data.all_india_demand_gw} GW)`;
            el.natTotalRe.textContent = `${data.renewable_energy.total_re_mw.toLocaleString()} MW (${data.renewable_energy.re_share_pct}% Share)`;
            
            // Render National View Pie Charts
            renderNationalPieCharts(data);
        }

        // Keep dynamic pie charts fresh with national data
        if (el.views['view-dynamic'] && !el.views['view-dynamic'].classList.contains('hidden')) {
            renderDynamicPieCharts(data);
        }
    } catch (err) {
        console.error('Error polling live grid:', err);
    }
}

function startLiveGridTicker() {
    setInterval(pollNationalGridLive, 6000);
}

// --- Render Transformer Status Cards ---
function renderTransformerCards() {
    if (!el.transformerCardsContainer) return;
    el.transformerCardsContainer.innerHTML = '';
    let trippedCount = 0;

    state.transformers.forEach(t => {
        const isTripped = t.current_status === 'Tripped';
        const isWarning = t.current_status === 'Near Capacity';
        if (isTripped) trippedCount++;

        let badgeClass = 'normal';
        let icon = '🟢';
        if (isWarning) { badgeClass = 'warning'; icon = '🟡'; }
        if (isTripped) { badgeClass = 'tripped'; icon = '🔴'; }

        const card = document.createElement('div');
        card.className = `t-card ${isTripped ? 'tripped' : ''}`;
        card.id = `transformer-card-${t.transformer_id}`;

        card.innerHTML = `
            <div class="t-card-top">
                <div>
                    <h4 class="t-card-name">${t.name}</h4>
                    <span class="t-card-line">${t.line_id}</span>
                </div>
                <span class="status-badge ${badgeClass}">${icon} ${t.current_status}</span>
            </div>
            <div class="t-card-details">
                <div class="t-card-location" title="${t.location}">📍 ${t.location}</div>
                <div>⚡ <strong>${t.rated_kva} kVA</strong> Nameplate Rating</div>
            </div>
            ${isTripped ? `
                <button class="btn-reset-action" onclick="handleResetTransformer(${t.transformer_id}, '${t.name}')">
                    ⚡ Reset Breaker
                </button>
            ` : ''}
        `;

        el.transformerCardsContainer.appendChild(card);
    });

    if (el.trippedCountBadge) {
        el.trippedCountBadge.textContent = `${trippedCount} Tripped Unit${trippedCount === 1 ? '' : 's'}`;
    }
}

// --- Reset Action ---
async function handleResetTransformer(transformerId, transformerName) {
    try {
        const res = await fetch(`${API_BASE}/events/reset/${transformerId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ notes: `Manual operator reset from Web UI for ${transformerName}` })
        });

        if (!res.ok) throw new Error('Reset failed');
        showToast(`Reset logged for ${transformerName}! Status is now Normal.`, 'success');
        await loadInitialData();
    } catch (error) {
        showToast(`Failed to reset: ${error.message}`, 'error');
    }
}
window.handleResetTransformer = handleResetTransformer;

// --- KPI Updates ---
function updateKPIs() {
    const oneWeekAgo = new Date();
    oneWeekAgo.setDate(oneWeekAgo.getDate() - 7);

    const recentOverloads = state.allEvents.filter(e => 
        e.event_type === 'overload' && new Date(e.timestamp) >= oneWeekAgo
    );
    if (el.kpiOverloads7d) el.kpiOverloads7d.textContent = recentOverloads.length;

    const tripCounts = {};
    state.allEvents.filter(e => e.event_type === 'auto_trip').forEach(e => {
        tripCounts[e.line_id] = (tripCounts[e.line_id] || 0) + 1;
    });

    let topTripLine = 'None';
    let topTripMax = 0;
    for (const [line, count] of Object.entries(tripCounts)) {
        if (count > topTripMax) {
            topTripMax = count;
            topTripLine = line;
        }
    }

    if (el.kpiTopLine) el.kpiTopLine.textContent = topTripLine;
    if (el.kpiTopLineCount) el.kpiTopLineCount.textContent = topTripMax > 0 ? `${topTripMax} auto-trips logged` : 'No trips logged';
}

// =============================================================================
// VIEW 1: LIVE LOAD CHART (With Dynamic Chart-Type Switching)
// =============================================================================
async function updateLiveLoadChart() {
    const selectedT = state.transformers.find(t => t.transformer_id === state.selectedTransformerId);
    if (!selectedT) return;

    if (el.chartMainTitle) el.chartMainTitle.textContent = `📈 Load Profile: ${selectedT.name}`;

    const endDate = new Date();
    const startDate = new Date();
    startDate.setDate(endDate.getDate() - state.selectedDays);

    const startStr = startDate.toISOString().split('T')[0];
    const endStr = endDate.toISOString().split('T')[0];

    const res = await fetch(`${API_BASE}/readings/${state.selectedTransformerId}?start_date=${startStr}&end_date=${endStr}&limit=1000`);
    if (!res.ok) return;
    const data = await res.json();
    const readings = data.readings || [];
    if (readings.length === 0) return;

    const labels = readings.map(r => r.timestamp.slice(5, 16));
    const kvaData = readings.map(r => r.kva);
    const kwData = readings.map(r => r.kw);
    const ratedKva = selectedT.rated_kva;
    const cautionKva = ratedKva * 0.9;

    const latest = readings[readings.length - 1];
    if (el.currentVVal) el.currentVVal.textContent = `${latest.voltage.toFixed(1)} V`;
    if (el.currentPfVal) el.currentPfVal.textContent = latest.power_factor.toFixed(2);

    if (state.charts.loadChart) state.charts.loadChart.destroy();
    if (state.charts.voltageChart) state.charts.voltageChart.destroy();
    if (state.charts.pfChart) state.charts.pfChart.destroy();

    const ctx = document.getElementById('loadChart').getContext('2d');
    const chartType = state.liveChartType === 'area' ? 'line' : state.liveChartType;
    const isArea = state.liveChartType === 'area' || state.liveChartType === 'line';

    state.charts.loadChart = new Chart(ctx, {
        type: chartType,
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Actual Load (kVA)',
                    data: kvaData,
                    borderColor: '#00e5ff',
                    backgroundColor: isArea ? 'rgba(0, 229, 255, 0.15)' : 'rgba(0, 229, 255, 0.75)',
                    borderWidth: 2,
                    fill: isArea,
                    tension: 0.25,
                    pointRadius: readings.length > 50 ? 0 : 2
                },
                {
                    label: 'Active Power (kW)',
                    data: kwData,
                    borderColor: '#00e676',
                    backgroundColor: isArea ? 'rgba(0, 230, 118, 0.05)' : 'rgba(0, 230, 118, 0.75)',
                    borderWidth: 1.5,
                    borderDash: [4, 4],
                    pointRadius: 0,
                    fill: false
                },
                {
                    label: '90% Caution Band',
                    data: Array(readings.length).fill(cautionKva),
                    borderColor: '#ffb300',
                    borderWidth: 1.5,
                    borderDash: [3, 3],
                    pointRadius: 0,
                    fill: false
                },
                {
                    label: '100% Rated Capacity Limit',
                    data: Array(readings.length).fill(ratedKva),
                    borderColor: '#ff1744',
                    borderWidth: 2,
                    borderDash: [6, 4],
                    pointRadius: 0,
                    fill: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: { labels: { color: '#94a3b8', boxWidth: 12, font: { size: 11 } } }
            },
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.03)' }, ticks: { color: '#64748b', maxTicksLimit: 10 } },
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#64748b' }, title: { display: true, text: 'Load (kVA / kW)', color: '#94a3b8' } }
            }
        }
    });

    // Voltage & PF mini-charts
    const vCtx = document.getElementById('voltageMiniChart').getContext('2d');
    state.charts.voltageChart = new Chart(vCtx, {
        type: 'line',
        data: { labels: labels, datasets: [{ data: readings.map(r => r.voltage), borderColor: '#b388ff', borderWidth: 1.5, pointRadius: 0 }] },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { display: false }, y: { display: false } } }
    });

    const pfCtx = document.getElementById('pfMiniChart').getContext('2d');
    state.charts.pfChart = new Chart(pfCtx, {
        type: 'line',
        data: { labels: labels, datasets: [{ data: readings.map(r => r.power_factor), borderColor: '#ff9100', borderWidth: 1.5, pointRadius: 0 }] },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { display: false }, y: { display: false, min: 0.8, max: 1.0 } } }
    });
}

// =============================================================================
// DYNAMIC VISUAL ANALYTICS & DASHBOARD ENGINE
// =============================================================================

function syncHourSliderUI() {
    if (el.hourStartSlider) el.hourStartSlider.value = state.dynamic.startHour;
    if (el.hourEndSlider) el.hourEndSlider.value = state.dynamic.endHour;
    if (el.hourStartInput) el.hourStartInput.value = state.dynamic.startHour;
    if (el.hourEndInput) el.hourEndInput.value = state.dynamic.endHour;

    if (el.hourRangeDisplay) {
        if (state.dynamic.startHour === 0 && state.dynamic.endHour === 23) {
            el.hourRangeDisplay.textContent = 'Window: All 24 Hours (00:00 – 23:00 IST)';
        } else {
            const sStr = String(state.dynamic.startHour).padStart(2, '0');
            const eStr = String(state.dynamic.endHour).padStart(2, '0');
            el.hourRangeDisplay.textContent = `Window: ${sStr}:00 – ${eStr}:00 IST`;
        }
    }
}

async function loadDynamicDashboardData() {
    try {
        const queryParts = [];
        if (state.dynamic.hours !== null) {
            queryParts.push(`hours=${state.dynamic.hours}`);
        } else {
            queryParts.push(`days=${state.dynamic.days || 7}`);
        }

        if (state.dynamic.hourFilter !== 'all') {
            queryParts.push(`start_hour=${state.dynamic.startHour}`);
            queryParts.push(`end_hour=${state.dynamic.endHour}`);
        }

        const url = `${API_BASE}/api/analytics/multi-transformer?${queryParts.join('&')}`;
        const res = await fetch(url);
        if (!res.ok) throw new Error('Failed to load multi-transformer analytics');
        const data = await res.json();
        state.dynamic.data = data;

        renderDynamicMasterChart();
        renderDynamicDiurnalHourly();
        renderDynamicPieCharts();
        renderHealthRadarChart();
        renderCapacityGroupedBarChart();
    } catch (err) {
        console.error('Error in loadDynamicDashboardData:', err);
    }
}

// 1. Dynamic Master Visualizer (Supports Line, Bar, Area, Radar, Polar Area + Hourly Granularity)
function renderDynamicMasterChart() {
    const data = state.dynamic.data;
    if (!data || !data.readings) return;

    const canvas = document.getElementById('dynamicMasterChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const metric = state.dynamic.metric;
    const chartType = state.dynamic.chartType;

    const activeIds = state.dynamic.activeTransformers;
    const filteredReadings = data.readings.filter(r => activeIds.includes(r.transformer_id));

    const uniqueTimestamps = [...new Set(filteredReadings.map(r => r.timestamp))].sort();

    // Format timestamps based on time horizon (hourly vs multi-day)
    const isHourlyView = state.dynamic.hours !== null && state.dynamic.hours <= 48;
    const displayLabels = uniqueTimestamps.map(ts => {
        if (ts.length >= 16) {
            return isHourlyView ? ts.slice(11, 16) : ts.slice(5, 16);
        }
        return ts;
    });

    const metricLabels = {
        'kva': 'Load (kVA)',
        'kw': 'Active Power (kW)',
        'voltage': 'Secondary Voltage (V)',
        'pf': 'Operating Power Factor'
    };

    if (el.dynamicMasterTitle) {
        el.dynamicMasterTitle.textContent = `📈 Dynamic Multi-Station ${metricLabels[metric]} Analysis (${chartType.toUpperCase()} Mode)`;
    }
    if (el.dynamicMasterSubtitle) {
        let horizonText = state.dynamic.hours !== null 
            ? `Past ${state.dynamic.hours} Hour${state.dynamic.hours === 1 ? '' : 's'}`
            : `Past ${state.dynamic.days} Day${state.dynamic.days === 1 ? '' : 's'}`;
        
        let filterText = (state.dynamic.startHour === 0 && state.dynamic.endHour === 23)
            ? 'Full 24h cycle'
            : `Active Hour Filter: ${String(state.dynamic.startHour).padStart(2,'0')}:00 - ${String(state.dynamic.endHour).padStart(2,'0')}:00 IST`;

        el.dynamicMasterSubtitle.textContent = `Tracking ${activeIds.length} Indian Substation DTs over ${horizonText} • ${filterText}`;
    }

    if (state.charts.dynamicMasterChart) {
        state.charts.dynamicMasterChart.destroy();
    }

    const datasets = [];

    activeIds.forEach((tId) => {
        const tObj = state.transformers.find(t => t.transformer_id === tId);
        if (!tObj) return;

        const color = TRANSFORMER_COLORS[(tId - 1) % TRANSFORMER_COLORS.length];
        const tReadings = data.readings.filter(r => r.transformer_id === tId);
        const readingMap = new Map(tReadings.map(r => [r.timestamp, r]));

        const seriesData = uniqueTimestamps.map(ts => {
            const r = readingMap.get(ts);
            if (!r) return null;
            return r[metric];
        });

        const isAreaMode = chartType === 'area';

        datasets.push({
            label: `${tObj.name} (${tObj.line_id})`,
            data: seriesData,
            borderColor: color.border,
            backgroundColor: isAreaMode ? color.bg : (chartType === 'bar' ? color.border : color.bg),
            borderWidth: 2,
            fill: isAreaMode,
            tension: 0.3,
            pointRadius: uniqueTimestamps.length > 50 ? 0 : 3,
            pointHoverRadius: 6
        });
    });

    const isPolarOrRadar = (chartType === 'radar' || chartType === 'polarArea');
    const chartConfigType = chartType === 'area' ? 'line' : chartType;

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
            legend: {
                position: 'top',
                labels: { color: '#cbd5e1', boxWidth: 14, font: { size: 11, family: 'Inter' } }
            },
            tooltip: {
                callbacks: {
                    label: (context) => {
                        const val = context.parsed.y !== undefined ? context.parsed.y : context.parsed.r;
                        return ` ${context.dataset.label}: ${val ? val.toFixed(1) : '--'} ${metric === 'voltage' ? 'V' : (metric === 'pf' ? 'PF' : 'kVA/kW')}`;
                    }
                }
            }
        }
    };

    if (!isPolarOrRadar) {
        options.scales = {
            x: {
                grid: { color: 'rgba(255, 255, 255, 0.04)' },
                ticks: { color: '#64748b', maxTicksLimit: isHourlyView ? 24 : 12, font: { size: 10 } }
            },
            y: {
                grid: { color: 'rgba(255, 255, 255, 0.05)' },
                ticks: { color: '#64748b', font: { size: 10 } },
                title: { display: true, text: metricLabels[metric], color: '#94a3b8', font: { size: 11 } }
            }
        };
    } else {
        options.scales = {
            r: {
                grid: { color: 'rgba(0, 229, 255, 0.1)' },
                angleLines: { color: 'rgba(255, 255, 255, 0.08)' },
                pointLabels: { color: '#94a3b8', font: { size: 10 } },
                ticks: { backdropColor: 'transparent', color: '#64748b', font: { size: 9 } }
            }
        };
    }

    state.charts.dynamicMasterChart = new Chart(ctx, {
        type: chartConfigType,
        data: {
            labels: isPolarOrRadar ? displayLabels.slice(-10) : displayLabels,
            datasets: isPolarOrRadar ? datasets.map(d => ({ ...d, data: d.data.slice(-10) })) : datasets
        },
        options: options
    });
}

// 2. NEW: 24-Hour Diurnal Hourly Profile & Multi-Grid Heatmap Renderer
function renderDynamicDiurnalHourly() {
    const data = state.dynamic.data;
    if (!data || !data.diurnal_stats) return;

    const canvas = document.getElementById('diurnalHourlyChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const diurnalMetric = state.dynamic.diurnalMetric || 'avg_kva';
    const activeIds = state.dynamic.activeTransformers;

    const hourLabels = Array.from({ length: 24 }, (_, i) => `${String(i).padStart(2, '0')}:00`);

    const datasets = [];
    let overallPeakKva = 0;
    let peakDtName = 'UPPCL Noida (DT-105)';

    activeIds.forEach((tId) => {
        const tObj = state.transformers.find(t => t.transformer_id === tId);
        if (!tObj) return;

        const color = TRANSFORMER_COLORS[(tId - 1) % TRANSFORMER_COLORS.length];
        const tStats = data.diurnal_stats.filter(d => d.transformer_id === tId);
        const statsMap = new Map(tStats.map(s => [s.hour_int, s]));

        const hourVals = [];
        for (let h = 0; h < 24; h++) {
            const row = statsMap.get(h);
            const val = row ? row[diurnalMetric] : 0;
            hourVals.push(val);

            if (row && row.max_kva > overallPeakKva) {
                overallPeakKva = row.max_kva;
                peakDtName = `${tObj.name} (${tObj.line_id})`;
            }
        }

        datasets.push({
            label: `${tObj.name}`,
            data: hourVals,
            borderColor: color.border,
            backgroundColor: color.bg,
            borderWidth: 2.2,
            tension: 0.35,
            pointRadius: 3,
            pointHoverRadius: 6
        });
    });

    if (state.charts.diurnalHourlyChart) {
        state.charts.diurnalHourlyChart.destroy();
    }

    const metricUnitMap = {
        'avg_kva': 'Average Load (kVA)',
        'max_kva': 'Peak Load (kVA)',
        'avg_kw': 'Active Power (kW)',
        'avg_voltage': 'Voltage (V)',
        'avg_pf': 'Power Factor'
    };

    state.charts.diurnalHourlyChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: hourLabels,
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: {
                    position: 'top',
                    labels: { color: '#cbd5e1', boxWidth: 12, font: { size: 11, family: 'Inter' } }
                },
                tooltip: {
                    callbacks: {
                        label: (ctx) => ` ${ctx.dataset.label}: ${ctx.parsed.y ? ctx.parsed.y.toFixed(1) : '--'} ${diurnalMetric.includes('voltage') ? 'V' : (diurnalMetric.includes('pf') ? 'PF' : 'kVA/kW')}`
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255, 255, 255, 0.04)' },
                    ticks: { color: '#94a3b8', font: { size: 10 } }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8', font: { size: 10 } },
                    title: { display: true, text: metricUnitMap[diurnalMetric], color: '#94a3b8', font: { size: 11 } }
                }
            }
        }
    });

    // Populate Heatmap Matrix Table
    if (el.diurnalHeatmapTbody) {
        let tbodyHtml = '';
        state.transformers.forEach((t) => {
            const tStats = data.diurnal_stats.filter(d => d.transformer_id === t.transformer_id);
            const statsMap = new Map(tStats.map(s => [s.hour_int, s]));

            let rowHtml = `<tr>
                <td class="cell-name">${t.name} (${t.line_id})</td>
                <td class="cell-rating">${t.rated_kva} kVA</td>`;

            for (let h = 0; h < 24; h++) {
                const s = statsMap.get(h);
                const avgKva = s ? s.avg_kva : 0;
                const utilPct = Math.round((avgKva / t.rated_kva) * 100);

                let cellClass = 'load-normal';
                if (utilPct >= 95) cellClass = 'load-peak';
                else if (utilPct >= 75) cellClass = 'load-caution';

                rowHtml += `<td class="heatmap-cell ${cellClass}" title="${t.name} @ ${String(h).padStart(2,'0')}:00 - Avg ${avgKva} kVA (${utilPct}%)">${utilPct}%</td>`;
            }
            rowHtml += `</tr>`;
            tbodyHtml += rowHtml;
        });
        el.diurnalHeatmapTbody.innerHTML = tbodyHtml;
    }

    // Populate Diurnal Highlight Badges
    if (el.diurnalHighestDt) el.diurnalHighestDt.textContent = peakDtName;
}

// 2. Dynamic Pie & Doughnut Showcase (4 Panels)
async function renderDynamicPieCharts(liveMetrics = null) {
    renderRegionalDemandPie(liveMetrics);
    renderGenerationFuelMixPie(liveMetrics);
    renderProtectionIncidentsPie();
    renderDiscomLoadSharePie();
}

function renderRegionalDemandPie(liveMetrics) {
    const canvas = document.getElementById('regionalPieChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const regions = liveMetrics ? liveMetrics.regions : {
        western_region_mw: 76800,
        northern_region_mw: 67200,
        southern_region_mw: 57600,
        eastern_region_mw: 31200,
        north_eastern_region_mw: 7200
    };

    const labels = ['Western (WR)', 'Northern (NR)', 'Southern (SR)', 'Eastern (ER)', 'North-Eastern (NER)'];
    const dataVals = [
        regions.western_region_mw,
        regions.northern_region_mw,
        regions.southern_region_mw,
        regions.eastern_region_mw,
        regions.north_eastern_region_mw
    ];
    const colors = ['#00e5ff', '#2575fc', '#00e676', '#ffb703', '#b388ff'];

    if (state.charts.regionalPieChart) state.charts.regionalPieChart.destroy();
    const type = state.dynamic.pieTypes.regionalPie || 'doughnut';

    state.charts.regionalPieChart = new Chart(ctx, {
        type: type,
        data: {
            labels: labels,
            datasets: [{
                data: dataVals,
                backgroundColor: colors,
                borderColor: '#0a1122',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#94a3b8', boxWidth: 10, font: { size: 10 } } },
                tooltip: {
                    callbacks: {
                        label: (ctx) => ` ${ctx.label}: ${ctx.parsed.toLocaleString()} MW`
                    }
                }
            }
        }
    });

    if (el.regionalPieFooter) {
        const total = dataVals.reduce((a, b) => a + b, 0);
        el.regionalPieFooter.innerHTML = `
            <div class="pie-footer-item"><span class="pie-footer-dot" style="background:#00e5ff"></span> WR: ${(regions.western_region_mw/total*100).toFixed(1)}%</div>
            <div class="pie-footer-item"><span class="pie-footer-dot" style="background:#2575fc"></span> NR: ${(regions.northern_region_mw/total*100).toFixed(1)}%</div>
            <div class="pie-footer-item"><span class="pie-footer-dot" style="background:#00e676"></span> SR: ${(regions.southern_region_mw/total*100).toFixed(1)}%</div>
            <div class="pie-footer-item">Total: <strong>${Math.round(total).toLocaleString()} MW</strong></div>
        `;
    }
}

function renderGenerationFuelMixPie(liveMetrics) {
    const canvas = document.getElementById('generationMixPieChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const fuel = (liveMetrics && liveMetrics.generation_fuel_mix) ? liveMetrics.generation_fuel_mix : {
        thermal_coal_mw: 124800,
        solar_mw: 55000,
        wind_mw: 22000,
        hydro_mw: 28800,
        nuclear_mw: 7200,
        gas_diesel_mw: 4800
    };

    const labels = ['Coal Thermal', 'Solar PV', 'Wind Energy', 'Hydroelectric', 'Nuclear', 'Gas/Diesel'];
    const dataVals = [
        fuel.thermal_coal_mw,
        fuel.solar_mw,
        fuel.wind_mw,
        fuel.hydro_mw,
        fuel.nuclear_mw,
        fuel.gas_diesel_mw
    ];
    const colors = ['#475569', '#ffd600', '#00e5ff', '#00b4d8', '#b388ff', '#ff6d00'];

    if (state.charts.generationMixPieChart) state.charts.generationMixPieChart.destroy();
    const type = state.dynamic.pieTypes.generationPie || 'doughnut';

    state.charts.generationMixPieChart = new Chart(ctx, {
        type: type,
        data: {
            labels: labels,
            datasets: [{
                data: dataVals,
                backgroundColor: colors,
                borderColor: '#0a1122',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#94a3b8', boxWidth: 10, font: { size: 10 } } },
                tooltip: {
                    callbacks: {
                        label: (ctx) => ` ${ctx.label}: ${ctx.parsed.toLocaleString()} MW`
                    }
                }
            }
        }
    });

    if (el.generationPieFooter) {
        const total = dataVals.reduce((a, b) => a + b, 0);
        const green = fuel.solar_mw + fuel.wind_mw + fuel.hydro_mw;
        el.generationPieFooter.innerHTML = `
            <div class="pie-footer-item"><span class="pie-footer-dot" style="background:#ffd600"></span> Solar: ${(fuel.solar_mw/total*100).toFixed(1)}%</div>
            <div class="pie-footer-item"><span class="pie-footer-dot" style="background:#00e5ff"></span> Wind: ${(fuel.wind_mw/total*100).toFixed(1)}%</div>
            <div class="pie-footer-item">Clean Energy: <strong style="color: #00e676">${(green/total*100).toFixed(1)}%</strong></div>
        `;
    }
}

function renderProtectionIncidentsPie() {
    const canvas = document.getElementById('incidentPieChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const counts = { overload: 0, auto_trip: 0, near_capacity: 0, reset: 0 };
    state.allEvents.forEach(e => {
        if (counts[e.event_type] !== undefined) counts[e.event_type]++;
    });

    const labels = ['Overload Events', 'Auto-Trips', 'Near Capacity', 'Breaker Resets'];
    const dataVals = [counts.overload, counts.auto_trip, counts.near_capacity, counts.reset];
    const colors = ['#ff1744', '#d50000', '#ffb703', '#00e5ff'];

    if (state.charts.incidentPieChart) state.charts.incidentPieChart.destroy();
    const type = state.dynamic.pieTypes.incidentPie || 'doughnut';

    state.charts.incidentPieChart = new Chart(ctx, {
        type: type,
        data: {
            labels: labels,
            datasets: [{
                data: dataVals,
                backgroundColor: colors,
                borderColor: '#0a1122',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#94a3b8', boxWidth: 10, font: { size: 10 } } },
                tooltip: {
                    callbacks: {
                        label: (ctx) => ` ${ctx.label}: ${ctx.parsed} events`
                    }
                }
            }
        }
    });

    if (el.incidentPieFooter) {
        const total = dataVals.reduce((a, b) => a + b, 0);
        el.incidentPieFooter.innerHTML = `
            <div class="pie-footer-item"><span class="pie-footer-dot" style="background:#ff1744"></span> Overloads: ${counts.overload}</div>
            <div class="pie-footer-item"><span class="pie-footer-dot" style="background:#d50000"></span> Trips: ${counts.auto_trip}</div>
            <div class="pie-footer-item">Total Logged: <strong>${total}</strong></div>
        `;
    }
}

function renderDiscomLoadSharePie() {
    const canvas = document.getElementById('loadSharePieChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const data = state.dynamic.data;
    const tList = (data && data.transformers) ? data.transformers : state.transformers;

    const labels = tList.map(t => t.name.split(' (')[0]);
    const dataVals = tList.map(t => t.latest_kva || t.rated_kva * 0.75);
    const colors = ['#00e5ff', '#00e676', '#ffb703', '#ff1744', '#b388ff'];

    if (state.charts.loadSharePieChart) state.charts.loadSharePieChart.destroy();
    const type = state.dynamic.pieTypes.loadSharePie || 'doughnut';

    state.charts.loadSharePieChart = new Chart(ctx, {
        type: type,
        data: {
            labels: labels,
            datasets: [{
                data: dataVals,
                backgroundColor: colors,
                borderColor: '#0a1122',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#94a3b8', boxWidth: 10, font: { size: 10 } } },
                tooltip: {
                    callbacks: {
                        label: (ctx) => ` ${ctx.label}: ${ctx.parsed.toFixed(1)} kVA`
                    }
                }
            }
        }
    });

    if (el.loadSharePieFooter) {
        const total = dataVals.reduce((a, b) => a + b, 0);
        el.loadSharePieFooter.innerHTML = `
            <div class="pie-footer-item">Total Aggregated Load: <strong style="color: #00e5ff">${total.toFixed(1)} kVA</strong></div>
        `;
    }
}

// 3. Substation Health & Reliability Radar Matrix (5 Axis)
function renderHealthRadarChart() {
    const canvas = document.getElementById('healthRadarChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const data = state.dynamic.data;
    const tList = (data && data.transformers) ? data.transformers : state.transformers;
    const selected = state.dynamic.radarTransformer;

    const targetTransformers = selected === 'all' 
        ? tList 
        : tList.filter(t => t.transformer_id == selected);

    const labels = [
        'Loading Reserve Margin',
        'Power Factor Compliance',
        'Voltage Stability Score',
        'Thermal Safety Margin',
        'Relay Uptime Reliability'
    ];

    const datasets = targetTransformers.map((t) => {
        const color = TRANSFORMER_COLORS[(t.transformer_id - 1) % TRANSFORMER_COLORS.length];
        
        const util = t.load_pct || 75;
        const reserveMargin = Math.max(0, 100 - util);
        const pfScore = ((t.power_factor || 0.94) / 1.0) * 100;
        const voltScore = Math.max(0, 100 - Math.abs((t.voltage || 415) - 415) * 4);
        const thermalScore = t.status === 'Tripped' ? 20 : (t.status === 'Near Capacity' ? 55 : 92);
        const uptimeScore = t.status === 'Tripped' ? 40 : 98;

        return {
            label: t.name,
            data: [reserveMargin, pfScore, voltScore, thermalScore, uptimeScore],
            borderColor: color.border,
            backgroundColor: color.bg,
            borderWidth: 2,
            pointBackgroundColor: color.border,
            pointRadius: 3
        };
    });

    if (state.charts.healthRadarChart) state.charts.healthRadarChart.destroy();

    state.charts.healthRadarChart = new Chart(ctx, {
        type: 'radar',
        data: { labels: labels, datasets: datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'top', labels: { color: '#94a3b8', boxWidth: 12, font: { size: 10 } } }
            },
            scales: {
                r: {
                    min: 0,
                    max: 100,
                    grid: { color: 'rgba(0, 229, 255, 0.12)' },
                    angleLines: { color: 'rgba(255, 255, 255, 0.08)' },
                    pointLabels: { color: '#cbd5e1', font: { size: 10, family: 'Inter' } },
                    ticks: { backdropColor: 'transparent', color: '#64748b', stepSize: 25, font: { size: 9 } }
                }
            }
        }
    });
}

// 4. Capacity vs Peak vs Instant Load Grouped Bar Chart
function renderCapacityGroupedBarChart() {
    const canvas = document.getElementById('capacityGroupedBarChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const data = state.dynamic.data;
    let tList = (data && data.transformers) ? [...data.transformers] : [...state.transformers];

    // Apply sorting
    if (state.dynamic.sortCapacity === 'load') {
        tList.sort((a, b) => (b.latest_kva || 0) - (a.latest_kva || 0));
    } else if (state.dynamic.sortCapacity === 'util') {
        tList.sort((a, b) => (b.load_pct || 0) - (a.load_pct || 0));
    } else {
        tList.sort((a, b) => a.transformer_id - b.transformer_id);
    }

    const labels = tList.map(t => t.name.split(' (')[0]);
    const ratedVals = tList.map(t => t.rated_kva);
    const instantVals = tList.map(t => t.latest_kva || (t.rated_kva * 0.78));
    const peakVals = tList.map(t => Math.max(t.latest_kva || 0, t.rated_kva * 0.92));

    if (state.charts.capacityGroupedBarChart) state.charts.capacityGroupedBarChart.destroy();

    state.charts.capacityGroupedBarChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Nameplate Rating (kVA)',
                    data: ratedVals,
                    backgroundColor: 'rgba(255, 255, 255, 0.12)',
                    borderColor: 'rgba(255, 255, 255, 0.3)',
                    borderWidth: 1,
                    borderRadius: 4
                },
                {
                    label: '7-Day Peak Load (kVA)',
                    data: peakVals,
                    backgroundColor: 'rgba(255, 179, 0, 0.8)',
                    borderRadius: 4
                },
                {
                    label: 'Instantaneous Load (kVA)',
                    data: instantVals,
                    backgroundColor: 'rgba(0, 229, 255, 0.85)',
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: { position: 'top', labels: { color: '#94a3b8', boxWidth: 12, font: { size: 10 } } }
            },
            scales: {
                x: { grid: { display: false }, ticks: { color: '#64748b', font: { size: 10 } } },
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#64748b' }, title: { display: true, text: 'kVA Capacity', color: '#94a3b8' } }
            }
        }
    });
}

// 5. National Grid Visual Breakdown (In View 3)
function renderNationalPieCharts(liveMetrics) {
    const regCanvas = document.getElementById('natRegionalPieChart');
    const greenCanvas = document.getElementById('natGreenMixPieChart');
    if (!regCanvas || !greenCanvas) return;

    const regCtx = regCanvas.getContext('2d');
    const regions = liveMetrics.regions;
    if (state.charts.natRegionalPieChart) state.charts.natRegionalPieChart.destroy();

    state.charts.natRegionalPieChart = new Chart(regCtx, {
        type: 'doughnut',
        data: {
            labels: ['WR (West)', 'NR (North)', 'SR (South)', 'ER (East)', 'NER (North-East)'],
            datasets: [{
                data: [
                    regions.western_region_mw,
                    regions.northern_region_mw,
                    regions.southern_region_mw,
                    regions.eastern_region_mw,
                    regions.north_eastern_region_mw
                ],
                backgroundColor: ['#00e5ff', '#2575fc', '#00e676', '#ffb703', '#b388ff'],
                borderColor: '#0a1122',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#94a3b8', boxWidth: 10, font: { size: 10 } } }
            }
        }
    });

    const greenCtx = greenCanvas.getContext('2d');
    const fuel = liveMetrics.generation_fuel_mix || {
        thermal_coal_mw: 124800,
        solar_mw: liveMetrics.renewable_energy.solar_mw,
        wind_mw: liveMetrics.renewable_energy.wind_mw,
        hydro_mw: 28800,
        nuclear_mw: 7200,
        gas_diesel_mw: 4800
    };

    if (state.charts.natGreenMixPieChart) state.charts.natGreenMixPieChart.destroy();

    state.charts.natGreenMixPieChart = new Chart(greenCtx, {
        type: 'doughnut',
        data: {
            labels: ['Coal Thermal', 'Solar PV', 'Wind Energy', 'Hydroelectric', 'Nuclear', 'Gas/Diesel'],
            datasets: [{
                data: [
                    fuel.thermal_coal_mw,
                    fuel.solar_mw,
                    fuel.wind_mw,
                    fuel.hydro_mw,
                    fuel.nuclear_mw,
                    fuel.gas_diesel_mw
                ],
                backgroundColor: ['#475569', '#ffd600', '#00e5ff', '#00b4d8', '#b388ff', '#ff6d00'],
                borderColor: '#0a1122',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#94a3b8', boxWidth: 10, font: { size: 10 } } }
            }
        }
    });
}

// 6. Live Telemetry Stream Simulation Mode
function toggleLiveSimulation() {
    state.dynamic.isSimulating = !state.dynamic.isSimulating;

    if (state.dynamic.isSimulating) {
        el.dynamicSimToggle.classList.add('active');
        el.simToggleText.textContent = 'Streaming Live Telemetry...';
        showToast('🟢 Live stream simulation active: Telemetry updating dynamically every 2.5s', 'success');

        state.dynamic.simInterval = setInterval(() => {
            simulateLiveTick();
        }, 2500);
    } else {
        el.dynamicSimToggle.classList.remove('active');
        el.simToggleText.textContent = 'Start Live Telemetry Stream';
        clearInterval(state.dynamic.simInterval);
        state.dynamic.simInterval = null;
        showToast('⏹️ Live stream simulation paused.', 'info');
    }
}

function simulateLiveTick() {
    if (!state.dynamic.data || !state.charts.dynamicMasterChart) return;

    const now = new Date();
    const timeStr = now.toTimeString().slice(0, 8);

    state.charts.dynamicMasterChart.data.labels.push(timeStr);
    if (state.charts.dynamicMasterChart.data.labels.length > 30) {
        state.charts.dynamicMasterChart.data.labels.shift();
    }

    state.charts.dynamicMasterChart.data.datasets.forEach((dataset) => {
        const lastVal = dataset.data[dataset.data.length - 1] || 400;
        const delta = (Math.random() - 0.48) * 15;
        const newVal = Math.max(50, Math.round(lastVal + delta));

        dataset.data.push(newVal);
        if (dataset.data.length > 30) {
            dataset.data.shift();
        }
    });

    state.charts.dynamicMasterChart.update('none');
    pollNationalGridLive();
}

// 7. Export PNG Chart Utility
function exportChartAsPNG() {
    const canvas = document.getElementById('dynamicMasterChart');
    if (!canvas) return;

    const imgData = canvas.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = imgData;
    a.download = `explain-my-dashboard-${state.dynamic.metric}-${state.dynamic.chartType}-${new Date().toISOString().slice(0,10)}.png`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    showToast('Chart exported successfully as PNG!', 'success');
}

// 8. Export CSV Dataset Utility
function exportGridDataAsCSV() {
    const data = state.dynamic.data;
    if (!data || !data.readings || data.readings.length === 0) {
        showToast('No grid dataset available to export.', 'error');
        return;
    }

    let csvContent = 'data:text/csv;charset=utf-8,';
    csvContent += 'Transformer_ID,Transformer_Name,Feeder_Line,Timestamp,Load_kVA,Active_Power_kW,Voltage_V,Power_Factor\n';

    data.readings.forEach(r => {
        csvContent += `${r.transformer_id},"${r.transformer_name}","${r.line_id}",${r.timestamp},${r.kva},${r.kw},${r.voltage},${r.power_factor}\n`;
    });

    const encodedUri = encodeURI(csvContent);
    const a = document.createElement('a');
    a.href = encodedUri;
    a.download = `indian_discom_telemetry_${new Date().toISOString().slice(0,10)}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    showToast('Grid telemetry dataset exported as CSV!', 'success');
}

// =============================================================================
// VIEW 2: 30-DAY DAY-BY-DAY HISTORICAL EXPLORER ENGINE
// =============================================================================
async function loadDailyHistoricalData(targetDate) {
    if (!targetDate) return;

    try {
        const res = await fetch(`${API_BASE}/api/history/daily?date=${targetDate}`);
        if (!res.ok) return;
        const data = await res.json();
        if (!data.found) return;

        // 1. Update Daily KPIs
        const s = data.summary;
        if (el.dailyKpiEnergy) el.dailyKpiEnergy.textContent = `${s.total_energy_kwh.toLocaleString()} kWh`;
        if (el.dailyKpiMwh) el.dailyKpiMwh.textContent = `${s.total_energy_mwh} MWh delivered`;

        if (s.overall_peak_info && s.overall_peak_info.kva) {
            if (el.dailyKpiPeak) el.dailyKpiPeak.textContent = `${s.overall_peak_info.kva.toFixed(1)} kVA`;
            if (el.dailyKpiPeakSource) el.dailyKpiPeakSource.textContent = `${s.overall_peak_info.transformer_name} (${s.overall_peak_info.pct}% load)`;
        } else {
            if (el.dailyKpiPeak) el.dailyKpiPeak.textContent = `${s.overall_peak_kva} kVA`;
            if (el.dailyKpiPeakSource) el.dailyKpiPeakSource.textContent = 'Peak measured load';
        }

        if (el.dailyKpiAlerts) el.dailyKpiAlerts.textContent = `${s.events_count} Event${s.events_count === 1 ? '' : 's'}`;
        if (el.dailyKpiAlertsSub) el.dailyKpiAlertsSub.textContent = s.events_count > 0 ? `${s.events_count} threshold triggers logged` : 'Zero trips on this date';

        if (el.dailyKpiLogs) el.dailyKpiLogs.textContent = `${s.logs_count} Record${s.logs_count === 1 ? '' : 's'}`;
        if (el.dailyKpiLogsSub) el.dailyKpiLogsSub.textContent = s.logs_count > 0 ? 'Maintenance entry found' : 'Routine operation';

        // 2. Render 24-Hour Load Curve for selected transformer
        const selectedTData = data.transformers.find(t => t.transformer_id === state.selectedDailyTransformerId) || data.transformers[0];
        if (el.dailyChartTitle) el.dailyChartTitle.textContent = `📈 24-Hour Load Profile: ${selectedTData.name} (${targetDate})`;

        const hours = selectedTData.hourly_readings.map(r => r.hour);
        const kvaVals = selectedTData.hourly_readings.map(r => r.kva);
        const kwVals = selectedTData.hourly_readings.map(r => r.kw);
        const ratedKva = selectedTData.rated_kva;
        const cautionKva = ratedKva * 0.9;

        if (state.charts.daily24hChart) state.charts.daily24hChart.destroy();
        const dCtx = document.getElementById('daily24hChart').getContext('2d');
        state.charts.daily24hChart = new Chart(dCtx, {
            type: 'line',
            data: {
                labels: hours,
                datasets: [
                    {
                        label: 'Hourly Load (kVA)',
                        data: kvaVals,
                        borderColor: '#00e5ff',
                        backgroundColor: 'rgba(0, 229, 255, 0.1)',
                        borderWidth: 2.5,
                        fill: true,
                        tension: 0.3,
                        pointRadius: 3,
                        pointHoverRadius: 6
                    },
                    {
                        label: 'Active kW',
                        data: kwVals,
                        borderColor: '#00e676',
                        borderWidth: 1.5,
                        borderDash: [3, 3],
                        pointRadius: 2,
                        fill: false
                    },
                    {
                        label: '90% Caution Band',
                        data: Array(hours.length).fill(cautionKva),
                        borderColor: '#ffb300',
                        borderWidth: 1.5,
                        borderDash: [3, 3],
                        pointRadius: 0,
                        fill: false
                    },
                    {
                        label: '100% Rated Limit',
                        data: Array(hours.length).fill(ratedKva),
                        borderColor: '#ff1744',
                        borderWidth: 2,
                        borderDash: [5, 4],
                        pointRadius: 0,
                        fill: false
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#94a3b8', boxWidth: 12 } }
                },
                scales: {
                    x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748b' } },
                    y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#64748b' }, title: { display: true, text: 'Load (kVA)', color: '#94a3b8' } }
                }
            }
        });

        // 3. Render 5-Transformer Comparative Peak Bar Chart
        if (state.charts.dailyComparisonBarChart) state.charts.dailyComparisonBarChart.destroy();
        const barCtx = document.getElementById('dailyComparisonBarChart').getContext('2d');

        const barLabels = data.transformers.map(t => t.name.split(' (')[0]);
        const peakVals = data.transformers.map(t => t.peak_kva);
        const ratedVals = data.transformers.map(t => t.rated_kva);

        state.charts.dailyComparisonBarChart = new Chart(barCtx, {
            type: 'bar',
            data: {
                labels: barLabels,
                datasets: [
                    {
                        label: 'Daily Peak Load (kVA)',
                        data: peakVals,
                        backgroundColor: peakVals.map((p, idx) => p > ratedVals[idx] ? 'rgba(255, 23, 68, 0.8)' : (p > ratedVals[idx] * 0.9 ? 'rgba(255, 179, 0, 0.8)' : 'rgba(0, 229, 255, 0.8)')),
                        borderRadius: 4
                    },
                    {
                        label: 'Rated Nameplate (kVA)',
                        data: ratedVals,
                        backgroundColor: 'rgba(255, 255, 255, 0.12)',
                        borderRadius: 4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#94a3b8', boxWidth: 12 } }
                },
                scales: {
                    x: { grid: { display: false }, ticks: { color: '#64748b', font: { size: 10 } } },
                    y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#64748b' }, title: { display: true, text: 'kVA Capacity', color: '#94a3b8' } }
                }
            }
        });

        // 4. Render Day Incident & Maintenance Briefing
        renderDailyBriefing(data.events, data.maintenance_logs, targetDate);

    } catch (err) {
        console.error('Error loading daily history:', err);
    }
}

function renderDailyBriefing(events, logs, targetDate) {
    if (!el.dailyBriefingContainer) return;
    el.dailyBriefingContainer.innerHTML = '';

    if ((!events || events.length === 0) && (!logs || logs.length === 0)) {
        el.dailyBriefingContainer.innerHTML = `
            <div class="no-events-box">
                🟢 <strong>All Systems Normal on ${targetDate}:</strong> No protective relay trips or abnormal events recorded. All 5 transformers operated comfortably within safe threshold limits.
            </div>
        `;
        return;
    }

    if (events && events.length > 0) {
        events.forEach(e => {
            const isTrip = e.event_type === 'auto_trip' || e.event_type === 'overload';
            const card = document.createElement('div');
            card.className = `briefing-card ${isTrip ? 'trip-alert' : 'warning-alert'}`;
            card.innerHTML = `
                <div><strong>${e.event_type.toUpperCase()} ALERT</strong> • <code>${e.timestamp}</code> • <strong>${e.transformer_name}</strong> (${e.line_id})</div>
                <div style="margin-top: 4px; color: #fff;">${e.notes}</div>
            `;
            el.dailyBriefingContainer.appendChild(card);
        });
    }

    if (logs && logs.length > 0) {
        logs.forEach(l => {
            const card = document.createElement('div');
            card.className = 'briefing-card';
            card.innerHTML = `
                <div><strong>📄 MAINTENANCE LOG ENTRY</strong> • <code>${l.date}</code> • <strong>${l.transformer_name}</strong></div>
                <div style="margin-top: 4px; color: #e2e8f0;">${l.description}</div>
            `;
            el.dailyBriefingContainer.appendChild(card);
        });
    }
}

// --- Live Events Log Table ---
function renderEventsTable() {
    if (!el.eventsTbody) return;
    let filtered = state.allEvents;
    if (state.currentEventFilter !== 'all') {
        filtered = state.allEvents.filter(e => e.event_type === state.currentEventFilter);
    }

    if (filtered.length === 0) {
        el.eventsTbody.innerHTML = '<tr><td colspan="8" class="text-center">No events found matching this filter.</td></tr>';
        return;
    }

    el.eventsTbody.innerHTML = filtered.map(e => {
        let badgeStyle = 'normal';
        if (e.event_type === 'near_capacity') badgeStyle = 'warning';
        if (e.event_type === 'overload' || e.event_type === 'auto_trip') badgeStyle = 'tripped';

        return `
            <tr>
                <td>#${e.event_id}</td>
                <td>${e.timestamp}</td>
                <td><strong>${e.transformer_name}</strong></td>
                <td><code>${e.line_id}</code></td>
                <td><span class="status-badge ${badgeStyle}">${e.event_type}</span></td>
                <td>${e.threshold_pct.toFixed(0)}%</td>
                <td><strong>${e.actual_kva.toFixed(1)} kVA</strong></td>
                <td><small>${e.notes || '--'}</small></td>
            </tr>
        `;
    }).join('');
}

// --- AI Station Graph Renderer ---
function renderAIStationGraph(station) {
    if (!station) return;

    if (el.aiStationName) el.aiStationName.textContent = station.name;
    if (el.aiStationSub) el.aiStationSub.textContent = `📍 ${station.location} • ${station.line_id}`;

    if (el.aiStationStatusBadge) {
        const isTripped = station.current_status === 'Tripped';
        const isWarning = station.current_status === 'Near Capacity';
        let badgeClass = 'normal';
        let icon = '🟢';
        if (isWarning) { badgeClass = 'warning'; icon = '🟡'; }
        if (isTripped) { badgeClass = 'tripped'; icon = '🔴'; }

        el.aiStationStatusBadge.className = `status-badge ${badgeClass}`;
        el.aiStationStatusBadge.textContent = `${icon} ${station.current_status}`;
    }

    if (el.aiStatRating) el.aiStatRating.textContent = `${station.rated_kva.toFixed(0)} kVA`;
    if (el.aiStatCurrent) el.aiStatCurrent.textContent = `${station.latest_kva.toFixed(1)} kVA`;
    if (el.aiStatPeak) el.aiStatPeak.textContent = `${station.peak_kva.toFixed(1)} kVA`;
    if (el.aiStatUtil) {
        el.aiStatUtil.textContent = `${station.utilization_pct}%`;
        el.aiStatUtil.style.color = station.utilization_pct >= 100 ? '#ff1744' : (station.utilization_pct >= 90 ? '#ffb703' : '#00e5ff');
    }

    if (el.aiStationFocusBtn) {
        el.aiStationFocusBtn.onclick = () => {
            state.selectedTransformerId = station.transformer_id;
            if (el.transformerSelect) el.transformerSelect.value = station.transformer_id;
            updateLiveLoadChart();
            showToast(`Focused dashboard on ${station.name}`, 'info');

            const liveView = document.getElementById('view-live');
            if (liveView) {
                liveView.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        };
    }

    const readings = station.readings || [];
    if (readings.length === 0) return;

    const labels = readings.map(r => {
        const ts = r.timestamp || '';
        return ts.length >= 16 ? ts.slice(5, 16) : ts;
    });
    const kvaVals = readings.map(r => r.kva);
    const kwVals = readings.map(r => r.kw);
    const ratedKva = station.rated_kva;
    const cautionKva = station.caution_kva || (ratedKva * 0.9);

    if (state.charts.aiStationChart) {
        state.charts.aiStationChart.destroy();
    }

    const canvas = document.getElementById('aiStationChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    state.charts.aiStationChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Actual Load (kVA)',
                    data: kvaVals,
                    borderColor: '#00e5ff',
                    backgroundColor: 'rgba(0, 229, 255, 0.12)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.25,
                    pointRadius: readings.length > 30 ? 0 : 2,
                    pointHoverRadius: 5
                },
                {
                    label: 'Active Power (kW)',
                    data: kwVals,
                    borderColor: '#00e676',
                    borderWidth: 1.5,
                    borderDash: [3, 3],
                    pointRadius: 0,
                    fill: false
                },
                {
                    label: '90% Caution Band',
                    data: Array(readings.length).fill(cautionKva),
                    borderColor: '#ffb703',
                    borderWidth: 1.5,
                    borderDash: [3, 3],
                    pointRadius: 0,
                    fill: false
                },
                {
                    label: '100% Rated Limit',
                    data: Array(readings.length).fill(ratedKva),
                    borderColor: '#ff1744',
                    borderWidth: 2,
                    borderDash: [5, 4],
                    pointRadius: 0,
                    fill: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: { legend: { display: false } },
            scales: {
                x: {
                    grid: { color: 'rgba(255, 255, 255, 0.03)' },
                    ticks: { color: '#64748b', maxTicksLimit: 8, font: { size: 10 } }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#64748b', font: { size: 10 } },
                    title: { display: true, text: 'kVA / kW', color: '#94a3b8', font: { size: 10 } }
                }
            }
        }
    });
}

// --- AI Query Handler ---
async function submitAIQuery() {
    const question = el.queryInput.value.trim();
    if (!question) {
        showToast('Please type a question or click a sample chip.', 'error');
        return;
    }

    el.aiIdleState.classList.add('hidden');
    el.aiResultBox.classList.add('hidden');
    el.aiLoadingState.classList.remove('hidden');

    try {
        const res = await fetch(`${API_BASE}/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: question })
        });

        if (!res.ok) throw new Error('AI query execution failed.');
        const data = await res.json();

        el.aiAnswerText.innerHTML = data.answer.replace(/\n/g, '<br>').replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        el.sqlQueryDisplay.textContent = data.sql_query || '-- No SQL query required';

        if (data.sources && data.sources.length > 0) {
            el.sourcesContainer.innerHTML = data.sources.map(s => `
                <div class="source-card">
                    <div><strong>${s.id}</strong> (Relevance: ${s.score || 'High'})</div>
                    <div>${s.text}</div>
                </div>
            `).join('');
        } else {
            el.sourcesContainer.innerHTML = '<p class="no-sources-text">No narrative maintenance logs were required for this quantitative question.</p>';
        }

        // Render station telemetry graph
        if (data.station_graph) {
            renderAIStationGraph(data.station_graph);
        }

        // Set Station Graph tab active by default
        document.querySelectorAll('.transparency-tabs .tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.ai-result-box .tab-content').forEach(c => c.classList.remove('active'));
        
        const graphTabBtn = document.getElementById('tab-btn-graph');
        const graphTabContent = document.getElementById('graph-tab');
        if (graphTabBtn && graphTabContent) {
            graphTabBtn.classList.add('active');
            graphTabContent.classList.add('active');
        }

        el.aiLoadingState.classList.add('hidden');
        el.aiResultBox.classList.remove('hidden');

    } catch (error) {
        el.aiLoadingState.classList.add('hidden');
        el.aiIdleState.classList.remove('hidden');
        showToast(`AI query error: ${error.message}`, 'error');
    }
}

// --- Toast Notifications ---
function showToast(message, type = 'info') {
    if (!el.toastContainer) return;
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    el.toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}
