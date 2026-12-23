/**
 * UniversityOS Landing Page: live platform stats + XSS-safe CMS & exam circular navigation.
 */

document.addEventListener('DOMContentLoaded', () => {
    const mobileBtn = document.getElementById('landing-menu-btn');
    const navLinks = document.getElementById('dynamic-nav-container');
    if (mobileBtn && navLinks) {
        mobileBtn.addEventListener('click', () => {
            const isOpen = navLinks.classList.toggle('open');
            mobileBtn.setAttribute('aria-expanded', String(isOpen));
        });
    }

    loadPlatformStats();
    loadCMSNavigation();
});

async function loadPlatformStats() {
    try {
        const stats = await Api.request('/api/public/stats', { auth: false, redirectOn401: false });
        const map = {
            'stat-students': stats.students,
            'stat-faculty': stats.faculty,
            'stat-courses': stats.courses,
            'stat-departments': stats.departments
        };
        Object.entries(map).forEach(([id, val]) => {
            const el = document.getElementById(id);
            if (el) el.textContent = typeof val === 'number' ? String(val) : '0';
        });
    } catch (_err) {
        ['stat-students', 'stat-faculty', 'stat-courses', 'stat-departments'].forEach((id) => {
            const el = document.getElementById(id);
            if (el) el.textContent = '0';
        });
    }
}

async function loadCMSNavigation() {
    const navContainer = document.getElementById('dynamic-nav-container');
    if (!navContainer) return;

    const baseLinks = [
        '<li><a href="#features">Features</a></li>',
        '<li><a href="#portals">Portals</a></li>'
    ];

    try {
        const [sections, examHierarchy] = await Promise.all([
            Api.request('/api/public/landing-content', { auth: false, redirectOn401: false }),
            Api.request('/api/public/results', { auth: false, redirectOn401: false })
        ]);

        const parts = [...baseLinks];

        if (Array.isArray(sections)) {
            sections.forEach((section) => {
                const title = UI.escapeHtml(section.title);
                if (section.items && section.items.length > 0) {
                    const itemsHtml = section.items
                        .map((item) => {
                            const href = UI.escapeHtml(UI.safeUrl(item.link, true));
                            return `<li><a href="${href}">${UI.escapeHtml(item.title)}</a></li>`;
                        })
                        .join('');
                    parts.push(
                        `<li class="dropdown"><a href="#">${title} ▾</a><ul class="dropdown-content">${itemsHtml}</ul></li>`
                    );
                } else {
                    parts.push(`<li><a href="#">${title}</a></li>`);
                }
            });
        }

        if (examHierarchy && typeof examHierarchy === 'object' && Object.keys(examHierarchy).length > 0) {
            let examItems = '';
            Object.entries(examHierarchy).forEach(([parentLevel, programs]) => {
                let progHtml = '';
                Object.entries(programs || {}).forEach(([prog, results]) => {
                    const links = (results || [])
                        .map((r) => {
                            const safeHref = UI.escapeHtml(UI.safeUrl(r.result_link, false));
                            return `<li><a href="${safeHref}" target="_blank" rel="noopener noreferrer">${UI.escapeHtml(r.title)}</a></li>`;
                        })
                        .join('');
                    progHtml += `<li class="nested-dropdown"><a href="#">${UI.escapeHtml(prog)} ▸</a><ul class="nested-dropdown-content">${links}</ul></li>`;
                });
                examItems += `<li class="nested-dropdown"><a href="#">${UI.escapeHtml(parentLevel)} ▸</a><ul class="nested-dropdown-content">${progHtml}</ul></li>`;
            });
            parts.push(
                `<li class="dropdown"><a href="#portals">Examination ▾</a><ul class="dropdown-content">${examItems}</ul></li>`
            );
        }

        navContainer.innerHTML = parts.join('');
    } catch (_err) {
        navContainer.innerHTML = baseLinks.join('');
    }
}
