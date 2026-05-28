const STAGES = ['需求沟通', '方案设计', '修改迭代', '验收交付'];
const STAGE_COLORS = {
    '需求沟通': '#3b82f6',
    '方案设计': '#8b5cf6',
    '修改迭代': '#f59e0b',
    '验收交付': '#10b981'
};
const PRIORITY_COLORS = {
    '高': '#ef4444',
    '中': '#f59e0b',
    '低': '#10b981'
};

function formatMoney(fen) {
    return '¥' + (fen / 100).toFixed(2);
}

function getStageProgress(stage) {
    return (STAGES.indexOf(stage) + 1) / STAGES.length * 100;
}

async function fetchAPI(url, options = {}) {
    const response = await fetch(url, {
        headers: { 'Content-Type': 'application/json' },
        ...options
    });
    return response.json();
}

async function loadFinancial() {
    const data = await fetchAPI('/api/financial');
    document.getElementById('in-hand').textContent = formatMoney(data.in_hand);
    document.getElementById('delivered-pending').textContent = formatMoney(data.delivered_pending);
    document.getElementById('received').textContent = formatMoney(data.received);
}

async function loadProjects() {
    const projects = await fetchAPI('/api/projects');
    const container = document.getElementById('projects-list');
    
    if (projects.length === 0) {
        container.innerHTML = '<div class="empty-state">暂无项目，点击右上角"新建项目"开始</div>';
        return;
    }

    container.innerHTML = projects.map(p => {
        const progress = getStageProgress(p.stage);
        return `
            <div class="project-card ${p.is_overdue ? 'overdue' : ''}" onclick="openDetailModal(${p.id})">
                <div class="project-header">
                    <div>
                        <h3>${p.project_name}</h3>
                        <p class="client">👤 ${p.client_name}</p>
                    </div>
                    <div class="project-actions">
                        ${p.is_overdue ? '<span class="overdue-badge">⚠️ 已逾期</span>' : ''}
                    </div>
                </div>
                <div class="project-meta">
                    <span class="stage-badge" style="background: ${STAGE_COLORS[p.stage]}">${p.stage}</span>
                    <span class="amount">${formatMoney(p.contract_amount)}</span>
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${progress}%; background: ${STAGE_COLORS[p.stage]}"></div>
                </div>
                <div class="project-footer">
                    <span>📅 ${p.start_date} ~ ${p.expected_delivery_date}</span>
                    <span class="todo-count">📋 ${p.pending_todos} 项待办</span>
                </div>
            </div>
        `;
    }).join('');
}

function openProjectModal() {
    document.getElementById('project-modal').style.display = 'flex';
    document.getElementById('start-date').valueAsDate = new Date();
}

function closeProjectModal() {
    document.getElementById('project-modal').style.display = 'none';
    document.getElementById('project-form').reset();
}

async function createProject(e) {
    e.preventDefault();
    const contractAmount = Math.round(parseFloat(document.getElementById('contract-amount').value) * 100);
    
    await fetchAPI('/api/projects', {
        method: 'POST',
        body: JSON.stringify({
            client_name: document.getElementById('client-name').value,
            project_name: document.getElementById('project-name').value,
            stage: document.getElementById('project-stage').value,
            start_date: document.getElementById('start-date').value,
            expected_delivery_date: document.getElementById('expected-date').value,
            contract_amount: contractAmount
        })
    });
    
    closeProjectModal();
    loadProjects();
    loadFinancial();
}

let currentProjectId = null;

async function openDetailModal(projectId) {
    event.stopPropagation();
    currentProjectId = projectId;
    const project = await fetchAPI(`/api/projects/${projectId}`);
    const todos = await fetchAPI(`/api/projects/${projectId}/todos`);
    
    document.getElementById('detail-title').textContent = project.project_name;
    
    const progress = getStageProgress(project.stage);
    
    document.getElementById('detail-content').innerHTML = `
        <div class="detail-section">
            <div class="detail-info">
                <div><strong>客户：</strong>${project.client_name}</div>
                <div><strong>合同金额：</strong>${formatMoney(project.contract_amount)}</div>
                <div><strong>已收款：</strong>
                    <input type="number" id="received-input" value="${project.received_amount / 100}" step="0.01" min="0" style="width: 100px;"> 元
                    <button onclick="updateReceived(${projectId})" class="btn-small">更新</button>
                </div>
                <div><strong>开始日期：</strong>${project.start_date}</div>
                <div><strong>预计交付：</strong>${project.expected_delivery_date} ${project.is_overdue ? '<span style="color:#ef4444">⚠️ 已逾期</span>' : ''}</div>
            </div>
            
            <div class="stage-control">
                <label><strong>当前阶段</strong></label>
                <select id="stage-select" onchange="updateStage(${projectId})">
                    ${STAGES.map(s => `<option value="${s}" ${s === project.stage ? 'selected' : ''}>${s}</option>`).join('')}
                </select>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${progress}%; background: ${STAGE_COLORS[project.stage]}"></div>
                </div>
            </div>
        </div>

        <div class="todos-section">
            <div class="todos-header">
                <h4>待办事项</h4>
                <button class="btn-small" onclick="showAddTodo()">+ 添加</button>
            </div>
            
            <div id="add-todo-form" class="add-todo-form" style="display:none">
                <input type="text" id="todo-name" placeholder="任务名称">
                <select id="todo-priority">
                    <option value="高">高优先级</option>
                    <option value="中" selected>中优先级</option>
                    <option value="低">低优先级</option>
                </select>
                <button onclick="addTodo(${projectId})" class="btn-small">添加</button>
                <button onclick="hideAddTodo()" class="btn-small btn-secondary">取消</button>
            </div>
            
            <div id="todos-list" class="todos-list">
                ${todos.length === 0 ? '<div class="empty-state-small">暂无待办</div>' : ''}
                ${todos.map(t => `
                    <div class="todo-item ${t.completed ? 'completed' : ''}">
                        <input type="checkbox" ${t.completed ? 'checked' : ''} onchange="toggleTodo(${t.id})">
                        <span class="todo-text">${t.task_name}</span>
                        <span class="priority-badge" style="background: ${PRIORITY_COLORS[t.priority]}">${t.priority}</span>
                        <button class="delete-btn" onclick="deleteTodo(${t.id}, event)">×</button>
                    </div>
                `).join('')}
            </div>
        </div>

        <div class="detail-actions">
            <button class="btn-danger" onclick="deleteProject(${projectId})">删除项目</button>
        </div>
    `;
    
    document.getElementById('detail-modal').style.display = 'flex';
}

function closeDetailModal() {
    document.getElementById('detail-modal').style.display = 'none';
    currentProjectId = null;
}

async function updateStage(projectId) {
    const stage = document.getElementById('stage-select').value;
    await fetchAPI(`/api/projects/${projectId}`, {
        method: 'PUT',
        body: JSON.stringify({ stage })
    });
    openDetailModal(projectId);
    loadProjects();
    loadFinancial();
}

async function updateReceived(projectId) {
    const receivedAmount = Math.round(parseFloat(document.getElementById('received-input').value) * 100);
    await fetchAPI(`/api/projects/${projectId}`, {
        method: 'PUT',
        body: JSON.stringify({ received_amount: receivedAmount })
    });
    loadFinancial();
}

function showAddTodo() {
    document.getElementById('add-todo-form').style.display = 'flex';
}

function hideAddTodo() {
    document.getElementById('add-todo-form').style.display = 'none';
}

async function addTodo(projectId) {
    const taskName = document.getElementById('todo-name').value.trim();
    const priority = document.getElementById('todo-priority').value;
    
    if (!taskName) return;
    
    await fetchAPI(`/api/projects/${projectId}/todos`, {
        method: 'POST',
        body: JSON.stringify({ task_name: taskName, priority })
    });
    
    openDetailModal(projectId);
    loadProjects();
}

async function toggleTodo(todoId) {
    await fetchAPI(`/api/todos/${todoId}`, { method: 'PUT' });
    openDetailModal(currentProjectId);
    loadProjects();
}

async function deleteTodo(todoId, e) {
    e.stopPropagation();
    if (!confirm('确定删除这个待办？')) return;
    
    await fetchAPI(`/api/todos/${todoId}`, { method: 'DELETE' });
    openDetailModal(currentProjectId);
    loadProjects();
}

async function deleteProject(projectId) {
    if (!confirm('确定删除这个项目？相关待办也会被删除。')) return;
    
    await fetchAPI(`/api/projects/${projectId}`, { method: 'DELETE' });
    closeDetailModal();
    loadProjects();
    loadFinancial();
}

window.onclick = function(e) {
    if (e.target.classList.contains('modal')) {
        e.target.style.display = 'none';
    }
};

document.addEventListener('DOMContentLoaded', function() {
    loadProjects();
    loadFinancial();
});
