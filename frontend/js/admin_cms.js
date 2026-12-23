/**
 * UniversityOS Admin Landing Page CMS Controller (CSP-safe & XSS-safe).
 */

document.addEventListener('DOMContentLoaded', () => {
    const secForm = document.getElementById('cms-section-form');
    const itemForm = document.getElementById('cms-item-form');

    if (secForm) {
        secForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const msg = document.getElementById('cms-section-msg');
            try {
                await Api.request('/api/admin/landing-content/section', {
                    method: 'POST',
                    body: {
                        title: document.getElementById('section-title').value.trim(),
                        order: parseInt(document.getElementById('section-order').value, 10) || 0
                    }
                });
                secForm.reset();
                UI.setStatus(msg, 'Section added.', 'success');
                UI.toast('CMS section added', 'success');
                loadCMSData();
            } catch (err) {
                UI.setStatus(msg, err.message, 'error');
            }
        });
    }

    if (itemForm) {
        itemForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const msg = document.getElementById('cms-item-msg');
            try {
                await Api.request('/api/admin/landing-content/item', {
                    method: 'POST',
                    body: {
                        title: document.getElementById('item-title').value.trim(),
                        link: document.getElementById('item-link').value.trim(),
                        section_id: parseInt(document.getElementById('item-section').value, 10),
                        order: parseInt(document.getElementById('item-order').value, 10) || 0
                    }
                });
                itemForm.reset();
                UI.setStatus(msg, 'Item added.', 'success');
                UI.toast('CMS item added', 'success');
                loadCMSData();
            } catch (err) {
                UI.setStatus(msg, err.message, 'error');
            }
        });
    }

    document.body.addEventListener('click', async (e) => {
        const btn = e.target.closest('button');
        if (!btn) return;
        if (btn.dataset.deleteCmsSection) {
            const ok = await UI.confirm('Delete CMS Section', 'This will also delete all navigation items inside this section.');
            if (!ok) return;
            try {
                await Api.request(`/api/admin/landing-content/section/${btn.dataset.deleteCmsSection}`, { method: 'DELETE' });
                UI.toast('Section deleted', 'success');
                loadCMSData();
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (btn.dataset.deleteCmsItem) {
            const ok = await UI.confirm('Delete CMS Item', 'Delete this navigation link?');
            if (!ok) return;
            try {
                await Api.request(`/api/admin/landing-content/item/${btn.dataset.deleteCmsItem}`, { method: 'DELETE' });
                UI.toast('Item deleted', 'success');
                loadCMSData();
            } catch (err) { UI.toast(err.message, 'error'); }
        }
    });
});

async function loadCMSData() {
    const secList = document.getElementById('cms-section-list');
    const secDropdown = document.getElementById('item-section');
    const itemList = document.getElementById('cms-item-list');
    if (!secList || !secDropdown || !itemList) return;

    try {
        const sections = await Api.request('/api/public/landing-content', { auth: false });
        if (!sections.length) {
            secList.innerHTML = '<tr><td colspan="4" class="empty-state">No sections configured.</td></tr>';
            secDropdown.innerHTML = '<option value="">Create a section first...</option>';
            itemList.innerHTML = '<tr><td colspan="4" class="empty-state">No navigation items yet.</td></tr>';
            return;
        }

        secList.innerHTML = sections.map((sec) => `
            <tr>
                <td>${sec.id}</td>
                <td>${UI.escapeHtml(sec.title)}</td>
                <td>${sec.order}</td>
                <td><button type="button" class="btn btn-danger btn-sm" data-delete-cms-section="${sec.id}">Delete</button></td>
            </tr>
        `).join('');

        secDropdown.innerHTML = '<option value="">Select section...</option>' +
            sections.map((sec) => `<option value="${sec.id}">${UI.escapeHtml(sec.title)}</option>`).join('');

        const itemsRows = [];
        sections.forEach((sec) => {
            (sec.items || []).forEach((item) => {
                itemsRows.push(`
                    <tr>
                        <td>${UI.escapeHtml(item.title)}</td>
                        <td>${UI.escapeHtml(UI.safeUrl(item.link, true))}</td>
                        <td>${UI.escapeHtml(sec.title)}</td>
                        <td><button type="button" class="btn btn-danger btn-sm" data-delete-cms-item="${item.id}">Delete</button></td>
                    </tr>
                `);
            });
        });
        itemList.innerHTML = itemsRows.length
            ? itemsRows.join('')
            : '<tr><td colspan="4" class="empty-state">No navigation items yet.</td></tr>';
    } catch (err) {
        secList.innerHTML = `<tr><td colspan="4" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

window.loadCMSData = loadCMSData;
