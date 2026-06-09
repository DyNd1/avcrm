document.addEventListener('DOMContentLoaded', () => {
    let stages = [], deals = [];
    let currentView = 'kanban';

    const kanbanBoard = document.getElementById('kanban-board');
    const dealsTbody = document.getElementById('deals-tbody');
    const viewToggle = document.getElementById('view-toggle');
    const loading = document.getElementById('loading');
    const modal = document.getElementById('deal-modal');
    const dealForm = document.getElementById('deal-form');
    const modalTitle = document.getElementById('modal-title');
    const deleteBtn = document.getElementById('delete-deal-btn');
    const summaryEl = document.getElementById('summary-dashboard');
    
    const searchInput = document.getElementById('search-input');
    const dateFrom = document.getElementById('date-from');
    const dateTo = document.getElementById('date-to');
    const resetBtn = document.getElementById('reset-filters');

    document.getElementById('open-modal-btn').onclick = () => openModal();
    document.querySelector('.close-modal').onclick = closeModal;
    window.onclick = (e) => { if (e.target === modal) closeModal(); };

    function openModal(deal = null) {
        document.getElementById('deal-id').value = deal?.id || '';
        document.getElementById('deal-title').value = deal?.title || '';
        document.getElementById('deal-value').value = deal?.value || '';
        
        // ✅ Выбор клиента из select
        const clientSelect = document.getElementById('deal-client');
        if (deal?.contact_email) {
            const option = Array.from(clientSelect.options).find(opt => opt.value === deal.contact_email);
            if (option) {
                clientSelect.value = deal.contact_email;
            } else {
                // Если клиента нет в списке, добавляем его динамически
                const newOpt = document.createElement('option');
                newOpt.value = deal.contact_email;
                newOpt.textContent = deal.contact_email;
                clientSelect.appendChild(newOpt);
                clientSelect.value = deal.contact_email;
            }
        } else {
            clientSelect.value = '';
        }
        
        // ✅ Выбор менеджера
        document.getElementById('deal-manager').value = deal?.manager_id || window.CURRENT_USER_ID;
        document.getElementById('deal-stage').value = deal?.stage_id || (stages[0]?.id || '');
        
        modalTitle.textContent = deal ? 'Редактировать сделку' : 'Новая сделка';
        deleteBtn.style.display = deal ? 'block' : 'none';
        modal.classList.add('open');
    }

    function closeModal() { modal.classList.remove('open'); dealForm.reset(); }

    dealForm.onsubmit = async (e) => {
        e.preventDefault();
        const id = document.getElementById('deal-id').value;
        
        // ✅ Получаем email клиента из select
        const clientSelect = document.getElementById('deal-client');
        const contactEmail = clientSelect.value;
        
        const payload = {
            title: document.getElementById('deal-title').value,
            value: parseFloat(document.getElementById('deal-value').value) || 0,
            contact: contactEmail,  // email из базы клиентов
            manager_id: parseInt(document.getElementById('deal-manager').value),
            stage_id: parseInt(document.getElementById('deal-stage').value) || null
        };
        try {
            const method = id ? 'PATCH' : 'POST';
            const url = id ? `/deals/api/deal/${id}` : '/deals/api/deal';
            const res = await fetch(url, { method, headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
            const result = await res.json();
            if (result.error) throw new Error(result.error);
            closeModal(); fetchData();
        } catch (err) { alert('Ошибка сохранения: ' + err.message); }
    };

    deleteBtn.onclick = async () => {
        if (!confirm('Удалить сделку?')) return;
        await fetch(`/deals/api/deal/${document.getElementById('deal-id').value}`, { method: 'DELETE' });
        closeModal(); fetchData();
    };

    function getFilteredDeals() {
        const term = searchInput.value.toLowerCase().trim();
        const from = dateFrom.value ? new Date(dateFrom.value) : null;
        const to = dateTo.value ? new Date(dateTo.value + 'T23:59:59') : null;
        return deals.filter(d => {
            const matchSearch = !term || d.title.toLowerCase().includes(term) || (d.contact_email && d.contact_email.toLowerCase().includes(term));
            const created = new Date(d.created_at);
            return matchSearch && (!from || created >= from) && (!to || created <= to);
        });
    }

    function renderStats(filtered) {
        const totalDeals = filtered.length;
        const totalSum = filtered.reduce((s, d) => s + (parseFloat(d.value) || 0), 0);
        let html = `<div class="stat-card"><h4>Найдено сделок</h4><div class="value blue">${totalDeals}</div></div>
                    <div class="stat-card"><h4>Общая сумма</h4><div class="value green">${totalSum.toLocaleString('ru-RU')} ₽</div></div>`;
        stages.forEach(s => {
            const stageDeals = filtered.filter(d => d.stage_id == s.id);
            const stageSum = stageDeals.reduce((sum, d) => sum + (parseFloat(d.value) || 0), 0);
            const conversion = totalDeals > 0 ? ((stageDeals.length / totalDeals) * 100).toFixed(1) : 0;
            html += `<div class="stat-card"><h4>${s.name}</h4><div class="value green">${stageSum.toLocaleString('ru-RU')} ₽</div>
                     <div class="sub">${stageDeals.length} шт. • ${conversion}% от выборки</div></div>`;
        });
        summaryEl.innerHTML = html;
    }

    function renderKanban(filtered) {
        kanbanBoard.innerHTML = '';
        stages.forEach(stage => {
            const col = document.createElement('div');
            col.className = 'kanban-column'; col.dataset.stageId = stage.id;
            col.innerHTML = `<div class="kanban-header"><span class="stage-name">${stage.name}</span>
                             <span class="stage-actions"><button class="del-stage-btn">🗑️</button></span>
                             <span class="count">${filtered.filter(d => d.stage_id == stage.id).length}</span></div>
                             <div class="kanban-cards"></div>`;
            const cardsContainer = col.querySelector('.kanban-cards');
            filtered.filter(d => d.stage_id == stage.id).forEach(d => {
                const card = document.createElement('div');
                card.className = 'kanban-card'; card.draggable = true; card.dataset.dealId = d.id;
                card.innerHTML = `<div class="card-title">${d.title}</div>
                                  <div class="card-meta"><span>💰 ${d.value} ₽</span><span>👤 ${d.manager_name || '-'}</span></div>
                                  <div class="card-actions"><button class="edit-btn">✏️</button></div>`;
                card.querySelector('.edit-btn').onclick = () => openModal(d);
                card.addEventListener('dragstart', e => { e.dataTransfer.setData('text/plain', d.id); card.classList.add('dragging'); });
                card.addEventListener('dragend', () => card.classList.remove('dragging'));
                cardsContainer.appendChild(card);
            });
            col.addEventListener('dragover', e => { e.preventDefault(); col.classList.add('drag-over'); });
            col.addEventListener('dragleave', () => col.classList.remove('drag-over'));
            col.addEventListener('drop', async e => {
                e.preventDefault(); col.classList.remove('drag-over');
                await fetch(`/deals/api/deal/${e.dataTransfer.getData('text/plain')}/stage`, {
                    method: 'PATCH', headers: {'Content-Type':'application/json'},
                    body: JSON.stringify({stage_id: stage.id})
                });
                fetchData();
            });
            col.querySelector('.stage-name').addEventListener('dblclick', () => {
                const newName = prompt('Новое название этапа:', col.querySelector('.stage-name').textContent);
                if (newName && newName.trim()) fetch(`/deals/api/stage/${stage.id}`, { method:'PATCH', headers:{'Content-Type':'application/json'}, body: JSON.stringify({name:newName}) }).then(fetchData);
            });
            col.querySelector('.del-stage-btn').addEventListener('click', async () => {
                if(confirm('Удалить этап?')) { await fetch(`/deals/api/stage/${stage.id}`, {method:'DELETE'}); fetchData(); }
            });
            kanbanBoard.appendChild(col);
        });
    }

    function renderList(filtered) {
        dealsTbody.innerHTML = '';
        filtered.forEach(d => {
            const tr = document.createElement('tr');
            tr.innerHTML = `<td>${d.title}</td><td>${d.value} ₽</td><td>${d.contact_email || '-'}</td>
                            <td>${d.manager_name || '-'}</td>
                            <td>${d.stage_name || 'Без этапа'}</td>
                            <td>${new Date(d.created_at).toLocaleDateString('ru-RU')}</td>
                            <td><button class="edit-list-btn">✏️</button></td>`;
            tr.querySelector('.edit-list-btn').onclick = () => openModal(d);
            dealsTbody.appendChild(tr);
        });
    }

    async function fetchData() {
        loading.style.display = 'block';
        try {
            const res = await fetch('/deals/api/data');
            if (!res.ok) throw new Error('Ошибка загрузки');
            const data = await res.json();
            stages = data.stages;
            deals = data.deals.map(d => ({...d, value: parseFloat(d.value)}));
            applyFilters();
        } catch (err) { alert('❌ ' + err.message); }
        finally { loading.style.display = 'none'; }
    }

    function applyFilters() {
        const filtered = getFilteredDeals();
        renderStats(filtered);
        if (currentView === 'kanban') renderKanban(filtered);
        else renderList(filtered);
        document.getElementById('deal-stage').innerHTML = stages.map(s => `<option value="${s.id}">${s.name}</option>`).join('');
    }

    viewToggle.onclick = () => {
        const kanban = document.getElementById('kanban-view');
        const list = document.getElementById('list-view');
        if (currentView === 'kanban') { kanban.classList.remove('active'); list.classList.add('active'); viewToggle.textContent = '📊 Канбан'; currentView = 'list'; applyFilters(); }
        else { list.classList.remove('active'); kanban.classList.add('active'); viewToggle.textContent = '📋 Список'; currentView = 'kanban'; applyFilters(); }
    };
    document.getElementById('add-stage-btn').onclick = () => {
        const name = prompt('Название нового этапа:');
        if (!name) return;
        fetch('/deals/api/stage', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({name}) }).then(fetchData);
    };

    let debounceTimer;
    function onFilterChange() { clearTimeout(debounceTimer); debounceTimer = setTimeout(applyFilters, 250); }
    searchInput.addEventListener('input', onFilterChange);
    dateFrom.addEventListener('change', onFilterChange);
    dateTo.addEventListener('change', onFilterChange);
    resetBtn.onclick = () => { searchInput.value = ''; dateFrom.value = ''; dateTo.value = ''; applyFilters(); };

    fetchData();
});