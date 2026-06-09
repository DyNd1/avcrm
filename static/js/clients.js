document.addEventListener('DOMContentLoaded', () => {
    let clientsData = [];
    const tbody = document.getElementById('clients-tbody');
    const modal = document.getElementById('client-modal');
    const form = document.getElementById('client-form');
    const drawer = document.getElementById('activity-drawer');
    const feed = document.getElementById('activity-feed');

    document.getElementById('add-client-btn').onclick = () => openModal();
    document.querySelector('.close-modal').onclick = closeModal;
    window.onclick = (e) => { if (e.target === modal) closeModal(); };

    function openModal(client = null) {
        document.getElementById('client-id').value = client?.id || '';
        document.getElementById('c-name').value = client?.name || '';
        document.getElementById('c-company').value = client?.company || '';
        document.getElementById('c-email').value = client?.email || '';
        document.getElementById('c-phone').value = client?.phone || '';
        document.getElementById('c-source').value = client?.source || 'Сайт';
        document.getElementById('c-manager').value = client?.manager_id || window.CURRENT_USER_ID;
        document.getElementById('c-tags').value = (client?.tags || []).join(', ');
        document.getElementById('delete-client-btn').style.display = client ? 'inline-block' : 'none';
        document.getElementById('modal-title').textContent = client ? 'Редактировать клиента' : 'Новый клиент';
        modal.classList.add('open');
    }
    function closeModal() { modal.classList.remove('open'); form.reset(); }

    window.openClientModal = (id) => {
        const client = clientsData.find(c => c.id === id);
        if (client) openModal(client);
    };

    form.onsubmit = async (e) => {
        e.preventDefault();
        const id = document.getElementById('client-id').value;
        const tags = document.getElementById('c-tags').value.split(',').map(t => t.trim()).filter(Boolean);
        const managerSelect = document.getElementById('c-manager');
        const managerOption = managerSelect.options[managerSelect.selectedIndex];
        
        const payload = {
            name: document.getElementById('c-name').value,
            company: document.getElementById('c-company').value,
            email: document.getElementById('c-email').value,
            phone: document.getElementById('c-phone').value,
            source: document.getElementById('c-source').value,
            tags,
            manager_id: parseInt(document.getElementById('c-manager').value),
            manager_email: managerOption ? managerOption.textContent.replace(/\s*\(Вы\)\s*$/, '').trim() : ''
        };
        try {
            const url = id ? `/clients/api/${id}` : '/clients/api';
            await fetch(url, { method: id ? 'PATCH' : 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
            closeModal(); fetchData();
        } catch (err) { alert('Ошибка сохранения: ' + err.message); }
    };
    
    document.getElementById('delete-client-btn').onclick = async () => {
        if(!confirm('Удалить клиента?')) return;
        await fetch(`/clients/api/${document.getElementById('client-id').value}`, {method: 'DELETE'});
        closeModal(); fetchData();
    };

    window.showActivity = async (id) => {
        const res = await fetch(`/clients/api/${id}/activity`);
        const acts = await res.json();
        feed.innerHTML = acts.length ? acts.map(a => `
            <div class="activity-item"><div class="activity-type">${a.type}</div><div>${a.content}</div>
            <div class="activity-time">${new Date(a.created_at).toLocaleString()}</div></div>`).join('') : '<p>История пуста</p>';
        drawer.classList.add('open');
    };
    document.querySelector('.close-drawer').onclick = () => drawer.classList.remove('open');

    function renderTable(data) {
        clientsData = data;
        if (!data.length) { tbody.innerHTML = '<tr><td colspan="7" class="loading">Нет клиентов</td></tr>'; return; }
        tbody.innerHTML = data.map(c => `
            <tr>
                <td><strong>${c.name}</strong><br><span class="text-sm">${c.company || '-'}</span></td>
                <td>${c.email || ''}<br>${c.phone || ''}</td>
                <td>${c.source}</td>
                <td>${(c.tags||[]).map(t => `<span class="tag">${t}</span>`).join('')}</td>
                <td>${c.manager_name || c.manager_email || '-'}</td>
                <td><span class="stat-badge">${c.deals_count} сделок</span><br><span class="deal-count">${c.total_value} ₽</span></td>
                <td>
                    <button class="btn small" onclick="openClientModal(${c.id})">✏️</button>
                    <button class="btn small" onclick="showActivity(${c.id})">📜</button>
                </td>
            </tr>
        `).join('');
    }

    // ✅ Фильтры: исправленная логика
    const search = document.getElementById('search-input');
    const tagInput = document.getElementById('tag-input');
    const managerFilter = document.getElementById('manager-filter');
    const clear = document.getElementById('clear-filters');
    
    function applyFilters() {
        const term = search.value.trim().toLowerCase();
        const tag = tagInput.value.trim();
        const managerId = managerFilter.value ? parseInt(managerFilter.value) : null;
        
        const params = new URLSearchParams();
        if (term) params.set('search', term);
        if (tag) params.set('tag', tag.toLowerCase());
        if (managerId) params.set('manager_id', managerId.toString());
        
        fetch(`/clients/api?${params.toString()}`)
            .then(r => {
                if (!r.ok) throw new Error(`HTTP ${r.status}`);
                return r.json();
            })
            .then(renderTable)
            .catch(err => {
                console.error('Filter error:', err);
                tbody.innerHTML = '<tr><td colspan="7" style="color:#ef4444">Ошибка загрузки</td></tr>';
            });
    }
    
    // Дебаунс с отменой предыдущих запросов
    let debounceTimer = null;
    let abortController = null;
    
    function onFilterChange() {
        if (abortController) abortController.abort();
        abortController = new AbortController();
        
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            applyFilters();
        }, 300);
    }
    
    search.addEventListener('input', onFilterChange);
    tagInput.addEventListener('input', onFilterChange);
    managerFilter.addEventListener('change', applyFilters);
    
    clear.onclick = () => { 
        search.value = ''; 
        tagInput.value = ''; 
        managerFilter.value = ''; 
        applyFilters(); 
    };

    // Автодополнение тегов
    tagInput.addEventListener('focus', async () => {
        try {
            const res = await fetch('/clients/api/tags');
            const tags = await res.json();
            const datalist = document.getElementById('tag-suggestions');
            datalist.innerHTML = tags.map(t => `<option value="${t}">`).join('');
        } catch (err) { console.error('Tag autocomplete error:', err); }
    });

    async function fetchData() { applyFilters(); }
    fetchData();
});