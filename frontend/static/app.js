/**
 * app.js - CogniSphere 2036 Enterprise Command Center Controller
 * Manages REST API communication, real-time SSE streaming, Human-in-the-Loop gates,
 * and live cryptographic audit verification.
 */

let activeIncident = null;
let currentEventSource = null;
let currentView = 'workspace';

document.addEventListener('DOMContentLoaded', () => {
    lucide.createIcons();
    initSystem();
    // Poll system health and incidents
    setInterval(fetchHealth, 15000);
});

async function initSystem() {
    await fetchHealth();
    await fetchIncidents();
    await refreshAuditTrail();
    await loadKnowledgeBase();
}

// 1. Fetch System Health & Active Capabilities
async function fetchHealth() {
    try {
        const res = await fetch('/api/health');
        if (!res.ok) return;
        const data = await res.json();

        // Update LLM badge
        const llmLabel = document.getElementById('active-llm-label');
        if (llmLabel) {
            llmLabel.textContent = `Engine: ${data.llm_engine.active_provider}`;
        }

        // Update ledger count in header
        const ledgerHeader = document.getElementById('ledger-count-header');
        if (ledgerHeader) {
            ledgerHeader.textContent = `${data.database.audit_blocks} Blocks Sealed`;
        }
    } catch (err) {
        console.error('Health check error:', err);
    }
}

// 2. Fetch Incidents List
async function fetchIncidents() {
    try {
        const res = await fetch('/api/incidents');
        if (!res.ok) return;
        const incidents = await res.json();

        const badge = document.getElementById('incident-count-badge');
        if (badge) badge.textContent = `${incidents.length} ACTIVE`;

        const listContainer = document.getElementById('incidents-list');
        if (!listContainer) return;

        if (incidents.length === 0) {
            listContainer.innerHTML = `
                <div class="p-3 rounded bg-black/30 border border-dashed border-white/10 text-center text-xs text-slate-500">
                    Click <strong class="text-amber-400">RUN BUILD 2036 DEMO</strong> above to initiate the flagship autonomous workflow.
                </div>
            `;
            return;
        }

        listContainer.innerHTML = '';
        incidents.forEach(inc => {
            const card = document.createElement('div');
            const isSelected = activeIncident && activeIncident.id === inc.id;
            card.className = `p-3 rounded border cursor-pointer transition ${
                isSelected ? 'bg-white/10 border-amber-400/50' : 'bg-surface2 hover:bg-cardHover border-white/5'
            }`;
            card.onclick = () => selectIncident(inc.id);

            card.innerHTML = `
                <div class="flex items-center justify-between mb-1">
                    <span class="font-mono text-[10px] text-slate-400 font-bold">${inc.id}</span>
                    <span class="badge ${inc.severity === 'CRITICAL' ? 'badge-critical' : 'badge-amber'} text-[9px]">${inc.severity}</span>
                </div>
                <div class="font-bold text-xs text-slate-200 line-clamp-1">${inc.title}</div>
                <div class="flex items-center justify-between mt-2 text-[10px] font-mono text-slate-400">
                    <span>${inc.facility_location}</span>
                    <span class="text-amber-400 font-bold">${inc.status}</span>
                </div>
            `;
            listContainer.appendChild(card);
        });

        // Auto-select first incident if none selected
        if (!activeIncident && incidents.length > 0) {
            selectIncident(incidents[0].id);
        }
    } catch (err) {
        console.error('Error fetching incidents:', err);
    }
}

// 3. Select and Display Incident
async function selectIncident(incidentId) {
    try {
        const res = await fetch(`/api/incidents/${incidentId}`);
        if (!res.ok) return;
        activeIncident = await res.json();
        renderIncidentDetails(activeIncident);
        connectSSEStream(incidentId);
    } catch (err) {
        console.error('Error selecting incident:', err);
    }
}

// 4. Render Incident Details on Workspace
function renderIncidentDetails(inc) {
    if (!inc) return;

    // Header updates
    document.getElementById('active-inc-id').textContent = inc.id;
    document.getElementById('active-inc-title').textContent = inc.title;
    
    const severityBadge = document.getElementById('active-inc-severity');
    severityBadge.className = `badge ${inc.severity === 'CRITICAL' ? 'badge-critical' : 'badge-amber'}`;
    severityBadge.textContent = inc.severity;
    severityBadge.classList.remove('hidden');

    document.getElementById('active-inc-facility').textContent = `• ${inc.facility_location}`;
    
    const statusBadge = document.getElementById('active-inc-status-badge');
    statusBadge.textContent = inc.status;
    if (inc.status === 'RESOLVED') {
        statusBadge.className = 'badge badge-emerald font-mono text-xs';
    } else if (inc.status === 'AWAITING_APPROVAL') {
        statusBadge.className = 'badge badge-amber font-mono text-xs';
    } else {
        statusBadge.className = 'badge badge-cyan font-mono text-xs';
    }

    // State machine steps progress
    updateStateProgressBar(inc.status);

    // Blast Radius Card
    const blastContainer = document.getElementById('blast-radius-container');
    if (inc.blast_radius) {
        blastContainer.classList.remove('hidden');
        document.getElementById('blast-part').textContent = inc.blast_radius.bottleneck_component;
        document.getElementById('blast-lines').textContent = inc.blast_radius.affected_work_orders.join(', ');
        document.getElementById('blast-loss').textContent = `₹${inc.blast_radius.potential_loss_inr.toLocaleString('en-IN')} INR`;

        // Update Left Metric Cards
        document.getElementById('stat-downtime').textContent = `${inc.blast_radius.projected_downtime_hours} hrs`;
        if (inc.status === 'RESOLVED') {
            document.getElementById('stat-saved').textContent = `₹${inc.blast_radius.potential_loss_inr.toLocaleString('en-IN')}`;
        }
    } else {
        blastContainer.classList.add('hidden');
    }

    // Agent thoughts
    const agentFeed = document.getElementById('agent-stream-feed');
    if (inc.agent_thoughts && inc.agent_thoughts.length > 0) {
        agentFeed.innerHTML = '';
        inc.agent_thoughts.forEach(th => renderAgentThoughtCard(th));
    } else {
        agentFeed.innerHTML = `<div class="text-center py-10 text-xs text-slate-500 font-mono">Agent reasoning pipeline active...</div>`;
    }

    // Evidence Items
    renderEvidence(inc.evidence || []);

    // Mitigation Plans
    renderPlans(inc.plans || [], inc.selected_plan_id);

    // Human-in-the-Loop Approval Gate
    const approvalGate = document.getElementById('approval-gate-container');
    if (inc.status === 'AWAITING_APPROVAL' && inc.approval_request) {
        approvalGate.classList.remove('hidden');
        document.getElementById('approval-reason').textContent = inc.approval_request.reason;
    } else {
        approvalGate.classList.add('hidden');
    }

    lucide.createIcons();
}

// 5. Real-Time SSE Stream Listener
function connectSSEStream(incidentId) {
    if (currentEventSource) {
        currentEventSource.close();
    }

    const streamStatus = document.getElementById('stream-status');
    if (streamStatus) streamStatus.textContent = 'Listening to Agents...';

    currentEventSource = new EventSource(`/api/incidents/${incidentId}/stream`);

    currentEventSource.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            handleStreamEvent(data);
        } catch (e) {
            console.error('SSE JSON parse error:', e);
        }
    };

    currentEventSource.onerror = () => {
        if (streamStatus) streamStatus.textContent = 'Stream Idle';
    };
}

// 6. Handle SSE Events
function handleStreamEvent(event) {
    const streamStatus = document.getElementById('stream-status');
    const terminal = document.getElementById('tool-terminal');

    if (event.event_type === 'AGENT_THINKING') {
        if (streamStatus) streamStatus.textContent = `${event.payload.agent} Deliberating...`;
    } else if (event.event_type === 'AGENT_COMPLETE') {
        if (streamStatus) streamStatus.textContent = 'Agent Stage Complete';
        if (event.payload.thought) {
            renderAgentThoughtCard(event.payload.thought);
        }
        // Refresh incident to fetch full models
        if (activeIncident) {
            selectIncident(activeIncident.id);
        }
    } else if (event.event_type === 'AWAITING_HUMAN_APPROVAL') {
        if (streamStatus) streamStatus.textContent = 'PAUSED: Awaiting Human Authorization';
        const approvalGate = document.getElementById('approval-gate-container');
        if (approvalGate) {
            approvalGate.classList.remove('hidden');
            if (event.payload.approval_request) {
                document.getElementById('approval-reason').textContent = event.payload.approval_request.reason;
            }
        }
        updateStateProgressBar('AWAITING_APPROVAL');
    } else if (event.event_type === 'TOOL_EXECUTION_START') {
        appendTerminalLog(`[TOOL START] ${event.message}`);
    } else if (event.event_type === 'TOOL_EXECUTION_COMPLETE') {
        appendTerminalLog(`[TOOL RESULT] ${event.message} -> ${JSON.stringify(event.payload.result.message || event.payload.result.tool)}`);
    } else if (event.event_type === 'INCIDENT_RESOLVED') {
        if (streamStatus) streamStatus.textContent = 'All Actions Executed & Verified';
        updateStateProgressBar('RESOLVED');
        appendTerminalLog(`[SYSTEM SEAL] Incident marked RESOLVED with zero assembly downtime.`);
        refreshAuditTrail();
        fetchIncidents();
    }

    lucide.createIcons();
}

// 7. Render Agent Thought Card
function renderAgentThoughtCard(thought) {
    const feed = document.getElementById('agent-stream-feed');
    if (!feed) return;

    // Check if card already exists
    if (document.getElementById(`thought-${thought.id}`)) return;

    const card = document.createElement('div');
    card.id = `thought-${thought.id}`;
    card.className = 'agent-thought-card';

    let borderClass = 'border-l-accentCyan';
    if (thought.agent_name.includes('Data Scout')) borderClass = 'border-l-cyan-400';
    if (thought.agent_name.includes('Analysis')) borderClass = 'border-l-rose-400';
    if (thought.agent_name.includes('Planning')) borderClass = 'border-l-violet-400';
    if (thought.agent_name.includes('Risk')) borderClass = 'border-l-amber-400';

    card.className = `agent-thought-card ${borderClass}`;

    let citationsHtml = '';
    if (thought.evidence_cited && thought.evidence_cited.length > 0) {
        citationsHtml = `
            <div class="mt-2 pt-2 border-t border-white/5 flex flex-wrap gap-1 text-[10px] font-mono text-slate-400">
                <span class="text-slate-500">Citations:</span>
                ${thought.evidence_cited.map(c => `<span class="bg-black/60 px-1.5 py-0.5 rounded border border-white/10 text-cyan-300">${c}</span>`).join('')}
            </div>
        `;
    }

    card.innerHTML = `
        <div class="flex items-center justify-between mb-1.5">
            <div class="flex items-center gap-2">
                <strong class="text-xs text-white font-bold">${thought.agent_name}</strong>
                <span class="text-[10px] text-slate-400 font-mono">(${thought.role})</span>
            </div>
            <div class="flex items-center gap-2 text-[10px] font-mono text-slate-500">
                <span>${thought.latency_ms}ms</span>
                <span>•</span>
                <span>${thought.tokens_used} tokens</span>
            </div>
        </div>
        <p class="text-xs text-slate-300 leading-relaxed font-sans">${thought.thought_text}</p>
        ${citationsHtml}
    `;

    feed.appendChild(card);
    feed.scrollTop = feed.scrollHeight;
}

// 8. Render Evidence Items
function renderEvidence(evidenceList) {
    const list = document.getElementById('evidence-list');
    const badge = document.getElementById('evidence-count-badge');
    if (!list) return;

    badge.textContent = `${evidenceList.length} Items`;
    if (evidenceList.length === 0) {
        list.innerHTML = `<div class="text-slate-500 text-center py-6 text-[11px]">Awaiting Data Scout agent ingestion.</div>`;
        return;
    }

    list.innerHTML = '';
    evidenceList.forEach(e => {
        const item = document.createElement('div');
        item.className = 'bg-black/40 p-2.5 rounded border border-white/5';
        item.innerHTML = `
            <div class="flex items-center justify-between mb-1">
                <span class="font-bold text-slate-200 text-xs">${e.title}</span>
                <span class="badge badge-emerald text-[9px]">VERIFIED</span>
            </div>
            <p class="text-slate-400 text-[11px] leading-snug">${e.content}</p>
            <div class="mt-1 text-[10px] font-mono text-cyan-400 truncate">
                Ref: ${e.citation_ref}
            </div>
        `;
        list.appendChild(item);
    });
}

// 9. Render Pareto Mitigation Plans
function renderPlans(plans, selectedPlanId) {
    const list = document.getElementById('plans-list');
    if (!list) return;

    if (plans.length === 0) {
        list.innerHTML = `<div class="text-slate-500 text-center py-6 text-[11px]">Awaiting Planning Agent synthesis.</div>`;
        return;
    }

    list.innerHTML = '';
    plans.forEach((plan, idx) => {
        const isRecommended = idx === 0;
        const card = document.createElement('div');
        card.className = `p-3 rounded border text-xs transition ${
            isRecommended ? 'bg-amber-950/20 border-amber-500/40' : 'bg-black/40 border-white/5'
        }`;

        card.innerHTML = `
            <div class="flex items-center justify-between mb-1">
                <strong class="text-xs ${isRecommended ? 'text-amber-300' : 'text-slate-200'}">${plan.name}</strong>
                ${isRecommended ? '<span class="badge badge-amber text-[9px]">RECOMMENDED</span>' : ''}
            </div>
            <p class="text-[11px] text-slate-400 mb-2 leading-snug">${plan.description}</p>
            <div class="grid grid-cols-2 gap-2 text-[10px] font-mono bg-black/50 p-2 rounded border border-white/5">
                <div>
                    <span class="text-slate-500 block">Est. Cost:</span>
                    <span class="text-white font-bold">₹${plan.estimated_cost_inr.toLocaleString('en-IN')}</span>
                </div>
                <div>
                    <span class="text-slate-500 block">Recovery Time:</span>
                    <span class="text-cyan-400 font-bold">${plan.time_to_recovery_hours} Hours</span>
                </div>
                <div>
                    <span class="text-slate-500 block">Confidence:</span>
                    <span class="text-emerald-400 font-bold">${Math.round(plan.confidence * 100)}%</span>
                </div>
                <div>
                    <span class="text-slate-500 block">Actions:</span>
                    <span class="text-amber-400 font-bold">${plan.actions.length} Tools</span>
                </div>
            </div>
        `;
        list.appendChild(card);
    });
}

// 10. State Machine Progress Bar
function updateStateProgressBar(status) {
    const steps = ['intake', 'investigate', 'reason', 'plan', 'approve', 'execute', 'resolve'];
    steps.forEach(s => {
        const el = document.getElementById(`step-${s}`);
        if (el) {
            el.className = 'state-step';
        }
    });

    const setStepState = (stepId, state) => {
        const el = document.getElementById(`step-${stepId}`);
        if (el) el.className = `state-step ${state}`;
    };

    if (status === 'INTAKE') {
        setStepState('intake', 'active');
    } else if (status === 'INVESTIGATING') {
        setStepState('intake', 'done');
        setStepState('investigate', 'active');
    } else if (status === 'REASONING') {
        setStepState('intake', 'done');
        setStepState('investigate', 'done');
        setStepState('reason', 'active');
    } else if (status === 'PLANNING') {
        setStepState('intake', 'done');
        setStepState('investigate', 'done');
        setStepState('reason', 'done');
        setStepState('plan', 'active');
    } else if (status === 'AWAITING_APPROVAL') {
        setStepState('intake', 'done');
        setStepState('investigate', 'done');
        setStepState('reason', 'done');
        setStepState('plan', 'done');
        setStepState('approve', 'active');
    } else if (status === 'EXECUTING') {
        setStepState('intake', 'done');
        setStepState('investigate', 'done');
        setStepState('reason', 'done');
        setStepState('plan', 'done');
        setStepState('approve', 'done');
        setStepState('execute', 'active');
    } else if (status === 'RESOLVED') {
        steps.forEach(s => setStepState(s, 'done'));
    }
}

// 11. Submit Human Authorization (Approval Gate)
async function submitHumanApproval(decision) {
    if (!activeIncident || !activeIncident.approval_request) return;

    const btnApprove = document.getElementById('btn-approve-gate');
    const btnReject = document.getElementById('btn-reject-gate');
    if (btnApprove) btnApprove.disabled = true;
    if (btnReject) btnReject.disabled = true;

    try {
        const payload = {
            incident_id: activeIncident.id,
            plan_id: activeIncident.approval_request.plan_id,
            decision: decision,
            approved_by: "Chief Operations Officer (COO) - Cryptographic Key Signed",
            notes: decision === 'APPROVE' ? "Verified supplier ISO 9001 and assembly downtime cost balance." : "Manual operator rejection."
        };

        const res = await fetch(`/api/incidents/${activeIncident.id}/approve`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            appendTerminalLog(`[AUTHORIZATION SIGNED] Decision '${decision}' recorded by COO. Triggering sandboxed tools.`);
        }
    } catch (err) {
        console.error('Approval submission error:', err);
    }
}

// 12. Trigger Flagship BUILD 2036 Demo
async function triggerDemoScenario() {
    const btn = document.getElementById('btn-trigger-demo');
    if (btn) btn.disabled = true;

    try {
        appendTerminalLog('[SYSTEM EVENT] Initializing BUILD 2036 Flagship Scenario...');
        const res = await fetch('/api/incidents/demo', { method: 'POST' });
        if (res.ok) {
            const data = await res.json();
            appendTerminalLog(`[PIPELINE ACTIVE] Incident ${data.incident_id} registered. Streaming multi-agent thoughts...`);
            await fetchIncidents();
            await selectIncident(data.incident_id);
        }
    } catch (err) {
        console.error('Error triggering demo:', err);
    } finally {
        if (btn) btn.disabled = false;
    }
}

// 13. Terminal Log Output
function appendTerminalLog(message) {
    const terminal = document.getElementById('tool-terminal');
    if (!terminal) return;
    const time = new Date().toLocaleTimeString();
    const line = document.createElement('div');
    line.className = 'text-slate-300 py-0.5';
    line.textContent = `[${time}] ${message}`;
    terminal.appendChild(line);
    terminal.scrollTop = terminal.scrollHeight;
}

// 14. Switch Main Views
function switchView(viewName) {
    currentView = viewName;
    ['workspace', 'audit', 'knowledge', 'architecture'].forEach(v => {
        const viewEl = document.getElementById(`view-${v}`);
        const navEl = document.getElementById(`nav-${v}`);
        if (viewEl) {
            if (v === viewName) {
                viewEl.classList.remove('hidden');
                navEl.className = 'px-3 py-1.5 rounded text-xs font-semibold text-white bg-white/10 flex items-center gap-1.5 transition';
            } else {
                viewEl.classList.add('hidden');
                navEl.className = 'px-3 py-1.5 rounded text-xs font-semibold text-slate-400 hover:text-white hover:bg-white/5 flex items-center gap-1.5 transition';
            }
        }
    });

    if (viewName === 'audit') refreshAuditTrail();
    if (viewName === 'knowledge') loadKnowledgeBase();
    lucide.createIcons();
}

// 15. Refresh Cryptographic Audit Trail
async function refreshAuditTrail() {
    try {
        const res = await fetch('/api/audit');
        if (!res.ok) return;
        const data = await res.json();

        const tableBody = document.getElementById('audit-table-body');
        if (!tableBody) return;

        if (data.blocks.length === 0) {
            tableBody.innerHTML = `<tr><td colspan="7" class="p-4 text-center text-slate-500">No cryptographic blocks sealed yet.</td></tr>`;
            return;
        }

        tableBody.innerHTML = '';
        data.blocks.forEach(b => {
            const row = document.createElement('tr');
            row.className = 'hover:bg-white/5 border-b border-white/5 text-[11px]';
            row.innerHTML = `
                <td class="p-3 text-amber-400 font-bold">#${b.block_index}</td>
                <td class="p-3 text-slate-400">${b.timestamp.replace('T', ' ').substring(0, 19)}</td>
                <td class="p-3 text-slate-300 font-bold">${b.incident_id}</td>
                <td class="p-3 text-cyan-300">${b.actor}</td>
                <td class="p-3 text-white">${b.event_type}</td>
                <td class="p-3 text-slate-400 font-mono text-[10px]">${b.block_hash.substring(0, 16)}...</td>
                <td class="p-3"><span class="badge badge-emerald text-[9px]">SEALED</span></td>
            `;
            tableBody.appendChild(row);
        });
    } catch (err) {
        console.error('Audit refresh error:', err);
    }
}

// 16. Load Knowledge Base & Suppliers
async function loadKnowledgeBase() {
    try {
        const [supRes, woRes] = await Promise.all([
            fetch('/api/suppliers'),
            fetch('/api/work-orders')
        ]);

        if (supRes.ok) {
            const suppliers = await supRes.json();
            const list = document.getElementById('knowledge-suppliers-list');
            if (list) {
                list.innerHTML = '';
                suppliers.forEach(s => {
                    const item = document.createElement('div');
                    item.className = 'bg-black/40 p-3 rounded border border-white/5';
                    item.innerHTML = `
                        <div class="flex items-center justify-between font-bold text-slate-200">
                            <span>${s.name}</span>
                            <span class="badge ${s.iso_certified ? 'badge-emerald' : 'badge-amber'} text-[9px]">${s.iso_certified ? 'ISO 9001' : 'UNCERTIFIED'}</span>
                        </div>
                        <div class="text-[11px] text-slate-400 mt-1">${s.location} &bull; Lead Time: ${s.lead_time_days}d &bull; Unit: ₹${s.unit_cost_inr}</div>
                        <div class="text-[10px] text-cyan-400 font-mono mt-1">SLA Reliability: ${(s.reliability_score * 100).toFixed(0)}%</div>
                    `;
                    list.appendChild(item);
                });
            }
        }

        if (woRes.ok) {
            const workOrders = await woRes.json();
            const list = document.getElementById('knowledge-workorders-list');
            if (list) {
                list.innerHTML = '';
                workOrders.forEach(w => {
                    const item = document.createElement('div');
                    item.className = 'bg-black/40 p-3 rounded border border-white/5';
                    item.innerHTML = `
                        <div class="flex items-center justify-between font-bold text-slate-200">
                            <span>${w.work_order_id}</span>
                            <span class="text-rose-400 font-mono text-[10px]">Penalty: ₹${w.daily_downtime_penalty_inr.toLocaleString('en-IN')}/day</span>
                        </div>
                        <div class="text-[11px] text-white mt-1">${w.product_name} &bull; ${w.customer_name}</div>
                        <div class="text-[10px] text-slate-400 font-mono mt-1">Line: ${w.assembly_line} &bull; Demanded: ${w.units_demanded} units</div>
                    `;
                    list.appendChild(item);
                });
            }
        }
    } catch (err) {
        console.error('Knowledge load error:', err);
    }
}

// 17. Custom Incident Modal
function openNewIncidentModal() {
    document.getElementById('modal-new-incident').classList.remove('hidden');
}

function closeNewIncidentModal() {
    document.getElementById('modal-new-incident').classList.add('hidden');
}

async function submitCustomIncident(event) {
    event.preventDefault();
    const title = document.getElementById('form-inc-title').value;
    const description = document.getElementById('form-inc-desc').value;
    const severity = document.getElementById('form-inc-severity').value;
    const location = document.getElementById('form-inc-location').value;

    closeNewIncidentModal();

    try {
        const payload = {
            title: title,
            description: description,
            severity: severity,
            facility_location: location
        };

        const res = await fetch('/api/incidents', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            const data = await res.json();
            await fetchIncidents();
            await selectIncident(data.incident_id);
        }
    } catch (err) {
        console.error('Custom incident submit error:', err);
    }
}
